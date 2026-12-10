"""B0h: the cost of a lesson on /admin is the cost of /generation/fil/{id}/cout.

Seen on 10/12: a lesson cost 0,0825 $ on /cout and ≈ 0,046 $ on /admin. Cause found in the
code: any failed background write (a second insert of the same voice in `tts_cache`, a value too
long, a slow pool) set the database aside for 2 minutes, and every journal write of those 2
minutes was dropped without a word. Now only a connection error sets it aside, and the cost
records wait in a `Ledger` until they are written. Simulated lesson, fake voice; no paid call."""

import asyncio
import json

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import exc as sa_exc

from app import db as db_module
from app.db import DbGuard, Ledger, drain, get_engine, guarded
from app.main import app
from app.routes import generation
from app.voice import journal as voice_journal
from tests.test_b0b_temps import (
    _clear,
    env,  # noqa: F401 (the fixture)
    google,
)


def _offline() -> sa_exc.OperationalError:
    return sa_exc.OperationalError("INSERT", {}, ConnectionRefusedError("down"))


class Flaky:
    def __init__(self, fail: list[BaseException]) -> None:
        self.fail = list(fail)
        self.rows: list[str] = []

    async def add(self, record: str) -> None:
        if self.fail:
            raise self.fail.pop(0)
        self.rows.append(record)


def test_a_refused_write_no_longer_sets_the_database_aside() -> None:
    guard = DbGuard()

    async def refused() -> None:
        raise sa_exc.IntegrityError("INSERT tts_cache", {}, Exception("duplicate key"))

    async def offline() -> None:
        raise _offline()

    asyncio.run(guarded(refused, guard))
    assert guard.available()  # before B0h: aside 2 min, every journal write dropped
    asyncio.run(guarded(offline, guard))
    assert not guard.available()


def test_ledger_keeps_the_records_while_the_database_is_away() -> None:
    async def go() -> list[str]:
        guard = DbGuard()
        inner = Flaky([_offline()])
        ledger = Ledger(inner, guard)
        await ledger.add("a")
        await drain()
        assert not guard.available() and list(ledger.pending) == [("a",)]
        await ledger.add("b")  # aside: waits, nothing tried
        await drain()
        assert inner.rows == []
        guard.reset()
        await ledger.add("c")
        await drain()
        db_module._LEDGERS.remove(ledger)
        return inner.rows

    assert asyncio.run(go()) == ["a", "b", "c"]  # all written, in order


def test_ledger_drops_only_a_record_the_database_refuses() -> None:
    async def go() -> tuple[list[str], bool]:
        guard = DbGuard()
        inner = Flaky([sa_exc.DataError("INSERT", {}, Exception("value too long"))])
        ledger = Ledger(inner, guard)
        for name in ("bad", "ok1", "ok2"):
            await ledger.add(name)
        await drain()
        await ledger.flush()
        db_module._LEDGERS.remove(ledger)
        return inner.rows, guard.available()

    assert asyncio.run(go()) == (["ok1", "ok2"], True)


def _start(client) -> str:
    body = {"statement": "Un réservoir conique se remplit.", "fil_mode": "interactif"}
    with client.stream("POST", "/generation/fil", json=body) as res:
        text = "".join(res.iter_text())
    events = [json.loads(line[5:]) for line in text.splitlines() if line.startswith("data:")]
    return events[0]["id"]


@pytest.mark.parametrize("outage", [False, True])
def test_admin_cost_of_a_lesson_is_its_cout(env, tmp_path, monkeypatch, outage) -> None:  # noqa: F811
    env.setenv("LLM_PROVIDER", "simule")
    env.setenv("VOIX_CACHE_DIR", str(tmp_path / "voix"))
    env.setenv("ADMIN_EMAILS", "eleve@exemple.fr")
    if outage:  # the database refuses the first voice records (connection), then comes back
        real = voice_journal.TtsDbJournal.add
        fails = [_offline(), _offline()]

        async def flaky(self, record):
            if fails:
                raise fails.pop(0)
            return await real(self, record)

        monkeypatch.setattr(voice_journal.TtsDbJournal, "add", flaky)
    _clear()
    generation._CACHES.clear()
    db_module.GUARD.reset()
    try:
        with TestClient(app, base_url="https://testserver") as c:
            c.get("/auth/moi")
            google(c)
            sid = _start(c)
            c.get(f"/generation/fil/{sid}/voix/s1")
            nxt = c.post(f"/generation/fil/{sid}/suite", json={"after": "s1"}).json()
            c.get(f"/generation/fil/{sid}/voix/{nxt['step']['id']}")
            c.portal.call(drain)
            cout = c.get(f"/generation/fil/{sid}/cout").json()
            assert cout["voice_cost_usd"] > 0 and cout["text_cost_usd"] > 0
            board = c.get("/admin/tableau").json()
            mine = board["eleves"][0]["cout_usd"]["total"]
            assert mine == pytest.approx(cout["total_cost_usd"], abs=1e-4)
            assert board["cout"]["hors_lecons_usd"]["total"] == pytest.approx(0.0, abs=1e-6)
            resume = c.get("/admin/resume").json()
            assert resume["eleves"][0]["cout_usd"] == pytest.approx(
                cout["total_cost_usd"], abs=1e-4
            )
            c.portal.call(get_engine().dispose)
    finally:
        db_module.GUARD.reset()
        _clear()
        generation._CACHES.clear()
