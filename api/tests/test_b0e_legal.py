"""B0e: the facts of the legal pages, the consents (CGU to create an account, CGV to buy), an
account from the first click (no start without one), the check after a slow start, and
« Signaler un problème » (created, limited, e-mailed to the admins, listed on /admin, erased with
the account). SQLite file per test; nothing sent to Google, Resend nor Stripe."""

import time
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.accounts import temps
from app.accounts.models import LoginRequest, now
from app.config import get_settings
from app.db import get_engine
from app.legal import TERMS_VERSION
from app.main import app
from app.providers.email import FakeEmail
from app.routes import comptes
from app.routes import paiement as paiement_route
from app.routes import temps as temps_routes
from app.routes.legal import report_message
from tests.test_b0b_temps import _clear, csrf, edit_student, me, run

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture
def env(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", f"sqlite+aiosqlite:///{tmp_path / 'legal.db'}")
    monkeypatch.setenv("DB_CREATE_ALL", "true")
    monkeypatch.setenv("EMAIL_PROVIDER", "fake")
    monkeypatch.setenv("GOOGLE_OAUTH_PROVIDER", "fake")
    monkeypatch.setenv("GOOGLE_FAKE_EMAIL", "eleve@exemple.fr")
    monkeypatch.setenv("PUBLIC_URL", "https://griboard.test")
    monkeypatch.setenv("LLM_PROVIDER", "fake")
    monkeypatch.setenv("TTS_PROVIDER", "fake")
    monkeypatch.setenv("STT_PROVIDER", "fake")
    monkeypatch.setenv("STRIPE_PROVIDER", "fake")
    monkeypatch.setenv("ADMIN_EMAILS", "admin@exemple.fr")
    monkeypatch.delenv("TEMPS_SANS_COMPTE_MIN", raising=False)
    return monkeypatch


@pytest.fixture
def client(env):
    _clear()
    paiement_route.payments.cache_clear()
    with TestClient(app, base_url="https://testserver") as c:
        c.get("/auth/moi")
        yield c
        c.portal.call(get_engine().dispose)
    _clear()
    paiement_route.payments.cache_clear()


def google(c: TestClient, cgu: bool = True, email: str = "") -> str:
    params = {"age": "17", "next": "/"} | ({"cgu": "1"} if cgu else {})
    if email:
        params["email_simule"] = email
    start = c.get("/auth/google", params=params, follow_redirects=False)
    query = {k: v[0] for k, v in parse_qs(urlsplit(start.headers["location"]).query).items()}
    back = c.get("/auth/google/callback", params=query, follow_redirects=False)
    return back.headers["location"]


def outbox() -> list:
    inner = comptes.email_sender().inner
    assert isinstance(inner, FakeEmail)
    # A1: the welcome e-mails apart (tested in test_a1_mails.py)
    return [m for m in inner.outbox if not m.idempotency_key.startswith("bienvenue-")]


# --- the legal pages -----------------------------------------------------------------------------


def test_legal_facts_come_from_the_settings(env) -> None:
    env.setenv("LEGAL_MEDIATEUR_NOM", "Médiateur X")
    _clear()
    with TestClient(app) as c:
        body = c.get("/legal").json()
    _clear()
    assert body["siren"] == "131 805 814" and body["mediateur_nom"] == "Médiateur X"
    assert body["version"] == TERMS_VERSION and body["contact"]


def test_the_web_texts_carry_the_same_version() -> None:
    texts = (ROOT / "web" / "src" / "lib" / "legal" / "texts.tsx").read_text(encoding="utf-8")
    assert f'LEGAL_VERSION = "{TERMS_VERSION}"' in texts


# --- consents -------------------------------------------------------------------------------------


def test_an_account_needs_the_cgu_kept_with_version_and_date(client) -> None:
    assert google(client, cgu=False).endswith("compte=cgu")
    assert client.get("/auth/moi").json()["connecte"] is False
    assert google(client).endswith("compte=ok")
    student = me(client)
    assert student.terms_version == TERMS_VERSION and student.terms_at is not None
    exported = client.get("/compte/export").json()["compte"]
    assert exported["cgu_version"] == TERMS_VERSION and exported["cgu_acceptees_le"]
    # an existing account signs in again without the box
    client.post("/auth/deconnexion", headers=csrf(client))
    assert google(client, cgu=False).endswith("compte=ok")


def test_a_magic_link_creates_the_account_only_with_the_cgu(client) -> None:
    body = {"email": "lien@exemple.fr", "age": 16, "next": "/"}
    assert client.post("/auth/email", json=body, headers=csrf(client)).status_code == 200
    token = parse_qs(
        urlsplit(next(x for x in outbox()[-1].text.splitlines() if "jeton=" in x)).query
    )["jeton"][0]
    used = client.post("/auth/email/lien", json={"jeton": token}, headers=csrf(client))
    assert used.status_code == 400 and used.json()["code"] == "cgu"
    assert (
        client.post("/auth/email", json=body | {"cgu": True}, headers=csrf(client)).status_code
        == 200
    )
    token = parse_qs(
        urlsplit(next(x for x in outbox()[-1].text.splitlines() if "jeton=" in x)).query
    )["jeton"][0]
    assert (
        client.post("/auth/email/lien", json={"jeton": token}, headers=csrf(client)).status_code
        == 200
    )


def test_buying_needs_the_cgv_kept_with_version_and_date(client) -> None:
    google(client)
    refused = client.post(
        "/paiement/checkout", json={"offre": "plus_mensuel"}, headers=csrf(client)
    )
    assert refused.status_code == 400 and "CGV" in refused.json()["detail"]
    assert me(client).sales_terms_at is None
    ok = client.post(
        "/paiement/checkout", json={"offre": "plus_mensuel", "cgv": True}, headers=csrf(client)
    )
    assert ok.status_code == 200
    student = me(client)
    assert student.sales_terms_version == TERMS_VERSION and student.sales_terms_at is not None


# --- an account from the first click ------------------------------------------------------------


def test_no_lesson_starts_without_an_account(client) -> None:
    r = client.post("/generation/fil", json={"statement": "Calcule 2 + 2."})
    assert r.status_code == 401 and r.json()["code"] == "compte"
    # the pill without an account says what an account gets
    assert client.get("/temps").json()["offertes"] == 30.0
    google(client)
    r = client.post("/generation/fil", json={"statement": "Calcule 2 + 2."})
    assert r.status_code == 200
    assert '"controle"' not in r.text  # a quick database: checked before the start


def test_slow_database_checks_just_after_the_start(client, monkeypatch) -> None:
    google(client)
    edit_student(client, offered_min=0.0, week_key=temps.week_key(now()), week_used=20.0)
    monkeypatch.setattr(temps_routes, "START_DB_WAIT_S", 0.0)  # every read is « too slow »
    r = client.post("/generation/fil", json={"statement": "Calcule 2 + 2."})
    assert r.status_code == 200 and '"controle": "differe"' in r.text
    lesson = r.text.split('"id": "', 1)[1].split('"', 1)[0]
    for _ in range(50):
        state = client.get(f"/temps/lecon/{lesson}/controle").json()
        if state["pret"]:
            break
        time.sleep(0.05)
    assert state["arret"] == {"code": "solde", "detail": state["arret"]["detail"]}
    # its reports say it too
    sent = client.post(
        f"/temps/lecon/{lesson}",
        json={"morceaux": [{"ms": 1000, "vitesse": 1, "etat": "actif"}]},
        headers=csrf(client),
    )
    assert sent.json()["arret"]["code"] == "solde"
    # an unknown lesson: nothing to stop
    assert client.get("/temps/lecon/autre/controle").json() == {"pret": True, "arret": None}


def test_slow_database_with_minutes_goes_on(client, monkeypatch) -> None:
    google(client)
    monkeypatch.setattr(temps_routes, "START_DB_WAIT_S", 0.0)
    r = client.post("/generation/fil", json={"statement": "Calcule 2 + 2."})
    lesson = r.text.split('"id": "', 1)[1].split('"', 1)[0]
    for _ in range(50):
        state = client.get(f"/temps/lecon/{lesson}/controle").json()
        if state["pret"]:
            break
        time.sleep(0.05)
    assert state == {"pret": True, "arret": None}


# --- « Signaler un problème » --------------------------------------------------------------------


def report(c: TestClient, **extra):
    body = {"categorie": "erreur", "texte": "Le calcul de l'étape 2 est faux."} | extra
    return c.post("/signalements", json=body, headers=csrf(c))


def test_a_report_needs_an_account_and_a_known_category(client) -> None:
    assert report(client).status_code == 401
    google(client)
    assert report(client, categorie="autre").status_code == 422
    assert report(client, texte="   ").status_code == 422
    assert client.post("/signalements", json={"categorie": "bug", "texte": "x"}).status_code == 403


def test_reports_are_kept_mailed_limited_and_listed(client) -> None:
    google(client)
    sent = report(client, lecon="L1", tableau="Le cône", etape="s2", page="/lecon/nouvelle")
    assert sent.status_code == 200
    mail = outbox()[-1]
    assert mail.to == "admin@exemple.fr" and "Erreur dans la leçon" in mail.subject
    assert "Le cône" in mail.text and "étape s2" in mail.text
    for _ in range(4):
        assert report(client, categorie="bug").status_code == 200
    too = report(client)
    assert too.status_code == 429 and too.json()["code"] == "trop"
    # /admin: the admins only
    assert client.get("/admin/signalements").status_code == 403
    exported = client.get("/compte/export").json()["signalements"]
    assert len(exported) == 5 and exported[0]["tableau"] == "Le cône"
    client.post("/auth/deconnexion", headers=csrf(client))
    google(client, email="admin@exemple.fr")
    listed = client.get("/admin/signalements").json()["signalements"]
    assert len(listed) == 5 and {x["eleve"] for x in listed} == {"eleve@exemple.fr"}
    assert any(x["etape"] == "s2" and x["lecon"] == "L1" for x in listed)


def test_erasing_the_account_erases_its_reports(client) -> None:
    google(client)
    report(client)
    client.post("/compte/effacer", json={"confirmer": True}, headers=csrf(client))
    google(client, email="admin@exemple.fr")
    assert client.get("/admin/signalements").json()["signalements"] == []


def test_the_text_of_a_report_is_escaped_in_the_mail() -> None:
    from app.accounts.models import Report, Student

    r = Report(id="r1", category="choquant", text="<script>x</script>", lesson="", board="")
    r.step, r.page = "", ""
    message = report_message(r, Student(email="e@exemple.fr"), "admin@exemple.fr")
    assert "<script>" not in message.html and "&lt;script&gt;" in message.html


def test_the_fake_hint_is_ignored_by_real_google(env) -> None:
    env.setenv("GOOGLE_OAUTH_PROVIDER", "google")
    env.setenv("GOOGLE_CLIENT_ID", "id")
    env.setenv("GOOGLE_CLIENT_SECRET", "x")
    _clear()
    with TestClient(app, base_url="https://testserver") as c:
        c.get("/auth/moi")
        start = c.get(
            "/auth/google",
            params={"age": "17", "cgu": "1", "email_simule": "autre@exemple.fr"},
            follow_redirects=False,
        )
        assert "accounts.google.com" in start.headers["location"]
        assert get_settings().google_oauth_provider == "google"

        async def hints(db):
            return (await db.scalars(select(LoginRequest.email))).all()

        assert run(c, hints) == [None]
        c.portal.call(get_engine().dispose)
    _clear()
