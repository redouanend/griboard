"""A1: unlimited minutes for the admins (their cost still counted), and the e-mails to the
students: one template (direction « Le tableau »), the welcome, the payment confirmed, the
minutes running low, the cancellation and the end of a subscription. All simulated: the fake
e-mail provider keeps the messages, the fake Stripe pays; nothing leaves the machine."""

import time
from datetime import UTC, datetime, timedelta
from html.parser import HTMLParser

import pytest
from fastapi.testclient import TestClient

from app.accounts import garde, temps
from app.accounts.models import Device, Student, now
from app.config import Settings, get_settings
from app.db import get_engine
from app.emails import apercu, bandeaux, eleves, envoi
from app.main import app
from app.providers.email import EmailMessage, FakeEmail
from app.providers.payments import event
from app.routes import comptes
from app.routes import paiement as paiement_route
from tests.test_b0b_temps import (
    MIN,
    _clear,
    _spend,
    age_lesson,
    csrf,
    edit_student,
    env,  # noqa: F401 (the fixture)
    google,
    me,
    send,
)
from tests.test_b0c_paiement import SECRET, post_event


def _box() -> list[EmailMessage]:
    inner = comptes.email_sender().inner
    assert isinstance(inner, FakeEmail)
    return inner.outbox


def mails(c: TestClient, prefix: str) -> list[EmailMessage]:
    c.portal.call(envoi.drain)  # the sends made in the background
    return [m for m in _box() if m.idempotency_key.startswith(prefix)]


@pytest.fixture
def client(env):  # noqa: F811
    env.setenv("STRIPE_PROVIDER", "fake")
    env.setenv("STRIPE_WEBHOOK_SECRET", SECRET)
    _clear()
    paiement_route.payments.cache_clear()
    garde.reset_spent()
    with TestClient(app, base_url="https://testserver") as c:
        c.get("/auth/moi")
        yield c
        c.portal.call(get_engine().dispose)
    _clear()
    paiement_route.payments.cache_clear()
    garde.reset_spent()


@pytest.fixture
def admin(env):  # noqa: F811
    env.setenv("ADMIN_EMAILS", "  Prof@Exemple.fr ,ELEVE@exemple.FR  ")
    return env


def empty(c: TestClient) -> None:
    edit_student(c, offered_min=0.0, week_key=temps.week_key(now()), week_used=50.0)


# --- 1. unlimited minutes for the admins ---------------------------------------------------------


def test_admin_starts_a_lesson_with_nothing_left_others_are_refused(client) -> None:
    google(client)
    empty(client)
    r = client.post("/generation/fil", json={"statement": "Calcule 2 + 2."})
    assert r.status_code == 402 and r.json()["code"] == "solde"
    assert "admin" not in client.get("/temps").json()


def test_admin_never_stopped_by_minutes(admin) -> None:
    _clear()
    with TestClient(app, base_url="https://testserver") as c:
        c.get("/auth/moi")
        google(c)
        empty(c)
        body = c.get("/temps").json()
        assert body["admin"] is True and body["minutes"] == 0
        r = c.post("/generation/fil", json={"statement": "Calcule 2 + 2."})
        assert r.status_code == 200, r.text
        # a plan used up: not refused either
        edit_student(
            c,
            plan="essentiel_mensuel",
            plan_started_at=now() - timedelta(days=2),
            period_key="x",
            period_used=99999.0,
        )
        assert c.post("/generation/fil", json={"statement": "Calcule 3 + 3."}).status_code == 200
        c.portal.call(get_engine().dispose)
    _clear()


def test_admin_still_rests_under_the_daily_cap(admin) -> None:
    _clear()
    with TestClient(app, base_url="https://testserver") as c:
        c.get("/auth/moi")
        google(c)
        empty(c)
        _spend(c, 25.0)
        r = c.post("/generation/fil", json={"statement": "Calcule 2 + 2."})
        assert r.status_code == 503 and r.json()["code"] == "repos"
        c.portal.call(get_engine().dispose)
    _clear()
    garde.reset_spent()


def test_admin_cost_is_counted_and_marked(admin) -> None:
    _clear()
    with TestClient(app, base_url="https://testserver") as c:
        c.get("/auth/moi")
        google(c)
        empty(c)
        send(c, "LA", (MIN, 1, "actif"))
        _spend(c, 0.2, "LA")
        _spend(c, 0.05, "autre")
        body = c.get("/admin/resume").json()
        assert body["cout_jour_usd"] == pytest.approx(0.25)
        assert body["cout_admin_usd"] == pytest.approx(0.2)
        row = body["eleves"][0]
        assert row["admin"] is True and row["cout_usd"] == pytest.approx(0.2)
        assert row["minutes"] > 0  # its minutes counted too
        board = c.get("/admin/tableau").json()
        mine = next(r for r in board["eleves"] if r["email"] == "eleve@exemple.fr")
        assert mine["admin"] is True and mine["cout_usd"]["jour"] == pytest.approx(0.2)
        assert board["cout"]["admin_usd"]["jour"] == pytest.approx(0.2)
        assert board["cout"]["usd"]["jour"] == pytest.approx(0.25)
        c.portal.call(get_engine().dispose)
    _clear()
    garde.reset_spent()


def test_admin_emails_ignore_case_and_spaces() -> None:
    settings = Settings(admin_emails=" Prof@Exemple.FR ,  autre@x.fr,, ")
    assert temps.admin_emails(settings) == {"prof@exemple.fr", "autre@x.fr"}
    assert temps.is_admin(Student(id="a", email="prof@exemple.fr"), settings)
    assert temps.is_admin(Student(id="b", email=" PROF@exemple.fr "), settings)
    assert not temps.is_admin(Student(id="c", email="eleve@exemple.fr"), settings)
    assert not temps.is_admin(None, settings)
    assert not temps.is_admin(Student(id="d", email="x@y.fr"), Settings(admin_emails=""))


def test_admin_balance_does_not_stop(admin) -> None:
    student = Student(id="s", email="prof@exemple.fr", offered_min=0.0, week_used=0.0)
    settings = Settings(admin_emails="prof@exemple.fr", temps_semaine_min=0)
    held = temps.balance(student, settings)
    assert held.minutes == 0 and held.admin and not held.stops
    assert held.out(8)["admin"] is True


# --- 2. the template --------------------------------------------------------------------------


class _Check(HTMLParser):
    VOID = {"meta", "br", "img", "hr", "input", "link"}

    def __init__(self) -> None:
        super().__init__()
        self.stack: list[str] = []
        self.links: list[str] = []
        self.images: list[dict] = []
        self.texts: list[str] = []
        self.styles = 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "a":
            self.links.append(a.get("href", ""))
        if tag == "img":
            self.images.append(a)
        if tag == "style":
            self.styles += 1
        if tag not in self.VOID:
            self.stack.append(tag)

    def handle_endtag(self, tag):
        assert self.stack and self.stack[-1] == tag, f"</{tag}> closes {self.stack[-1:]}"
        self.stack.pop()

    def handle_data(self, data):
        self.texts.append(data)


def _parsed(page: str) -> _Check:
    check = _Check()
    check.feed(page)
    check.close()
    assert check.stack == [], f"left open: {check.stack}"
    return check


@pytest.mark.parametrize("name", list(apercu.samples()))
def test_every_mail_is_valid_html_with_its_link_in_button_and_text(name) -> None:
    message = apercu.samples()[name]
    check = _parsed(message.html)
    assert message.html.startswith("<!DOCTYPE html>") and 'lang="fr"' in message.html
    # the link twice in the HTML (the button and the link in clear), and in the text
    target = next(x for x in check.links if "griboard.fr/" in x and x != apercu.SITE)
    assert check.links.count(target) == 2
    assert target in message.text
    # the banner: an absolute image of the site, its alt the title, the board's colour behind
    image = check.images[0]
    assert image["src"].startswith(f"{apercu.SITE}/mails/") and image["src"].endswith(".png")
    assert image["alt"] in bandeaux.TITLES.values() and image["width"] == "560"
    assert 'bgcolor="#23403a"' in message.html and "color:#f5f1e6" in message.html
    # mail clients: inline styles, 560 px, dark mode, no external CSS
    assert "max-width:560px" in message.html and "prefers-color-scheme: dark" in message.html
    assert "<link" not in message.html and check.styles == 1
    assert 'style="' in message.html and "<table" in message.html
    # the footer: signature, site, reason
    assert "Gribou, de Griboard" in message.html and "Tu reçois cet e-mail" in message.html
    assert "Gribou, de Griboard" in message.text
    # the voice: no forbidden word, « tu »
    for word in eleves.FORBIDDEN:
        assert word not in message.text.lower() and word not in message.html.lower()
    assert "vous" not in message.text.lower().split()


def test_first_name_never_in_the_image_and_always_escaped() -> None:
    message = eleves.welcome("a@b.fr", "<b>Inès</b>", 30, "https://griboard.fr", "s1")
    assert "<b>Inès</b>" not in message.html and "&lt;b&gt;Inès&lt;/b&gt;" in message.html
    check = _parsed(message.html)
    assert all("Inès" not in (i.get("alt", "") + i.get("src", "")) for i in check.images)
    assert message.text.startswith("Salut <b>Inès</b> !")  # plain text: as typed


def test_banners_exist_for_every_kind_and_are_2x() -> None:
    from PIL import Image

    for kind, title in bandeaux.TITLES.items():
        path = bandeaux.OUT_DIR / f"{kind}.png"
        assert path.exists(), f"{path}: python -m app.scenario.cli mails --bandeaux"
        with Image.open(path) as image:
            assert image.size == (bandeaux.WIDTH * 2, bandeaux.HEIGHT * 2)
        assert title and "{" not in title


def test_banner_drawing(tmp_path) -> None:
    image = bandeaux.banner("Bienvenue !")
    assert image.size == (1120, bandeaux.HEIGHT * 2)
    assert image.getpixel((10, 10)) == (0x23, 0x40, 0x3A)  # the board
    assert image.getpixel((10, bandeaux.BOARD_H * 2 + 4)) == (0x8A, 0x6A, 0x46)  # the ledge


def test_preview_command_writes_every_mail(tmp_path) -> None:
    from app.scenario import cli

    assert cli.main(["mails", "--apercu", "--dossier", str(tmp_path)]) == 0
    names = {p.name for p in tmp_path.iterdir()}
    for name in apercu.samples():
        assert f"{name}.html" in names and f"{name}.txt" in names
    page = (tmp_path / "bienvenue.html").read_text(encoding="utf-8")
    assert 'src="images/bienvenue.png"' in page and (tmp_path / "images" / "bienvenue.png").exists()


def test_admin_alerts_stay_plain() -> None:
    from app import erreurs
    from app.routes import legal

    for module in (legal, erreurs):
        source = open(module.__file__, encoding="utf-8").read()
        assert "app.emails" not in source  # never the students' template


# --- 3. the welcome ------------------------------------------------------------------------------


def test_welcome_once_per_account_with_the_offered_minutes(client, env) -> None:  # noqa: F811
    google(client)
    sent = mails(client, "bienvenue-")
    assert len(sent) == 1 and sent[0].to == "eleve@exemple.fr"
    assert "30 minutes" in sent[0].text and "Lancer mon premier tableau" in sent[0].html
    assert "https://griboard.test/" in sent[0].text
    # signing in again: no second welcome
    client.post("/auth/deconnexion", headers=csrf(client))
    google(client)
    assert len(mails(client, "bienvenue-")) == 1
    assert me(client).welcome_sent_at is not None


def test_welcome_reads_temps_offert_min(env) -> None:  # noqa: F811
    env.setenv("TEMPS_OFFERT_MIN", "45")
    env.setenv("STRIPE_PROVIDER", "fake")
    _clear()
    with TestClient(app, base_url="https://testserver") as c:
        c.get("/auth/moi")
        google(c)
        assert "45 minutes" in mails(c, "bienvenue-")[0].text
        c.portal.call(get_engine().dispose)
    _clear()


def test_welcome_by_magic_link_too(client) -> None:
    r = client.post(
        "/auth/email",
        json={"email": "lien@exemple.fr", "age": 16, "cgu": True},
        headers=csrf(client),
    )
    assert r.status_code == 200, r.text
    link = next(m for m in _box() if m.idempotency_key.startswith("lien-"))
    token = next(x for x in link.text.splitlines() if "jeton=" in x).split("jeton=")[1]
    used = client.post("/auth/email/lien", json={"jeton": token}, headers=csrf(client))
    assert used.status_code == 200
    welcome = mails(client, "bienvenue-")
    assert [m.to for m in welcome] == ["lien@exemple.fr"]


def test_a_failed_send_never_breaks_the_sign_in(client, monkeypatch) -> None:
    async def broken(message):
        raise RuntimeError("down")

    monkeypatch.setattr(comptes.email_sender().inner, "send", broken)
    google(client)  # asserts the redirection « compte=ok »
    client.portal.call(envoi.drain)
    assert me(client).welcome_sent_at is not None


# --- 4. the payments ------------------------------------------------------------------------------


def _checkout(c: TestClient, offer: str) -> list[dict]:
    r = c.post("/paiement/checkout", json={"offre": offer, "cgv": True}, headers=csrf(c))
    assert r.status_code == 200, r.text
    session_id = r.json()["url"].rsplit("/", 1)[1]
    return paiement_route.payments().inner.pay(session_id)


def test_subscription_paid_once_even_when_stripe_sends_it_twice(client) -> None:
    google(client)
    events = _checkout(client, "plus_mensuel")
    for evt in events + events:
        assert post_event(client, evt).status_code == 200
    paid = mails(client, "paiement-")
    assert len(paid) == 1
    text = paid[0].text
    assert "Plus" in text and "minutes de tableau viennent d'être ajoutées" in text
    assert "se renouvelle le" in text and "https://griboard.test/compte" in text
    assert "Gérer mon abonnement" in paid[0].html
    assert "€" not in text and "reçu" in text  # no amount: Stripe sends the receipt


def test_pass_paid_says_until_when(client) -> None:
    google(client)
    for evt in _checkout(client, "pass"):
        post_event(client, evt)
    paid = mails(client, "paiement-")
    assert len(paid) == 1 and "valables jusqu'au" in paid[0].text


def test_cancellation_then_end(client) -> None:
    google(client)
    for evt in _checkout(client, "plus_mensuel"):
        post_event(client, evt)
    student = me(client)
    fake = paiement_route.payments().inner
    for evt in fake.set_cancel(student.stripe_customer_id, True):
        post_event(client, evt)
        post_event(client, evt)  # twice: one e-mail
    planned = mails(client, "resiliation-")
    assert len(planned) == 1 and "Renouveler" in planned[0].text
    assert "jusqu'au" in planned[0].text
    gone = event(
        "customer.subscription.deleted",
        {"id": student.stripe_subscription_id, "customer": student.stripe_customer_id},
        int(time.time()),
    )
    post_event(client, gone)
    post_event(client, gone)
    ended = mails(client, "fin-")
    assert len(ended) == 1 and "terminé" in ended[0].subject


def test_a_failed_send_never_breaks_the_webhook(client, monkeypatch) -> None:
    google(client)

    async def broken(message):
        raise RuntimeError("down")

    monkeypatch.setattr(comptes.email_sender().inner, "send", broken)
    for evt in _checkout(client, "plus_mensuel"):
        r = post_event(client, evt)
        assert r.status_code == 200
    assert me(client).plan == "plus_mensuel"


# --- 5. the minutes running low -------------------------------------------------------------------


def _low(c: TestClient, used: float) -> None:
    edit_student(c, offered_min=0.0, week_key=temps.week_key(now()), week_used=used)


def _spend_minutes(c: TestClient, lesson: str, minutes: float) -> None:
    send(c, lesson, (1000, 1, "actif"))
    age_lesson(c, lesson, minutes * 60 + 30)
    r = send(c, lesson, (int(minutes * MIN), 1, "actif"))
    assert r.status_code == 200


def test_minutes_low_once_then_again_after_the_balance_went_up(client) -> None:
    google(client)
    _low(client, 4.0)  # 6 left (TEMPS_SEMAINE_MIN=10)
    _spend_minutes(client, "M1", 2)  # 4 left: under 5
    low = mails(client, "minutes-")
    assert len(low) == 1 and "/offres" in low[0].text and "moins de 5 minutes" in low[0].text
    _spend_minutes(client, "M2", 1)  # still under: not again
    assert len(mails(client, "minutes-")) == 1
    _low(client, 0.0)  # a new week: 10 left
    _spend_minutes(client, "M3", 1)  # 9 left: above, nothing
    assert len(mails(client, "minutes-")) == 1
    assert me(client).low_warned_at is None  # went back over the threshold
    _spend_minutes(client, "M4", 6)  # under again: a second warning
    assert len(mails(client, "minutes-")) == 2


def test_minutes_low_counts_the_week_behind_the_offered(client) -> None:
    google(client)
    edit_student(client, offered_min=6.0, week_key=temps.week_key(now()), week_used=0.0)
    _spend_minutes(client, "M5", 3)  # 3 offered + 10 of the week: not low
    assert mails(client, "minutes-") == []


def test_minutes_low_never_to_an_admin(admin) -> None:
    _clear()
    with TestClient(app, base_url="https://testserver") as c:
        c.get("/auth/moi")
        google(c)
        _low(c, 4.0)
        _spend_minutes(c, "M6", 3)
        _spend_minutes(c, "M7", 3)
        assert mails(c, "minutes-") == []
        c.portal.call(get_engine().dispose)
    _clear()


def test_minutes_check_alone() -> None:
    from app.emails import avis

    settings = Settings(admin_emails="", public_url="https://griboard.fr")
    student = Student(id="s", email="e@x.fr")
    moment = datetime(2026, 12, 15, tzinfo=UTC)
    assert not avis.minutes_checked(student, 8, 6, moment, settings)
    # no running loop here: the send is logged and dropped, the mark is kept
    assert avis.minutes_checked(student, 6, 4, moment, settings)
    assert student.low_warned_at == moment
    assert not avis.minutes_checked(student, 4, 2, moment, settings)
    assert not avis.minutes_checked(student, 7, 6, moment, settings)  # back up: re-armed
    assert student.low_warned_at is None


def test_device_unused_here() -> None:
    # anonymous balances never send anything (no address)
    assert temps.anonymous_balance(Device(id="d", anon_min=0.0), get_settings()).admin is False
