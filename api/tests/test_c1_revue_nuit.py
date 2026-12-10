"""C1: the corrections of the review of the night of 10/12 (docs/revue/nuit-1012.md). One test
(or more) per finding: I3 (an old reading never overwrites the new one), I2 (another notion
whatever the form of the answer; a new title without a plan refused), I4 (« la bonne question
à se poser » kept), I5 (the pages kept, the memory cap), I1 (Stripe prices compared with the
grid), M2, M3, M7 (migration 0014), M1 (a reading or a lesson of another account: 404), I6
(caps per e-mail and per IP), M5 (a step without voice), M4 (the readings without a lesson
journaled). Everything simulated: no call to Anthropic, Google, Stripe nor Resend."""

import asyncio
import json
import time
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.accounts.models import Payment
from app.config import get_settings
from app.entree import store
from app.entree.files import Document, Page
from app.entree.scan import Found
from app.generation import judge
from app.grille import grille, mismatch
from app.providers.llm import ImagePart
from app.providers.payments import event, fake_catalogue, fake_invoice, fake_subscription
from app.routes import entree as entree_routes
from tests.test_b0b_temps import _clear, csrf, google, me, run
from tests.test_b0c_paiement import (  # noqa: F401 (the fixtures)
    balance,
    client,
    env,
    fake,
    post_event,
    subscribed,
)
from tests.test_judge import client as judge_client  # noqa: F401 - fixture
from tests.test_judge import start as judge_start

# --- I3: a part asked since replaces the one being read ----------------------------------------


def _doc(pages: int, images: tuple[int, ...] = ()) -> Document:
    return Document(
        "pdf",
        [
            Page(
                n,
                text=f"Page {n}",
                image=ImagePart("image/jpeg", b"x" * 1000) if n in images else None,
            )
            for n in range(1, pages + 1)
        ],
        pages,
    )


def _result(tag: tuple[int, ...]) -> SimpleNamespace:
    return SimpleNamespace(
        tag=tag,
        reading=SimpleNamespace(exercises=[]),
        records=[],
        escalated=False,
        cost_usd=0.0,
    )


class GatedReader:
    """A reading that ends when the test opens its gate (one gate per part)."""

    def __init__(self) -> None:
        self.gates: dict[tuple[int, ...], asyncio.Event] = {}

    def gate(self, pages: tuple[int, ...]) -> asyncio.Event:
        return self.gates.setdefault(pages, asyncio.Event())

    async def read(self, doc: Document, lesson: str = ""):
        key = tuple(p.number for p in doc.pages)
        await asyncio.shield(self.gate(key).wait())
        return _result(key)


@pytest.fixture
def gated(monkeypatch):
    reader = GatedReader()
    monkeypatch.setattr(entree_routes, "reader_for", lambda settings: reader)
    store._UPLOADS.clear()
    yield reader
    store._UPLOADS.clear()


async def test_i3_the_part_asked_last_is_the_one_read(gated) -> None:
    up = store.add(store.Upload(_doc(8), "fp"))
    up.partial = True
    settings = get_settings()
    entree_routes.read_part(up, settings, [1, 2])  # the exercise 2...
    first = up.task
    old_lesson = asyncio.create_task(up.wait())  # the lesson of the exercise 2 waits
    await asyncio.sleep(0)
    entree_routes.read_part(up, settings, [5, 6])  # ...then at once the exercise 5
    new_lesson = asyncio.create_task(up.wait())
    gated.gate((1, 2)).set()  # the old reading finishes first
    await asyncio.sleep(0.01)
    assert first is not None and first.cancelled()
    assert up.result is None and up.error == ""  # never written over the new part
    gated.gate((5, 6)).set()
    assert (await new_lesson).tag == (5, 6)
    assert (await old_lesson).tag == (5, 6)  # a waiter of the old part gets the new one
    assert up.part == (5, 6)


async def test_i3_an_old_reading_that_ends_anyway_writes_nothing(gated) -> None:
    up = store.add(store.Upload(_doc(8), "fp"))
    up.partial = True
    entree_routes.read_part(up, get_settings(), [1, 2])
    old = up.task
    await asyncio.sleep(0)
    # another part took its place without cancelling it (the worst case)
    up.task = asyncio.get_running_loop().create_future()
    gated.gate((1, 2)).set()
    with pytest.raises(asyncio.CancelledError):
        await old
    assert up.result is None and up.error == ""


# --- I2: another notion, whatever the form of the answer ----------------------------------------

BOOSTING = "C'est bon j'ai compris, explique plutôt le boosting au tableau"


def test_i2_another_notion_on_the_board_rewrites_the_plan(judge_client, monkeypatch) -> None:  # noqa: F811
    real = judge.simulated_decision

    def on_the_board(message: str) -> str:
        out = json.loads(real(message))
        if out.get("titre"):  # the model answers « au tableau » (a mini-step) this time
            out |= {"forme": "tableau", "geste": "ecrire", "ecrire": "Le principe du boosting."}
        return json.dumps(out, ensure_ascii=False)

    monkeypatch.setattr(judge, "simulated_decision", on_the_board)
    sid = judge_start(judge_client)
    judge_client.post(f"/generation/fil/{sid}/suite", json={"after": "s1"})
    out = judge_client.post(
        f"/generation/fil/{sid}/intervention", json={"after": "s1", "text": BOOSTING}
    ).json()
    assert out["forme"] == "tableau"
    assert out["plan"] is not None and out["plan"]["titre"].startswith("Le boosting")
    state = judge_client.get(f"/generation/fil/{sid}").json()
    assert state["header"]["title"] == out["plan"]["titre"]
    titles = [p["title"] for p in state["header"]["plan"]]
    assert any("boosting" in t for t in titles)


def _decided(**values) -> judge._Decided:
    base = json.loads(judge.simulated_decision(f"<eleve>\n{BOOSTING}\n</eleve>"))
    return judge._Decided.model_validate(base | values)


def test_i2_a_new_title_without_its_plan_is_refused() -> None:
    assert judge.contradiction(_decided()) == ""
    assert "sans plan" in judge.contradiction(_decided(plan=[]))
    assert "sans plan" in judge.contradiction(_decided(plan=["  "]))
    # « la suite prévue ne convient plus » without a new notion: no plan needed (as before)
    assert judge.contradiction(_decided(plan=[], titre="")) == ""


# --- I4: only the compliment goes ---------------------------------------------------------------


@pytest.mark.parametrize(
    ("said", "kept"),
    [
        (
            "La bonne question à se poser, c'est : que vaut la tension ?",
            "La bonne question à se poser, c'est : que vaut la tension ?",
        ),
        (
            "Pour trouver I, pose-toi la bonne question : quelle loi relie U et R ?",
            "Pour trouver I, pose-toi la bonne question : quelle loi relie U et R ?",
        ),
        ("C'est une bonne question à se poser.", "C'est une bonne question à se poser."),
        ("Oui. Bonne question : on divise U par R.", "Oui. On divise U par R."),
        ("C'est une très bonne question ! Regarde.", "Regarde."),
        ("Bonne question.", ""),
    ],
)
def test_i4_the_praise_only_at_the_start_of_a_sentence(said: str, kept: str) -> None:
    assert judge.no_praise(said) == kept


# --- I5: the pages kept and the memory cap -------------------------------------------------------


def test_i5_only_the_pages_another_exercise_may_read_keep_their_image() -> None:
    store._UPLOADS.clear()
    doc = _doc(10, images=tuple(range(1, 11)))
    doc.source = b"%PDF" + b"0" * 5000
    up = store.add(store.Upload(doc, "fp"))
    up.partial = True
    up.found = [
        Found("1", "Exercice 1", 3, [3]),
        Found("2", "Exercice 2", 6, [6, 7]),
    ]
    up.done(_result((3,)))
    kept = {p.number for p in doc.pages if p.image is not None}
    assert kept == {2, 3, 5, 6, 7}  # each exercise and the page before it
    assert all(p.text for p in doc.pages)  # the texts stay (a notion is looked for in them)
    assert doc.source  # another exercise may still be drawn for the pin
    store._UPLOADS.clear()


def test_i5_the_least_recently_used_documents_are_lightened_past_the_cap(monkeypatch) -> None:
    store._UPLOADS.clear()
    ups = []
    for k in range(3):
        doc = _doc(4, images=(1, 2, 3, 4))
        doc.source = b"0" * 10_000
        up = store.add(store.Upload(doc, f"fp{k}"))
        up.partial = True
        ups.append(up)
    for k, up in enumerate(ups):
        up.last_used = 100.0 + k
    total = sum(u.size for u in ups)
    store.fit(total - 1)
    assert ups[0].size < ups[1].size == ups[2].size  # the oldest one only
    assert ups[0].doc is not None and ups[0].doc.pages[0].text == "Page 1"
    # idle SOURCE_TTL_S: its bytes go, its reading stays
    store.forget_old(now=ups[2].last_used + store.SOURCE_TTL_S + 1)
    assert all(u.size == 0 for u in ups) and len(store._UPLOADS) == 3
    store._UPLOADS.clear()


# --- I1: the Stripe prices compared with the grid --------------------------------------------


def test_i1_a_price_that_differs_from_the_grid_is_said() -> None:
    prices = fake_catalogue()
    assert all(mismatch(plan, price) == "" for plan, price in prices.items())
    old = SimpleNamespace(amount=1499, minutes=420, days=0, currency="eur")
    wrong = mismatch("plus_mensuel", old)
    assert "montant 1499" in wrong and "minutes 420" in wrong
    short_pass = SimpleNamespace(
        amount=grille()["pass"].facture_cents, minutes=grille()["pass"].minutes, days=5
    )
    assert "jours 5" in mismatch("pass", short_pass)


def test_i1_checkout_refused_and_logged_when_stripe_differs(client, caplog) -> None:  # noqa: F811
    from app.routes import paiement as paiement_route

    google(client)
    prices = client.portal.call(fake().prices)
    plus = prices["plus_mensuel"]
    altered = {**prices, "plus_mensuel": type(plus)(**{**plus.__dict__, "amount": 1499})}

    async def stale() -> dict:
        return altered

    fake().prices = stale  # type: ignore[method-assign]
    answer = client.post(
        "/paiement/checkout", json={"offre": "plus_mensuel", "cgv": True}, headers=csrf(client)
    )
    assert answer.status_code == 503
    assert "differs from the grid" in caplog.text
    # the other offers are still sold
    ok = client.post(
        "/paiement/checkout", json={"offre": "plus_annuel", "cgv": True}, headers=csrf(client)
    )
    assert ok.status_code == 200
    # at startup (STRIPE_PROVIDER=stripe): one error line per offer that differs
    found = client.portal.call(paiement_route.check_catalogue, paiement_route.payments())
    assert list(found) == ["plus_mensuel"]


# --- M2, M3: « résiliée » on a pass, a duplicate not refunded ----------------------------------


def test_m2_a_pass_after_a_canceled_plan_is_not_said_resiliee(client) -> None:  # noqa: F811
    from app.accounts.models import Student

    student = subscribed(client)

    async def planned(db):
        row = await db.get(Student, student.id)
        row.cancel_at_period_end = True

    run(client, planned)
    sub = {"id": student.stripe_subscription_id, "customer": student.stripe_customer_id}
    post_event(client, event("customer.subscription.deleted", sub, int(time.time())))
    assert me(client).cancel_at_period_end is False


def test_m3_a_duplicate_not_refunded_is_written_once_refunded_by_hand(client, monkeypatch) -> None:  # noqa: F811
    student = subscribed(client)
    kept = student.stripe_subscription_id
    plans = client.portal.call(fake().prices)
    at = int(time.time())
    meta = {"student_id": student.id, "plan": "plus_annuel"}
    fake().subscriptions["sub_extra"] = fake_subscription(
        "sub_extra", student.stripe_customer_id, plans["plus_annuel"], meta, at, at + 365 * 86400
    )
    invoice = fake_invoice(
        "sub_extra", student.stripe_customer_id, plans["plus_annuel"], at, at + 365 * 86400
    )

    async def refused(invoice, key):
        return None  # Stripe refused the refund: done by hand

    monkeypatch.setattr(fake(), "refund_invoice", refused)
    assert post_event(client, event("invoice.paid", invoice, at)).json()["resultat"] == "doublon"

    async def refunds(db):
        rows = await db.scalars(select(Payment).where(Payment.amount_cents < 0))
        return [r.amount_cents for r in rows]

    assert run(client, refunds) == []  # not refunded: not written
    paid = int(invoice.get("amount_paid") or 0)
    charge = {
        "id": "ch_extra",
        "amount": paid,
        "amount_refunded": paid,
        "customer": student.stripe_customer_id,
        "payment_intent": invoice["payment_intent"],
        "created": at,
    }
    answer = post_event(client, event("charge.refunded", charge, at, {"amount_refunded": 0}))
    assert answer.json()["resultat"] == "doublon"
    assert run(client, refunds) == [-paid]  # written once, by the refund made by hand
    after = me(client)
    assert after.stripe_subscription_id == kept and balance(client)["abonne"] is True


# --- M7: migration 0014 -------------------------------------------------------------------------


def test_m7_migration_0014_sets_debited_for_the_old_lessons(tmp_path, monkeypatch) -> None:
    import sqlite3

    from alembic import command
    from alembic.config import Config

    path = tmp_path / "m.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{path}")
    monkeypatch.chdir(Path(__file__).resolve().parents[1])
    _clear()
    config = Config()
    config.set_main_option("script_location", "migrations")
    command.upgrade(config, "0013")
    with sqlite3.connect(path) as db:
        columns = [r[1] for r in db.execute("PRAGMA table_info(lesson_usage)")]
        assert "debited" in columns
        db.execute(
            "INSERT INTO lesson_usage (id, started_at, last_event_at, minutes, hidden_ms, "
            "debited) VALUES ('old', '2026-12-01', '2026-12-01', 7.5, 0, 0), "
            "('new', '2026-12-01', '2026-12-01', 3.0, 0, 3.0), "
            "('empty', '2026-12-01', '2026-12-01', 0, 0, 0)"
        )
    command.upgrade(config, "0014")
    with sqlite3.connect(path) as db:
        rows = dict(db.execute("SELECT id, debited FROM lesson_usage").fetchall())
    assert rows == {"old": 7.5, "new": 3.0, "empty": 0}
    _clear()


# --- M1: a reading or a lesson belongs to its account -------------------------------------------


def _switch(c: TestClient, cookies: dict[str, str]) -> None:
    c.cookies.clear()
    for k, v in cookies.items():
        c.cookies.set(k, v)


def test_m1_a_reading_and_a_lesson_of_another_account_are_unknown(client, monkeypatch) -> None:  # noqa: F811
    from app.routes import comptes

    google(client)  # account A
    read = client.post("/entree/lire", data={"texte": "Calcule 2 + 2.", "attendre": "true"})
    assert read.status_code == 200, read.text
    lecture = read.json()["id"]
    with client.stream("POST", "/generation/fil", json={"statement": "Calcule 2 + 2."}) as res:
        lesson = "".join(res.iter_text()).split('"id": "', 1)[1].split('"', 1)[0]
    alice = dict(client.cookies.items())
    assert client.get(f"/entree/{lecture}").status_code == 200
    assert client.get(f"/generation/fil/{lesson}/cout").status_code == 200
    # account B, on another browser
    client.cookies.clear()
    client.get("/auth/moi")
    monkeypatch.setenv("GOOGLE_FAKE_EMAIL", "autre@exemple.fr")
    _clear()
    comptes._OWNERS.clear()  # B is asked to the database, never from the cache
    google(client)
    assert client.get(f"/entree/{lecture}").status_code == 404
    assert client.get(f"/entree/{lecture}/vignette").status_code == 404
    assert client.get(f"/generation/fil/{lesson}/cout").status_code == 404
    suite = client.post(f"/generation/fil/{lesson}/suite", json={"after": "s1"})
    assert suite.status_code == 404
    with client.stream("POST", "/generation/fil", json={"lecture": lecture}) as res:
        assert res.status_code == 404
    _switch(client, alice)
    assert client.get(f"/entree/{lecture}").status_code == 200


# --- I6: caps per e-mail and per IP address ------------------------------------------------------


def _link(c: TestClient, email: str):
    return c.post("/auth/email", json={"email": email, "next": "/", "cgu": True}, headers=csrf(c))


def test_i6_no_global_cap_of_magic_links_by_default(client) -> None:  # noqa: F811
    settings = get_settings()
    # V1: a global cap again (30 an hour, the Resend quota), far above one address's own cap
    assert settings.liens_par_heure == 30 and settings.essais_par_jour == 0
    # one address: its own cap (MAGIC_LINKS_PER_HOUR)
    answers = [_link(client, "a@exemple.fr").status_code for _ in range(6)]
    assert answers == [200] * 5 + [429]
    # other addresses go on until the cap of this IP address (LIMITE_LIENS_IP)
    assert _link(client, "b@exemple.fr").status_code == 200


def test_i6_trials_capped_per_ip_address(client, monkeypatch) -> None:  # noqa: F811
    from app.accounts import service
    from app.accounts.models import Student

    monkeypatch.setenv("COMPTES_PAR_IP_JOUR", "2")
    _clear()

    async def claims(db):
        out = []
        for k in range(3):
            student = Student(id=f"stu{k}", email=f"e{k}@exemple.fr")
            db.add(student)
            await db.flush()
            out.append(await service.claim_trial(db, student, None, ip="203.0.113.7"))
        other = Student(id="stu9", email="loin@exemple.fr")
        db.add(other)
        await db.flush()
        out.append(await service.claim_trial(db, other, None, ip="198.51.100.1"))
        return out

    assert run(client, claims) == [True, True, False, True]


# --- M5: a step without its voice ----------------------------------------------------------------


def test_m5_a_step_without_voice_counts_two_minutes_at_most(judge_client) -> None:  # noqa: F811
    from app.routes import generation

    sid = judge_start(judge_client)
    session, _ = generation._FIL[sid]
    assert session.header is not None
    generation._VOICE.pop(sid, None)  # no voice for this lesson
    item = session.header.plan[0]
    item.dur = 600  # written by the model
    assert generation._normal_seconds(session, item.id) == 120.0
    item.dur = 45
    assert generation._normal_seconds(session, item.id) == 45.0


# --- M4: the readings without a lesson are journaled ---------------------------------------------


async def test_m4_a_reading_no_lesson_took_is_journaled(monkeypatch) -> None:
    from app.generation.journal import CallRecord, MemoryJournal
    from app.routes import generation

    journal = MemoryJournal()
    monkeypatch.setattr(generation, "journal_for", lambda settings: journal)
    store._UPLOADS.clear()
    up = store.add(store.Upload(_doc(2), "fp"))
    record = CallRecord("lecture-x", "lecture", "haiku", "h", "premier_jet", cost_usd=0.004)
    up.result = SimpleNamespace(records=[record])
    store.drop(up.id)
    await asyncio.sleep(0.01)
    assert [r.cost_usd for r in journal.records] == [0.004]
    # a reading billed with a lesson is never journaled twice
    up = store.add(store.Upload(_doc(2), "fp"))
    up.result, up.billed = SimpleNamespace(records=[record]), True
    store.drop(up.id)
    await asyncio.sleep(0.01)
    assert len(journal.records) == 1


async def test_m4_a_failed_reading_journals_its_calls(monkeypatch) -> None:
    from app.entree.reading import ReadingError
    from app.generation.journal import CallRecord, MemoryJournal
    from app.routes import generation

    journal = MemoryJournal()
    monkeypatch.setattr(generation, "journal_for", lambda settings: journal)
    record = CallRecord("lecture-x", "lecture", "haiku", "h", "premier_jet", cost_usd=0.01)

    class Failing:
        async def read(self, doc, lesson=""):
            err = ReadingError("lecture")
            err.records = [record]
            raise err

    up = store.add(store.Upload(_doc(2), "fp"))
    with pytest.raises(ReadingError):
        await entree_routes._read(up, Failing())
    await asyncio.sleep(0.01)
    assert [r.cost_usd for r in journal.records] == [0.01]
    store._UPLOADS.clear()
