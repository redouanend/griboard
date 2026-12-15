"""SV6: the voice in pieces (VOIX_FLUX) never paid twice, a cut stream caught, the change of tutor.

From the proofs of the review V5 (`docs/revue/v5-preuves/test_v5_flux.py`, points 3 and 7):
a sentence asked again while its stream runs gives one paid call; a stream cut after its first
piece does not leave a dead URL (the backup voice says the whole sentence, served under the
same URL; without one, a clear 410 and a new try the next time); `switch` sets `flux` for the
new tutor's provider. Simulated providers only: no network, no real call.
"""

import asyncio
import json
from pathlib import Path

import pytest

from app.config import get_settings
from app.providers.errors import ProviderHTTPError
from app.providers.tts import FakeTTS, TTSChunk
from app.voice import flux
from app.voice.lesson import LessonVoice, MemoryTtsJournal, VoiceCache, fingerprint
from tests.test_sv5_gemini_flux import LITE, TEXT, VOICES, SlowStream
from tests.test_voices import limited

BACKUP = VOICES["inworld15-mini-mathieu"]


class CutStream(SlowStream):
    """A provider whose stream breaks after its first piece (once `go` is set)."""

    async def stream(self, request):
        self.requests.append(request)
        yield TTSChunk(b"\x01\x00" * 2400)
        await self.go.wait()
        raise ProviderHTTPError(503, "cut")


class CountingFake(FakeTTS):
    def __init__(self, name: str) -> None:
        self.name = name
        self.requests: list = []

    async def synthesize(self, request):
        self.requests.append(request)
        return await super().synthesize(request)


@pytest.fixture(autouse=True)
def _clean():
    yield
    for table in (flux._LIVE, flux._REPLACED, flux._CUT):
        table.clear()


@pytest.fixture
def route(tmp_path: Path, monkeypatch):
    from app.routes import voix

    monkeypatch.setenv("VOIX_CACHE_DIR", str(tmp_path))
    get_settings.cache_clear()
    yield voix
    get_settings.cache_clear()


def voice_of(tmp_path: Path, inner) -> LessonVoice:
    voice = LessonVoice(LITE, limited(inner), VoiceCache(tmp_path), MemoryTtsJournal(), "lecon")
    voice.flux = True
    return voice


# --- 1. point 3: never paid twice -----------------------------------------------------------


async def test_same_sentence_asked_again_while_its_stream_runs_is_paid_once(tmp_path: Path):
    inner = SlowStream()
    voice = voice_of(tmp_path, inner)
    a = await asyncio.wait_for(voice.say(TEXT, "s1-0"), 2)
    # the same beat asked again (F1: /voix/<step> asked at each « temps », then for the whole
    # step) while the first stream still runs
    b = await asyncio.wait_for(voice.say(TEXT, "s1-0"), 2)
    assert a is not None and b is not None
    assert b.url == a.url and b.duration_s == a.duration_s  # the same stream, the same URL
    assert voice.cache.streaming.keys() == {a.hash}
    inner.go.set()
    await voice.drain()
    assert len(inner.requests) == 1, f"{len(inner.requests)} paid streams for one sentence"
    assert voice.cache.streaming == {} and voice.cache.inflight == {}
    # whole now: from the cache, still one call; one paid record for the lesson
    c = await voice.say(TEXT, "s1-0")
    assert c is not None and c == voice.cache.get(a.hash) and len(inner.requests) == 1
    assert [r.outcome for r in voice.journal.records] == ["ok"]
    assert voice.calls == 1


async def test_another_lesson_joins_the_stream_under_way(tmp_path: Path):
    inner = SlowStream()
    voice = voice_of(tmp_path, inner)
    other = LessonVoice(LITE, voice.tts, voice.cache, MemoryTtsJournal(), "autre")
    other.flux = True
    a = await asyncio.wait_for(voice.say(TEXT), 2)
    b = await asyncio.wait_for(other.say(TEXT), 2)
    assert b == a and [r.outcome for r in other.journal.records] == ["cache"]
    # `cached_beat` (never synthesizes) gives it too, without waiting
    beat = await asyncio.wait_for(other.cached_beat(TEXT), 1)
    assert beat is not None and beat["url"] == a.url
    inner.go.set()
    await voice.drain()
    assert len(inner.requests) == 1


async def test_the_same_step_asked_at_each_beat_pays_each_sentence_once(tmp_path: Path):
    inner = SlowStream()
    voice = voice_of(tmp_path, inner)
    beats = ["Un cône se remplit.", "Son volume vaut un tiers de pi r carré h."]
    first = await asyncio.wait_for(voice._step("s1", beats[:1], []), 2)
    whole = await asyncio.wait_for(voice._step("s1", beats, []), 2)  # the first one still runs
    assert whole["beats"][0]["url"] == first["beats"][0]["url"]
    inner.go.set()
    await voice.drain()
    assert len(inner.requests) == 2  # two sentences, two calls


# --- 2. point 7A: a stream cut after its first piece ------------------------------------------


async def test_a_cut_stream_is_said_again_by_the_backup_voice(tmp_path: Path, route):
    inner, backup = CutStream(), CountingFake("inworld")
    voice = voice_of(tmp_path, inner)
    voice.backups = [(BACKUP, limited(backup))]
    said = await asyncio.wait_for(voice.say(TEXT, "s1-0"), 2)
    assert said is not None and said.hash == fingerprint(LITE, TEXT)
    again = asyncio.create_task(voice.say(TEXT, "s1-0"))  # asked again before the cut
    inner.go.set()
    await voice.drain()
    assert (await again) == said
    # the URL given to the player answers: the whole sentence, said by the backup voice
    response = await route.lesson_audio(f"{said.hash}.wav")
    assert response.status_code == 200 and response.headers["cache-control"] == "no-store"
    other = fingerprint(BACKUP, TEXT)
    assert Path(response.path) == voice.cache.path(other, "wav")
    # cached under the backup voice's fingerprint: the tutor's own voice is not replaced
    assert voice.cache.get(other) is not None and voice.cache.get(said.hash) is None
    assert [(r.voice, r.outcome) for r in voice.journal.records] == [
        (LITE.name, "erreur"),
        (BACKUP.name, "ok"),
    ]
    assert voice.journal.records[0].error.startswith("flux coupé")
    # asked again: the backup's file with its real duration and words, no call at all
    later = await voice.say(TEXT, "s1-0")
    assert later is not None and later.hash == other and later.words
    assert len(inner.requests) == 1 and len(backup.requests) == 1
    assert voice.cache.streaming == {}


async def test_a_cut_stream_without_backup_answers_clearly_then_is_tried_again(
    tmp_path: Path, route
):
    inner = CutStream()
    voice = voice_of(tmp_path, inner)
    said = await asyncio.wait_for(voice.say(TEXT, "s1-0"), 2)
    inner.go.set()
    await voice.drain()
    assert said is not None and flux.live(said.hash) is None
    response = await route.lesson_audio(f"{said.hash}.wav")
    assert response.status_code == 410  # the player: subtitle alone
    body = json.loads(response.body)
    assert body["code"] == "flux_coupe" and "flux coupé" in body["detail"]
    assert voice.cache.streaming == {}
    # asked again: a new try (the only second call: after a failure), the URL lives again
    voice.tts = limited(healthy := SlowStream())
    retry = await asyncio.wait_for(voice.say(TEXT, "s1-0"), 2)
    assert retry is not None and retry.url == said.url and flux.live(said.hash) is not None
    healthy.go.set()
    await voice.drain()
    assert len(inner.requests) == 1 and len(healthy.requests) == 1
    whole = await route.lesson_audio(f"{said.hash}.wav")
    assert whole.status_code == 200 and "immutable" in whole.headers["cache-control"]


async def test_a_backup_that_fails_too_leaves_a_clear_answer(tmp_path: Path, route):
    class Broken(FakeTTS):
        name = "inworld"

        async def synthesize(self, request):
            raise ProviderHTTPError(400, "bad")

    inner = CutStream()
    voice = voice_of(tmp_path, inner)
    voice.backups = [(BACKUP, limited(Broken()))]
    said = await asyncio.wait_for(voice.say(TEXT), 2)
    inner.go.set()
    await voice.drain()
    assert said is not None
    assert (await route.lesson_audio(f"{said.hash}.wav")).status_code == 410
    assert [r.outcome for r in voice.journal.records] == ["erreur", "erreur"]


async def test_a_file_never_streamed_is_still_unknown(route):
    assert (await route.lesson_audio(f"{'b' * 32}.wav")).status_code == 404


# --- 3. point 7B: the change of tutor ---------------------------------------------------------


async def test_switch_sets_flux_for_the_new_voice(tmp_path: Path):
    voice = voice_of(tmp_path, SlowStream())
    voice.switch(BACKUP, limited(FakeTTS(name="inworld")), flux=False)
    assert voice.spec == BACKUP and not voice.flux
    voice.switch(LITE, limited(SlowStream()), flux=True)
    assert voice.flux
    voice.switch(BACKUP)  # not said: unchanged
    assert voice.flux


def test_the_route_recomputes_flux_after_a_change_of_tutor(monkeypatch, tmp_path: Path):
    from fastapi.testclient import TestClient

    from app.main import app
    from app.routes import generation
    from tests.test_s11d import _start

    monkeypatch.setenv("LLM_PROVIDER", "simule")
    monkeypatch.setenv("TTS_PROVIDER", "fake")
    monkeypatch.setenv("VOIX_CACHE_DIR", str(tmp_path))
    monkeypatch.setenv("DATABASE_URL", "")
    monkeypatch.setenv("VOIX_FLUX", "inworld")  # only the Inworld tutors in pieces
    get_settings.cache_clear()
    generation._CACHES.clear()
    try:
        client = TestClient(app)
        sid = _start(client, tuteur="lea")[0]["id"]
        voice = generation._VOICE[sid]
        assert voice.spec.provider == "speechify" and not voice.flux
        client.post(f"/generation/fil/{sid}/tuteur", json={"tuteur": "hugo"})
        assert voice.spec.provider == "inworld" and voice.flux
        client.post(f"/generation/fil/{sid}/tuteur", json={"tuteur": "ines"})
        assert voice.spec.provider == "speechify" and not voice.flux
    finally:
        get_settings.cache_clear()
        generation._CACHES.clear()
