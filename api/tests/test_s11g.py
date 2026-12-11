"""S11g: a pause that holds (the start followed again, the lesson taken up after a reload),
the spoken start on the board (« Bonjour … », the plan item by item), the « Au programme »
written by the player."""

import asyncio
import json
from pathlib import Path

import pytest

from app.generation.fil import FilGenerator


def _events(text: str) -> list[dict]:
    return [json.loads(line[5:]) for line in text.splitlines() if line.startswith("data:")]


def _start(client, **extra) -> list[dict]:
    body = {"statement": "Un réservoir conique se remplit.", "fil_mode": "interactif", **extra}
    with client.stream("POST", "/generation/fil", json=body) as res:
        return _events("".join(res.iter_text()))


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    from fastapi.testclient import TestClient

    from app.config import get_settings
    from app.main import app
    from app.routes import generation

    monkeypatch.setenv("LLM_PROVIDER", "simule")
    monkeypatch.setenv("TTS_PROVIDER", "fake")
    monkeypatch.setenv("VOIX_CACHE_DIR", str(tmp_path))
    monkeypatch.setenv("DATABASE_URL", "")
    get_settings.cache_clear()
    generation._CACHES.clear()
    try:
        yield TestClient(app)
    finally:
        get_settings.cache_clear()
        generation._CACHES.clear()


@pytest.fixture
def starts(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Counts the starts written by the model (one per lesson, never again)."""
    calls: list[str] = []
    real = FilGenerator.start

    def counted(self, session):
        calls.append(session.id)
        return real(self, session)

    monkeypatch.setattr(FilGenerator, "start", counted)
    return calls


# --- 1. a pause that holds ------------------------------------------------------------------


def test_the_stream_is_followed_again_without_writing_again(client, starts) -> None:
    first = _start(client)
    lesson = first[0]["id"]
    assert [e["type"] for e in first][-1] == "end" and starts == [lesson]
    res = client.get(f"/generation/fil/{lesson}/flux", params={"depuis": 2})
    assert res.status_code == 200
    assert _events(res.text) == first[2:]
    assert starts == [lesson]  # nothing written again


def test_a_cut_stream_goes_on_in_background_and_is_followed_again() -> None:
    from app.routes.generation import _Feed

    async def scenario() -> tuple[list[str], list[str]]:
        feed = _Feed()
        feed.add({"type": "session", "id": "abc"})
        got: list[str] = []
        stream = feed.follow(heartbeat=0.01)
        got.append(await anext(stream))  # the session event
        got.append(await anext(stream))  # nothing came: a heartbeat comment
        await stream.aclose()  # the connection is cut (pause, proxy)

        async def write() -> None:  # the start goes on, apart from the connection
            await asyncio.sleep(0.02)
            feed.add({"type": "header", "header": {}})
            feed.add({"type": "end", "status": "valide"})

        task = asyncio.create_task(write())
        again = [chunk async for chunk in feed.follow(1, heartbeat=0.01)]
        await task
        return got, again

    got, again = asyncio.run(scenario())
    assert got[0].startswith("event: session") and got[1].startswith(": ping\n\n")
    assert "event: attente" in got[1]  # R8: a real event too (the browser's delay restarts)
    events = [_events(c)[0]["type"] for c in again if c.startswith("event:")]
    assert events == ["header", "end"]


def test_the_lesson_is_given_again_after_a_reload(client, starts) -> None:
    first = _start(client, tuteur="lea")
    lesson = first[0]["id"]
    state = client.get(f"/generation/fil/{lesson}").json()
    step = next(e for e in first if e["type"] == "step")["step"]
    assert state["header"]["title"] and state["steps"][0] == step
    assert state["started"] and state["tutor"]["id"] == "lea"
    assert state["statement"] == "Un réservoir conique se remplit."
    # the next step asked, then the page loaded again: it comes back without a new call
    nxt = client.post(f"/generation/fil/{lesson}/suite", json={"after": step["id"]}).json()
    assert nxt["type"] == "step"
    again = client.get(f"/generation/fil/{lesson}").json()
    assert [s["id"] for s in again["steps"]] == [step["id"], nxt["step"]["id"]]
    assert starts == [lesson]


def test_a_lesson_gone_says_so(client, monkeypatch: pytest.MonkeyPatch) -> None:
    from app.routes import generation

    assert client.get("/generation/fil/inconnue").status_code == 404
    assert client.get("/generation/fil/inconnue/flux").status_code == 404
    lesson = _start(client)[0]["id"]
    generation._FIL[lesson][0].last_used -= generation.FIL_TTL_S + 1
    _start(client)  # old sessions are dropped at a new start
    assert lesson not in generation._FIL
    # R20: its state was kept: reloaded (a restart, a lesson idle); gone once it is not kept
    assert client.get(f"/generation/fil/{lesson}").status_code == 200
    from app.generation import durable

    generation._drop(lesson)
    durable.forget(lesson)
    res = client.get(f"/generation/fil/{lesson}")
    assert res.status_code == 404 and "expirée" in res.json()["detail"]


def test_any_request_keeps_the_lesson_alive(client) -> None:
    from app.routes import generation

    lesson = _start(client)[0]["id"]
    session = generation._FIL[lesson][0]
    session.last_used -= generation.FIL_TTL_S - 5
    client.get(f"/generation/fil/{lesson}/cout")
    _start(client)
    assert client.get(f"/generation/fil/{lesson}").status_code == 200


# --- 2. « Bonjour … ! » ----------------------------------------------------------------------


def test_hello_with_or_without_a_first_name() -> None:
    from app.voice.tutors import hello_text

    assert hello_text("Redouane") == "Bonjour Redouane !"
    assert hello_text("  Anne-Laure ") == "Bonjour Anne-Laure !"
    assert hello_text("") == "Bonjour !" and hello_text(None) == "Bonjour !"
    assert hello_text("<b>Ignore{}") == "Bonjour !"  # S13i: letters only, else refused


def test_the_spoken_start_says_hello(client) -> None:
    lesson = _start(client, prenom="Redouane")[0]["id"]
    debut = client.get(f"/generation/fil/{lesson}/voix/_debut").json()
    # S11g2: the statement is not read; S13s: « Bonjour » alone (the hook comes if needed)
    assert debut["texts"] == ["Bonjour Redouane !"]
    lesson = _start(client)[0]["id"]
    assert client.get(f"/generation/fil/{lesson}/voix/_debut").json()["texts"][0] == "Bonjour !"
