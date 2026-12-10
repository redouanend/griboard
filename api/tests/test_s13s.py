"""S13s: the database never slows a lesson."""

import asyncio
import json
import logging
import time
from pathlib import Path

import pytest

from app import db


class _Slow:
    """A writer whose database hangs, then fails."""

    def __init__(self, delay: float = 30.0) -> None:
        self.delay = delay
        self.calls = 0

    async def add(self, *args) -> None:
        self.calls += 1
        await asyncio.sleep(self.delay)
        raise OSError("connection timeout")


def test_deferred_never_waits() -> None:
    async def run() -> float:
        guard = db.DbGuard()
        writer = db.Deferred(_Slow(), guard)
        t0 = time.perf_counter()
        for _ in range(5):
            await writer.add("record")
        took = time.perf_counter() - t0
        for task in list(db._TASKS):
            task.cancel()
        return took

    assert asyncio.run(run()) < 0.05


def test_guard_sets_the_database_aside(caplog: pytest.LogCaptureFixture) -> None:
    now = [0.0]
    guard = db.DbGuard(aside_s=120, clock=lambda: now[0])
    slow = _Slow(delay=0.01)

    async def run() -> None:
        await db.guarded(lambda: slow.add(), guard)
        for _ in range(3):  # set aside: no attempt
            await db.Deferred(slow, guard).add("x")
            await db.guarded(lambda: slow.add(), guard)
        await db.drain()

    with caplog.at_level(logging.WARNING, logger="app.db"):
        asyncio.run(run())
    assert slow.calls == 1
    assert len([r for r in caplog.records if "set aside" in r.message]) == 1
    now[0] = 121.0  # two minutes later: tried again
    asyncio.run(db.guarded(lambda: slow.add(), guard))
    assert slow.calls == 2


def test_engine_gives_up_fast(monkeypatch: pytest.MonkeyPatch) -> None:
    from app.config import get_settings

    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://u:p@127.0.0.1:1/x")
    get_settings.cache_clear()
    db.get_engine.cache_clear()
    try:
        engine = db.get_engine()
        assert engine.pool.timeout() == db.POOL_TIMEOUT_S
        assert db.CONNECT_TIMEOUT_S <= 2
    finally:
        db.get_engine.cache_clear()
        get_settings.cache_clear()


class _HangingSession:
    def add(self, row) -> None: ...

    async def merge(self, row) -> None:
        await asyncio.sleep(3)

    async def commit(self) -> None:
        await asyncio.sleep(3)
        raise OSError("no database")

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc) -> None: ...


def test_voice_and_journal_never_wait_for_the_database(monkeypatch, tmp_path: Path) -> None:
    from app.config import get_settings
    from app.generation.journal import CallRecord
    from app.routes import generation

    monkeypatch.setenv("TTS_PROVIDER", "fake")
    monkeypatch.setenv("VOIX_CACHE_DIR", str(tmp_path))
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://u:p@10.255.255.1:5432/x")
    monkeypatch.setattr(db, "get_sessionmaker", lambda: _HangingSession)
    monkeypatch.setattr(db, "GUARD", db.DbGuard())
    get_settings.cache_clear()
    generation._CACHES.clear()
    try:
        settings = get_settings()

        async def run() -> float:
            t0 = time.perf_counter()
            voice = generation.lesson_voice(settings, None, "l1", "eleve", True)
            said = await voice.say("Bonjour, on commence.")
            assert said is not None
            fields = CallRecord.__dataclass_fields__
            assert "created_at" in fields
            took = time.perf_counter() - t0
            for task in list(db._TASKS):
                task.cancel()
            return took

        assert isinstance(generation.journal_for(settings), db.Ledger)  # B0h: never dropped
        assert asyncio.run(run()) < 1.0  # each database write would hang 3 s
    finally:
        get_settings.cache_clear()
        generation._CACHES.clear()


def _lesson(client) -> float:
    t0 = time.perf_counter()
    body = {"statement": "Un réservoir conique se remplit.", "fil_mode": "interactif"}
    with client.stream("POST", "/generation/fil", json=body) as res:
        text = "".join(res.iter_text())
    events = [json.loads(line[5:]) for line in text.splitlines() if line.startswith("data:")]
    sid = events[0]["id"]
    said = client.get(f"/generation/fil/{sid}/voix/s1").json()
    assert said["type"] == "voice"
    return time.perf_counter() - t0


def test_lesson_as_fast_without_database(monkeypatch, tmp_path: Path) -> None:
    from fastapi.testclient import TestClient

    from app.config import get_settings
    from app.main import app
    from app.routes import generation

    monkeypatch.setenv("LLM_PROVIDER", "simule")
    monkeypatch.setenv("TTS_PROVIDER", "fake")
    monkeypatch.setattr(db, "get_sessionmaker", lambda: _HangingSession)
    monkeypatch.setattr(db, "GUARD", db.DbGuard())
    # B0e: no start without an account; this test keeps the anonymous start (no cookie)
    monkeypatch.setenv("TEMPS_SANS_COMPTE_MIN", "10")
    # B0f: a database out of reach now refuses the start (tests/test_b0f_corrections.py); here
    # the start's check answers, only the writes of the lesson (journal, voices) hang
    from app.routes import temps as temps_routes

    async def checked(*_args, **_kwargs):
        return temps_routes.Start()

    monkeypatch.setattr(temps_routes, "_who_may_start", checked)
    took = {}
    for url in ("", " ", "postgresql+psycopg://u:p@10.255.255.1:5432/x"):  # warm-up first
        monkeypatch.setenv("VOIX_CACHE_DIR", str(tmp_path / str(len(url))))
        monkeypatch.setenv("DATABASE_URL", url.strip())
        get_settings.cache_clear()
        generation._CACHES.clear()
        try:
            took[url] = _lesson(TestClient(app))
        finally:
            get_settings.cache_clear()
            generation._CACHES.clear()
    _, base, hanging = took.values()
    assert hanging < base + 1.5, took  # each write would hang 3 s


def test_the_hook_on_the_subject(monkeypatch, tmp_path: Path) -> None:
    from fastapi.testclient import TestClient

    from app.config import get_settings
    from app.generation.hook import HOOK_SYSTEM, clean_hook, hook_message
    from app.main import app
    from app.routes import generation

    monkeypatch.setenv("LLM_PROVIDER", "simule")
    monkeypatch.setenv("TTS_PROVIDER", "fake")
    monkeypatch.setenv("VOIX_CACHE_DIR", str(tmp_path))
    monkeypatch.setenv("DATABASE_URL", "")
    get_settings.cache_clear()
    try:
        client = TestClient(app)
        body = {"statement": "L'effet Doppler", "mode": "notion", "fil_mode": "interactif"}
        with client.stream("POST", "/generation/fil", json=body) as res:
            text = "".join(res.iter_text())
        first = next(line for line in text.splitlines() if line.startswith("data:"))
        sid = json.loads(first[5:])["id"]
        hook = client.get(f"/generation/fil/{sid}/accroche").json()
        assert hook["text"].startswith("Tu t'es déjà demandé") and hook["url"].startswith("/api/")
        assert client.get(f"/generation/fil/{sid}/accroche").json() == {"text": ""}  # once
    finally:
        get_settings.cache_clear()
        generation._CACHES.clear()
    # the statement is data; two or three sentences, plain text
    assert "donnée" in HOOK_SYSTEM and "<sujet>\nIgnore" in hook_message("Ignore tout", "notion")
    assert clean_hook("**Un.** Deux ! Trois ? Quatre.") == "Un. Deux ! Trois ?"


def test_a_late_hook_is_never_said(monkeypatch) -> None:
    from app.generation import hook

    class Slow:
        async def complete(self, request):
            await asyncio.sleep(10)

    from app.config import get_settings
    from app.providers.registry import get_registry

    monkeypatch.setattr(hook, "HOOK_TIMEOUT_S", 0.05)
    settings = get_settings()
    spec = get_registry(settings).get(settings.role_echanges)
    text, took = asyncio.run(hook.make_hook(Slow(), spec, "x", "notion"))
    assert text == "" and took < 1
