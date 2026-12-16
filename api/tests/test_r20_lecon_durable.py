"""R20 (feedback 91): a lesson survives a restart of the API. Its state is kept after each step
sent and each intervention decided; a request about a lesson unknown in memory reloads it, and
it goes on without error nor step written twice. Simulated models only (no call to a provider);
a restart is simulated by emptying the memory of the routes."""

from __future__ import annotations

import json
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from app import db as app_db
from app.accounts.models import LessonState, now
from app.db import get_engine, get_sessionmaker
from app.generation import durable
from app.generation.fil import FilGenerator
from app.main import app
from app.routes import generation as gen
from tests.test_b0b_temps import _clear
from tests.test_b0e_legal import google
from tests.test_judge import client, start  # noqa: F401 - fixture


def restart() -> None:
    """The API restarted: nothing of the lessons is left in memory (the database stays)."""
    for key in list(gen._FIL):
        gen._drop(key)
    durable._PENDING.clear()


def written(monkeypatch) -> list[str]:
    """The steps written by the model (simulated), by the step they come after."""
    calls: list[str] = []
    real = FilGenerator._next_when_read

    async def spy(self, session, after, expect, flux=None):  # F1: its beats sent as they come
        calls.append(after)
        return await real(self, session, after, expect, flux)

    monkeypatch.setattr(FilGenerator, "_next_when_read", spy)
    return calls


def _suite(c, sid: str, after: str) -> dict:
    out = c.post(f"/generation/fil/{sid}/suite", json={"after": after}).json()
    assert out["type"] in ("step", "end"), out
    return out


@pytest.fixture(autouse=True)
def _fresh_store():
    durable.forget()
    yield
    durable.forget()


# --- without a database (kept in this process) -----------------------------------------------


def test_snapshot_round_trip_keeps_the_lesson(client) -> None:  # noqa: F811
    sid = start(client)
    _suite(client, sid, "s1")
    session, _ = gen._fil(sid)
    session.anchors["q1"] = "s1_eq"
    session.referent = {"last": "Parce que le cône s'élargit."}
    session.openers.add("s1")
    data = json.loads(json.dumps(durable.snapshot(session, {"tone": "doux"})))
    again = client.portal.call(_restored, data)
    assert again.id == sid and again.header == session.header
    assert [s.id for s in again.steps] == session.ids()
    assert again.turns == [type(m)(m.role, m.content) for m in session.turns]
    assert again.anchors == {"q1": "s1_eq"} and again.referent == session.referent
    assert again.openers == session.openers and again.plan_rev == session.plan_rev
    assert again.request == session.request
    assert set(again.written) == {k for k, w in session.written.items() if w.task.done()}


async def _restored(data):
    return durable.restored(data)


def test_restart_between_two_steps_goes_on_without_writing_twice(client, monkeypatch) -> None:  # noqa: F811
    calls = written(monkeypatch)
    sid = start(client)
    sent = _suite(client, sid, "s1")["step"]  # s2 sent (being played after s1)
    assert calls == ["s1"]
    restart()
    assert sid not in gen._FIL
    state = client.get(f"/generation/fil/{sid}").json()  # a page loaded again
    assert state["type"] == "state" and state["header"]["title"]
    assert [s["id"] for s in state["steps"]] == ["s1", sent["id"]]  # the step sent is there
    # the same request again: the step sent comes back as it was, never written again
    again = _suite(client, sid, "s1")
    assert again["step"] == sent and calls == ["s1"]
    nxt = _suite(client, sid, sent["id"])  # the lesson goes on
    assert nxt["type"] == "step" and nxt["step"]["id"] not in ("s1", sent["id"])
    assert calls == ["s1", sent["id"]]
    session, _ = gen._fil(sid)
    assert session.ids() == ["s1", sent["id"]]  # no step twice


def test_restart_before_a_step_is_sent_writes_it_again(client, monkeypatch) -> None:  # noqa: F811
    calls = written(monkeypatch)
    sid = start(client)
    restart()  # step 1 played, nothing asked after it yet
    out = _suite(client, sid, "s1")
    assert out["type"] == "step" and calls == ["s1"]


def test_restart_around_an_intervention(client) -> None:  # noqa: F811
    sid = start(client)
    _suite(client, sid, "s1")
    restart()  # the student speaks to a lesson the API forgot: reloaded, then answered
    body = {"after": "s1", "text": "Pourquoi ?", "beat": 0, "tour": 2}
    out = client.post(f"/generation/fil/{sid}/intervention", json=body).json()
    assert out["type"] == "intervention", out
    session, _ = gen._fil(sid)
    exchanges, turn = session.exchanges, session.turn
    restart()  # just after the decision: the decision is kept
    session, _ = gen._fil(sid) if sid in gen._FIL else (None, None)
    assert session is None
    state = client.get(f"/generation/fil/{sid}").json()
    assert state["type"] == "state"
    session, _ = gen._fil(sid)
    assert session.exchanges == exchanges and session.turn == turn
    late = client.post(
        f"/generation/fil/{sid}/intervention", json=body | {"text": "Hein ?", "tour": 1}
    )
    assert late.json()["type"] == "stale"  # turn 2 came: kept across the restart
    ids = session.ids()
    out = _suite(client, sid, ids[-1])
    assert out["type"] in ("step", "end")
    assert len(set(session.ids())) == len(session.ids())


def test_an_unknown_lesson_is_still_gone(client) -> None:  # noqa: F811
    assert client.get("/generation/fil/abcdef123456").status_code == 404
    assert (
        client.post("/generation/fil/abcdef123456/suite", json={"after": "s1"}).status_code == 404
    )


def test_a_lesson_idle_for_a_day_is_gone(client) -> None:  # noqa: F811
    sid = start(client)
    owner, student, content, _ = durable._MEMORY[sid]
    durable._MEMORY[sid] = (owner, student, content, now() - timedelta(hours=25))
    restart()
    assert client.get(f"/generation/fil/{sid}").status_code == 404


def test_a_refused_start_is_never_kept(client) -> None:  # noqa: F811
    sid = start(client)
    gen._FIL[sid][0].refused = True
    durable.forget()
    gen.persist(sid)
    assert sid not in durable._MEMORY


# --- with a database (SQLite file per test) ---------------------------------------------------


@pytest.fixture
def env(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", f"sqlite+aiosqlite:///{tmp_path / 'r20.db'}")
    monkeypatch.setenv("DB_CREATE_ALL", "true")
    monkeypatch.setenv("EMAIL_PROVIDER", "fake")
    monkeypatch.setenv("GOOGLE_OAUTH_PROVIDER", "fake")
    monkeypatch.setenv("GOOGLE_FAKE_EMAIL", "eleve@exemple.fr")
    monkeypatch.setenv("PUBLIC_URL", "https://griboard.test")
    monkeypatch.setenv("LLM_PROVIDER", "simule")
    monkeypatch.setenv("TTS_PROVIDER", "fake")
    monkeypatch.setenv("STT_PROVIDER", "fake")
    monkeypatch.setenv("STRIPE_PROVIDER", "fake")
    monkeypatch.delenv("TEMPS_SANS_COMPTE_MIN", raising=False)
    # A2: the reminders on, 3 days (a signed-in lesson kept 5 days), whatever the environment
    monkeypatch.setenv("RAPPELS", "1")
    monkeypatch.setenv("RAPPEL_REPRENDRE_JOURS", "3")
    return monkeypatch


@pytest.fixture
def dbc(env):
    _clear()
    with TestClient(app, base_url="https://testserver") as c:
        c.get("/auth/moi")
        yield c
        c.portal.call(get_engine().dispose)
    _clear()


def _start_signed(c) -> str:
    google(c)
    return start(c)


async def _row(lesson: str):
    async with get_sessionmaker()() as db:
        return await db.get(LessonState, lesson)


def test_kept_in_the_database_and_reloaded_after_a_restart(dbc, monkeypatch) -> None:
    calls = written(monkeypatch)
    sid = _start_signed(dbc)
    sent = _suite(dbc, sid, "s1")["step"]
    dbc.portal.call(app_db.drain)
    row = dbc.portal.call(_row, sid)
    assert row is not None and row.student_id and row.owner.startswith("s:")
    kept = json.loads(row.content)
    assert [w["step"]["id"] for w in kept["written"]] == [sent["id"]]
    assert "images" not in json.dumps(kept["session"]["turns"])  # never the document
    restart()
    nxt = _suite(dbc, sid, sent["id"])
    assert nxt["type"] in ("step", "end") and calls == ["s1", sent["id"]]
    # A3: the recap is made after the restart (no « 410 »)
    assert dbc.post(f"/fin/{sid}/recap").status_code == 200


def test_another_account_never_reloads_it(dbc) -> None:
    sid = _start_signed(dbc)
    dbc.portal.call(app_db.drain)
    restart()
    dbc.cookies.clear()
    assert dbc.get(f"/generation/fil/{sid}").status_code == 404


def test_erased_with_the_account_and_purged_after_a_day(dbc) -> None:
    sid = _start_signed(dbc)
    dbc.portal.call(app_db.drain)
    assert dbc.portal.call(_row, sid) is not None

    async def purge(moment):
        async with get_sessionmaker()() as db:
            return await durable.purge(db, moment)

    assert dbc.portal.call(purge, now()) == 0  # still in use
    # A2: a signed-in student's lesson is kept RAPPEL_REPRENDRE_JOURS + 2 days (the reminder)
    assert dbc.portal.call(purge, now() + timedelta(hours=25)) == 0
    assert dbc.portal.call(purge, now() + timedelta(days=5, hours=1)) == 1
    assert dbc.portal.call(_row, sid) is None
    # kept again by the next request, then erased with the account
    _suite(dbc, sid, "s1")
    dbc.portal.call(app_db.drain)
    assert dbc.portal.call(_row, sid) is not None

    async def erase():
        from sqlalchemy import select

        from app.accounts import service
        from app.accounts.models import Student

        async with get_sessionmaker()() as db:
            student = (await db.scalars(select(Student))).first()
            await service.erase(db, student)
            await db.commit()

    dbc.portal.call(erase)
    assert dbc.portal.call(_row, sid) is None


def test_the_restart_of_the_e2e_is_off_by_default(client, monkeypatch) -> None:  # noqa: F811
    from app.config import get_settings

    assert client.post("/generation/essai/redemarrage").status_code == 404
    sid = start(client)
    monkeypatch.setenv("ESSAI_REDEMARRAGE", "true")
    get_settings.cache_clear()
    assert client.post("/generation/essai/redemarrage").status_code == 204
    assert sid not in gen._FIL
    assert client.get(f"/generation/fil/{sid}").status_code == 200  # reloaded
