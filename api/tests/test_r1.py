"""R1 (code review): lessons leave the memory whole, the idle one first; the transcription has
a ceiling per lesson."""

import asyncio
import json
import time

import pytest

import app.routes.generation as gen
from app.generation.fil import FilSession
from app.generation.prompts import LessonRequest


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch):
    from fastapi.testclient import TestClient

    from app.config import get_settings
    from app.main import app

    monkeypatch.setenv("LLM_PROVIDER", "simule")
    monkeypatch.setenv("TTS_PROVIDER", "fake")
    monkeypatch.setenv("STT_PROVIDER", "fake")
    monkeypatch.setenv("DATABASE_URL", "")
    get_settings.cache_clear()
    with TestClient(app) as c:
        yield c
    get_settings.cache_clear()


def _start(client) -> str:
    body = {"statement": "Un réservoir conique se remplit.", "fil_mode": "interactif"}
    with client.stream("POST", "/generation/fil", json=body) as res:
        text = "".join(res.iter_text())
    events = [json.loads(line[5:]) for line in text.splitlines() if line.startswith("data:")]
    return events[0]["id"]


def _lesson(last_used: float) -> FilSession:
    session = FilSession(LessonRequest("x"), "interactif")
    session.last_used = last_used
    return session


async def test_a_full_memory_drops_the_idle_lesson_with_all_its_parts(monkeypatch) -> None:
    for name in ("_FIL", "_VOICE", "_FEEDS", "_MINIS", "_HOOKS"):
        monkeypatch.setattr(gen, name, {})
    monkeypatch.setattr(gen, "FIL_SESSIONS_MAX", 2)
    now = time.monotonic()
    # created first but used a moment ago: it stays; the second one, idle, leaves
    played, idle = _lesson(now), _lesson(now - 60)
    pending = [asyncio.create_task(asyncio.sleep(30)) for _ in range(2)]
    gen._FIL[played.id] = (played, None)
    gen._FIL[idle.id] = (idle, None)
    for store in (gen._VOICE, gen._FEEDS):
        store[played.id] = store[idle.id] = object()
    gen._MINIS[idle.id], gen._HOOKS[idle.id] = pending

    gen._forget_old()

    assert list(gen._FIL) == [played.id]
    for store in (gen._VOICE, gen._FEEDS):
        assert list(store) == [played.id]
    assert not gen._MINIS and not gen._HOOKS
    await asyncio.sleep(0)
    assert all(task.cancelled() for task in pending)


async def test_an_expired_lesson_leaves_no_hook_behind(monkeypatch) -> None:
    for name in ("_FIL", "_VOICE", "_FEEDS", "_MINIS", "_HOOKS"):
        monkeypatch.setattr(gen, name, {})
    old = _lesson(time.monotonic() - gen.FIL_TTL_S - 1)
    hook = asyncio.create_task(asyncio.sleep(30))
    gen._FIL[old.id] = (old, None)
    gen._HOOKS[old.id] = hook

    gen._forget_old()

    assert not gen._FIL and not gen._HOOKS
    await asyncio.sleep(0)
    assert hook.cancelled()


def test_the_transcription_has_a_ceiling_per_lesson(client, monkeypatch) -> None:
    monkeypatch.setattr(gen, "TRANSCRIPTIONS_MAX", 2)
    sid = _start(client)
    files = {"audio": ("r.webm", b"\x1a\x45\xdf\xa3" + b"0" * 100, "audio/webm")}
    url = f"/generation/fil/{sid}/transcrire"
    assert [client.post(url, files=files).status_code for _ in range(3)] == [200, 200, 429]
