"""R14 (retour 82): the database is never set aside at the start of a lesson.

Cause reproduced: the start fires many writes at once (voice cache rows, cost journals,
minutes), each its own task; with 5 + 10 connections and a pool timeout of 2 s, a full pool set
the whole database aside; and the warm-up of the API, taken up right after step 1, computed in a
thread that took the GIL from the event loop: a write then timed out with a bare `TimeoutError`
(the empty « () » of the log). SQLite always; Postgres when TEST_POSTGRES_URL is set (the CI).
No paid call: simulated lesson, fake voice, fake Google."""

import asyncio
import json
import logging
import os
import threading
import time
from urllib.parse import parse_qs, urlsplit

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import exc as sa_exc
from sqlalchemy import text

from app import db, warm
from app.config import get_settings
from app.db import get_engine, get_sessionmaker
from app.main import app
from app.routes import comptes, generation
from app.routes import temps as temps_routes

PG = os.environ.get("TEST_POSTGRES_URL", "")
BASES = ["sqlite", pytest.param("postgres", marks=pytest.mark.skipif(not PG, reason="no Postgres"))]


# --- the guard (pure) ----------------------------------------------------------------------------


def test_the_log_always_names_the_error() -> None:
    assert db.described(TimeoutError()) == "TimeoutError, sans message"
    assert db.described(OSError("refused")) == "OSError: refused"


def test_a_full_pool_or_a_slow_write_is_not_a_database_out_of_reach(caplog) -> None:
    guard = db.DbGuard()

    async def full() -> None:
        raise sa_exc.TimeoutError("QueuePool limit of size 5 overflow 10 reached")

    async def slow() -> None:
        raise TimeoutError

    async def fine() -> None:
        return None

    async def run() -> None:
        await db.guarded(full, guard)
        await db.guarded(slow, guard)
        await db.guarded(fine, guard)  # a write that works: the count starts again
        await db.guarded(slow, guard)
        await db.guarded(slow, guard)

    with caplog.at_level(logging.WARNING, logger="app.db"):
        asyncio.run(run())
    assert guard.available()  # before R14: set aside 2 min at the first one
    assert any("TimeoutError, sans message" in r.message for r in caplog.records)
    assert not any("()" in r.message for r in caplog.records)
    asyncio.run(db.guarded(slow, guard))  # the 3rd slow write in a row: the database is busy
    assert not guard.available()


def test_background_writes_take_a_few_slots_and_never_time_out_waiting(monkeypatch) -> None:
    # T2: shorter writes and a shorter limit (the whole run, 1 s, is longer than the limit)
    monkeypatch.setattr(db, "WRITE_TIMEOUT_S", 0.5)
    seen = {"now": 0, "most": 0, "done": 0}

    class Writer:
        async def add(self, _i) -> None:
            seen["now"] += 1
            seen["most"] = max(seen["most"], seen["now"])
            await asyncio.sleep(0.02)
            seen["now"] -= 1
            seen["done"] += 1

    async def run() -> bool:
        guard = db.DbGuard()
        writer = db.Deferred(Writer(), guard)
        for i in range(200):  # the wait for a slot is never counted in WRITE_TIMEOUT_S
            await writer.add(i)
        await db.drain()
        return guard.available()

    assert asyncio.run(run())
    assert seen["most"] == db.WRITE_SLOTS and seen["done"] == 200


def test_the_routes_of_a_lesson_never_hold_a_session_of_the_database() -> None:
    """A session taken by a dependency stays open for the whole request (voice, model,
    layout): the routes of a lesson open their own, for one read or write."""

    def calls(dependant) -> set:
        out = {dependant.call}
        for sub in dependant.dependencies:
            out |= calls(sub)
        return out

    from app.routes import entree, examen, scenario, voix

    checked = 0
    for router in (generation.router, scenario.router, voix.router, entree.router, examen.router):
        for route in router.routes:
            if not hasattr(route, "dependant"):
                continue
            path = route.path
            checked += 1
            assert comptes.database not in calls(route.dependant), path
    assert checked > 40


# --- 30 requests of the start at once ----------------------------------------------------------


def _clear() -> None:
    get_settings.cache_clear()
    get_engine.cache_clear()
    get_sessionmaker.cache_clear()
    comptes.email_sender.cache_clear()
    comptes.google_oauth.cache_clear()
    generation._CACHES.clear()


@pytest.fixture
def base(request, tmp_path, monkeypatch):
    if request.param == "postgres":
        url = PG
    else:
        url = f"sqlite+aiosqlite:///{tmp_path / 'r14.db'}"
    monkeypatch.setenv("DATABASE_URL", url)
    monkeypatch.setenv("DB_CREATE_ALL", "true")
    monkeypatch.setenv("EMAIL_PROVIDER", "fake")
    monkeypatch.setenv("GOOGLE_OAUTH_PROVIDER", "fake")
    monkeypatch.setenv("GOOGLE_FAKE_EMAIL", f"r14-{request.param}-{time.time_ns()}@exemple.fr")
    monkeypatch.setenv("PUBLIC_URL", "https://griboard.test")
    monkeypatch.setenv("LLM_PROVIDER", "simule")
    monkeypatch.setenv("TTS_PROVIDER", "fake")
    monkeypatch.setenv("STT_PROVIDER", "fake")
    monkeypatch.setenv("VOIX_CACHE_DIR", str(tmp_path / "voix"))
    monkeypatch.setattr(db, "GUARD", db.DbGuard())
    monkeypatch.setattr(temps_routes, "START_GUARD", db.DbGuard(name="départ"))
    return request.param


def _sign_in(c: TestClient) -> None:
    c.get("/auth/moi")
    start = c.get("/auth/google", params={"age": "17", "cgu": "1"}, follow_redirects=False)
    query = {k: v[0] for k, v in parse_qs(urlsplit(start.headers["location"]).query).items()}
    back = c.get("/auth/google/callback", params=query, follow_redirects=False)
    assert back.headers["location"].endswith("compte=ok")


async def _start_at_once(c: TestClient, lessons: int = 6) -> list[int]:
    """30 requests at once, as a start does: lessons (each with its voice), the balance, the
    minutes; and the writes they make (voice cache rows, cost journals) all in the background."""
    headers = {"X-CSRF-Token": c.cookies.get("gb_csrf") or ""}
    run = time.time_ns() % 10**9  # Postgres keeps the lessons of the runs before
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(
        transport=transport, base_url="https://testserver", cookies=dict(c.cookies.items())
    ) as h:

        async def lesson(i: int) -> int:
            body = {
                "statement": f"Un réservoir conique se remplit ({i}).",
                "fil_mode": "interactif",
            }
            res = await h.post("/generation/fil", json=body, timeout=60)
            if res.status_code != 200:
                return res.status_code
            first = next(line for line in res.text.splitlines() if line.startswith("data:"))
            sid = json.loads(first[5:])["id"]
            voices = await asyncio.gather(
                h.get(f"/generation/fil/{sid}/voix/_debut"), h.get(f"/generation/fil/{sid}/voix/s1")
            )
            return max(v.status_code for v in voices)

        async def balance() -> int:
            return (await h.get("/temps")).status_code

        async def minutes(i: int) -> int:
            body = {"morceaux": [{"ms": 1000, "vitesse": 1, "etat": "actif"}]}
            return (
                await h.post(f"/temps/lecon/R14x{run}x{i}", json=body, headers=headers)
            ).status_code

        jobs = [lesson(i) for i in range(lessons)]
        jobs += [balance() for _ in range(12)]
        jobs += [minutes(i) for i in range(30 - len(jobs))]
        codes = list(await asyncio.gather(*jobs))
    await db.drain()
    return codes


@pytest.mark.parametrize("base", BASES, indirect=True)
def test_thirty_requests_of_the_start_at_once_never_set_the_database_aside(base, caplog) -> None:
    _clear()
    try:
        with caplog.at_level(logging.WARNING), TestClient(app, base_url="https://testserver") as c:
            _sign_in(c)
            codes = c.portal.call(_start_at_once, c)

            async def rows() -> int:
                async with get_sessionmaker()() as s:
                    return (await s.execute(text("select count(*) from tts_cache"))).scalar_one()

            cached = c.portal.call(rows)
            c.portal.call(get_engine().dispose)
    finally:
        _clear()
    assert codes and all(code == 200 for code in codes), str(codes)
    assert db.GUARD.available() and temps_routes.START_GUARD.available()
    assert not [r.message for r in caplog.records if "set aside" in r.message]
    assert cached > 0  # the voice cache rows were written, not dropped


# --- the bench: a start just after a restart, the warm-up still to do ---------------------------


@pytest.mark.parametrize("base", BASES, indirect=True)
def test_a_start_right_after_a_restart_does_not_meet_the_warm_up(base, caplog, monkeypatch) -> None:
    """The warm-up pieces are slowed down (a thread that keeps the GIL 0.6 s; 1.5 s on the dev PC,
    shortened in T2: the order is what is checked, not the length);
    the first lesson starts at once: no piece runs while it asks the API, no error, nothing set
    aside."""
    ran: list[tuple[float, float]] = []

    def hog() -> None:  # pure Python: keeps the GIL as fontTools does
        t, x = time.monotonic(), 0
        while time.monotonic() - t < 0.6:
            x += sum(i * i for i in range(2000))
        ran.append((t, time.monotonic()))

    monkeypatch.setattr(warm, "pieces", lambda: [(f"lourd {i}", hog) for i in range(3)])
    # D4: 1.5 s of quiet (was 0.5 s): on a loaded machine (xdist, CI) two calls of the start
    # may lie more than 0.5 s apart, and a piece then ran between them
    monkeypatch.setattr(warm, "QUIET_S", 1.5)
    monkeypatch.setattr(warm, "_last_active", float("-inf"))
    _clear()
    try:
        with caplog.at_level(logging.WARNING), TestClient(app, base_url="https://testserver") as c:
            _sign_in(c)
            t0 = time.monotonic()
            codes = c.portal.call(_start_at_once, c)
            t1 = time.monotonic()
            deadline = time.monotonic() + 30
            while len(ran) < 3 and time.monotonic() < deadline:  # done once the API is quiet
                time.sleep(0.2)
            c.portal.call(get_engine().dispose)
    finally:
        _clear()
    assert all(code == 200 for code in codes), str(codes)
    assert db.GUARD.available() and temps_routes.START_GUARD.available()
    assert not [r.message for r in caplog.records if r.levelno >= logging.ERROR]
    assert not [r.message for r in caplog.records if "set aside" in r.message]
    assert len(ran) == 3  # the warm-up still happens, after
    # at most the piece already running when the lesson came (the sign-in is quick)
    # D4: 0.3 s of slack (was 0.05 s) for the first call to reach the API on a loaded machine
    during = [(a, b) for a, b in ran if a > t0 + 0.3 and a < t1]
    assert not during, (t0, t1, ran)


def test_the_warm_up_waits_while_a_lesson_asks_the_api(monkeypatch) -> None:
    monkeypatch.setattr(warm, "QUIET_S", 0.3)
    monkeypatch.setattr(warm, "_last_active", float("-inf"))
    assert not warm.busy()
    warm.active()
    assert warm.busy()
    time.sleep(0.35)
    assert not warm.busy()
    with warm.starting():
        assert warm.busy()


def test_the_pool_is_opened_before_the_warm_up(monkeypatch) -> None:
    opened: list[str] = []

    async def pool() -> int:
        opened.append("pool")
        return 0

    monkeypatch.setattr(db, "open_pool", pool)
    monkeypatch.setattr(warm, "pieces", lambda: [("x", lambda: opened.append("piece"))])
    monkeypatch.setattr(warm, "_last_active", float("-inf"))
    asyncio.run(warm.warm())
    assert opened == ["pool", "piece"]


@pytest.mark.skipif(not PG, reason="no Postgres")
def test_open_pool_on_postgres(monkeypatch) -> None:
    monkeypatch.setenv("DATABASE_URL", PG)
    _clear()
    try:

        async def run() -> int:
            n = await db.open_pool()
            await get_engine().dispose()
            return n

        assert asyncio.run(run()) == db.POOL_SIZE
    finally:
        _clear()


def test_a_thread_that_keeps_the_gil_no_longer_sets_the_database_aside(tmp_path) -> None:
    """The mechanism of retour 82, alone: many writes while a thread computes."""
    stop = threading.Event()

    def hog() -> None:
        while not stop.is_set():
            sum(i * i for i in range(5000))

    class Writer:
        async def add(self, _i) -> None:
            await asyncio.sleep(0.01)

    async def run() -> bool:
        guard = db.DbGuard()
        writer = db.Deferred(Writer(), guard)
        for i in range(100):
            await writer.add(i)
        await db.drain()
        return guard.available()

    thread = threading.Thread(target=hog, daemon=True)
    thread.start()
    try:
        assert asyncio.run(run())
    finally:
        stop.set()
        thread.join()


def test_the_check_of_a_start_meets_the_row_written_meanwhile(monkeypatch) -> None:
    """Found by the bench on Postgres: `started` (background) and the check after a slow start
    inserted the same lesson at once; the duplicate key set the starts aside and stopped the
    lesson. Now tried again once (the row is there: taken over)."""
    tries: list[int] = []

    async def racing(*_args, **_kwargs):
        tries.append(1)
        if len(tries) == 1:
            raise sa_exc.IntegrityError("INSERT lesson_usage", {}, Exception("duplicate key"))
        return temps_routes.Start(student_id="s")

    monkeypatch.setattr(temps_routes, "_who_may_start", racing)
    guard = db.DbGuard(name="départ")
    monkeypatch.setattr(temps_routes, "START_GUARD", guard)
    got = asyncio.run(temps_routes._may_start({}, get_settings(), "L1"))
    assert got.student_id == "s" and len(tries) == 2 and guard.available()


def test_a_start_check_that_fails_for_a_bug_does_not_set_the_database_aside(monkeypatch) -> None:
    guard = db.DbGuard(name="départ")
    monkeypatch.setattr(temps_routes, "START_GUARD", guard)
    temps_routes._start_failed(ValueError("a bug"))
    assert guard.available()
    temps_routes._start_failed(OSError("connection refused"))
    assert not guard.available()
