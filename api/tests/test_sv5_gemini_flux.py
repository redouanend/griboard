"""SV5: Gemini TTS streamed, the first sound measured, the switch of the tutors ready.

The stream of each adapter read from a simulated answer (Gemini server-sent events, Inworld
newline-delimited JSON, Speechify raw bytes); a lesson sentence given to the player at its
first piece and served while the rest comes; `cli voix latence` (first piece, whole call,
decision); VOIX_TUTEURS=gemini; the emotion through a tutor's Gemini voice; the cost at the
right price before and after 01/01/2027. No network, no real call.
"""

import argparse
import asyncio
import base64
import json
from datetime import date
from pathlib import Path

import httpx2 as httpx
import pytest

from app.config import Settings
from app.providers.errors import ProviderCreditError, ProviderHTTPError
from app.providers.gemini_tts import GeminiTTS
from app.providers.inworld_tts import InworldTTS
from app.providers.speechify_tts import SpeechifyTTS
from app.providers.tts import FakeTTS, TTSChunk, TTSRequest, streamed_result
from app.providers.voices import cost, emotion_style, estimate, load, token_prices
from app.voice import cli as voice_cli
from app.voice import flux, latence
from app.voice.lesson import LessonVoice, MemoryTtsJournal, VoiceCache, fingerprint
from app.voice.tutors import load as load_tutors
from tests.test_voices import body_of, limited, transport

VOICES = load()
LITE = VOICES["gemini-lite-tuteur-zephyr"]
TEXT = "Le volume du cône vaut un tiers de pi r carré h."


def sse(events: list[dict]) -> bytes:
    out = ""
    for e in events:
        out += f"event: {e['event_type']}\ndata: {json.dumps(e)}\n\n"
    return (out + "event: done\ndata: [DONE]\n\n").encode()


def audio_delta(pcm: bytes) -> dict:
    data = base64.b64encode(pcm).decode()
    return {"event_type": "step.delta", "index": 0, "delta": {"type": "audio", "data": data}}


class SlowStream:
    """A provider that streams three pieces and waits for `go` before the last two."""

    name = "gemini"

    def __init__(self, fail_first: Exception | None = None) -> None:
        self.go = asyncio.Event()
        self.requests: list[TTSRequest] = []
        self.fail_first = fail_first

    async def synthesize(self, request: TTSRequest):  # pragma: no cover - not used
        raise AssertionError("the stream is used")

    async def stream(self, request: TTSRequest):
        self.requests.append(request)
        if self.fail_first:
            raise self.fail_first
        pieces = [b"\x01\x00" * 2400, b"\x02\x00" * 2400, b"\x03\x00" * 2400]
        yield TTSChunk(pieces[0])
        await self.go.wait()
        for p in pieces[1:]:
            yield TTSChunk(p)
        yield TTSChunk(result=streamed_result(pieces, input_tokens=20, audio_tokens=8))

    async def voices(self, language: str = "fr-FR"):  # pragma: no cover
        return []


# --- 1. the adapters stream --------------------------------------------------------------


async def test_gemini_stream_pieces_then_the_whole() -> None:
    seen: list[httpx.Request] = []
    events = [
        {"event_type": "interaction.created", "interaction": {"id": "i"}},
        {"event_type": "step.start", "index": 0, "step": {"type": "model_output"}},
        audio_delta(b"\x01\x00" * 100),
        {"event_type": "something.new"},  # unknown: skipped
        audio_delta(b"\x02\x00" * 300),
        {"event_type": "step.stop", "index": 0},
        {
            "event_type": "interaction.completed",
            "interaction": {"usage": {"total_input_tokens": 31, "total_output_tokens": 9}},
        },
    ]
    answer = lambda r: httpx.Response(200, content=sse(events))  # noqa: E731
    tts = GeminiTTS("g", transport=transport(answer, seen))
    request = LITE.request(TEXT, emotion=emotion_style("etonne", "gemini"))
    chunks = [c async for c in tts.stream(request)]
    assert [len(c.pcm) for c in chunks[:2]] == [200, 600]
    whole = chunks[-1].result
    assert whole is not None and whole.audio.startswith(b"RIFF")
    assert whole.duration_s == pytest.approx(400 / 24000)
    assert (whole.input_tokens, whole.audio_tokens) == (31, 9)
    body = body_of(seen[0])
    assert body["stream"] is True and body["model"] == "gemini-3.8-flash-lite-tts"
    assert body["response_format"]["mime_type"] == "audio/l16"
    style = body["input"][0]["content"][0]["annotations"][0]["style"]
    assert LITE.style in style and emotion_style("etonne", "gemini") in style


async def test_gemini_stream_error_event_and_empty_stream() -> None:
    events = [{"event_type": "error", "error": {"code": 429, "message": "slow down"}}]
    tts = GeminiTTS(
        "g", transport=transport(lambda r: httpx.Response(200, content=sse(events)), [])
    )
    with pytest.raises(ProviderHTTPError) as err:
        [c async for c in tts.stream(LITE.request(TEXT))]
    assert err.value.status == 429 and err.value.retryable
    empty = GeminiTTS("g", transport=transport(lambda r: httpx.Response(200, content=sse([])), []))
    with pytest.raises(ProviderHTTPError):
        [c async for c in empty.stream(LITE.request(TEXT))]


async def test_inworld_stream_ndjson() -> None:
    seen: list[httpx.Request] = []
    lines = [
        {
            "result": {
                "audioContent": base64.b64encode(b"\x01\x00" * 50).decode(),
                "usage": {"processedCharactersCount": 48},
            }
        },
        {
            "result": {
                "audioContent": base64.b64encode(b"\x02\x00" * 50).decode(),
                "usage": {"processedCharactersCount": 0},
            }
        },
    ]
    content = "\n".join(json.dumps(x) for x in lines).encode()
    tts = InworldTTS("k", transport=transport(lambda r: httpx.Response(200, content=content), seen))
    chunks = [c async for c in tts.stream(VOICES["inworld15-mini-mathieu"].request(TEXT))]
    assert len(chunks) == 3 and chunks[-1].result.billed_chars == 48
    assert seen[0].url.path == "/tts/v1/voice:stream"
    assert body_of(seen[0])["audioConfig"]["audioEncoding"] == "PCM"
    bad = b'{"error": {"code": 8, "message": "quota"}}'
    tts = InworldTTS("k", transport=transport(lambda r: httpx.Response(200, content=bad), []))
    with pytest.raises(ProviderHTTPError) as err:
        [c async for c in tts.stream(VOICES["inworld15-mini-mathieu"].request(TEXT))]
    assert err.value.status == 429


async def test_speechify_stream_raw_pcm_keeps_whole_samples() -> None:
    seen: list[httpx.Request] = []
    content = b"\x01" * 1001  # an odd byte waits
    tts = SpeechifyTTS(
        "k", transport=transport(lambda r: httpx.Response(200, content=content), seen)
    )
    chunks = [c async for c in tts.stream(VOICES["speechify-romain"].request(TEXT))]
    assert all(len(c.pcm) % 2 == 0 for c in chunks)
    assert seen[0].url.path == "/v1/audio/stream" and seen[0].headers["accept"] == "audio/pcm"


async def test_the_first_piece_is_received_before_the_end() -> None:
    inner = SlowStream()
    tts = limited(inner)
    stream = tts.stream(TTSRequest(TEXT))
    first = await anext(stream)
    assert first.pcm and not inner.go.is_set()  # the rest is not there yet
    inner.go.set()
    rest = [c async for c in stream]
    assert rest[-1].result is not None


async def test_a_provider_without_stream_gives_one_piece() -> None:
    tts = limited(FakeTTS(name="speechify"))
    del_stream = type("NoStream", (), {"name": "x", "synthesize": FakeTTS().synthesize})()
    assert tts.streams
    chunks = [c async for c in limited(del_stream).stream(TTSRequest(TEXT))]
    assert len(chunks) == 1 and chunks[0].result is not None


# --- 2. the lesson plays the first pieces while the rest comes ------------------------------


async def test_a_lesson_sentence_is_given_at_its_first_piece(tmp_path: Path) -> None:
    inner = SlowStream()
    voice = LessonVoice(LITE, limited(inner), VoiceCache(tmp_path), MemoryTtsJournal())
    voice.flux = True
    said = await asyncio.wait_for(voice.say(TEXT, "s1-0"), 2)
    assert said is not None and said.ext == "wav" and said.words == []
    assert said.duration_s == pytest.approx(len(TEXT.split()) / LITE.words_per_s, rel=0.01)
    live = flux.live(said.hash)
    assert live is not None and voice.cache.get(said.hash) is None
    # the route serves what came: the header and the first piece, before the end
    reader = live.read()
    header = await anext(reader)
    assert header.startswith(b"RIFF") and header[40:44] == b"\xff\xff\xff\xff"
    assert await anext(reader) == b"\x01\x00" * 2400
    inner.go.set()
    rest = [p async for p in reader]
    assert rest == [b"\x02\x00" * 2400, b"\x03\x00" * 2400]
    await voice.drain()
    assert flux.live(said.hash) is None and voice.cache.get(said.hash) is not None
    [record] = voice.journal.records
    assert record.outcome == "ok" and record.audio_tokens == 8
    assert record.cost_usd == pytest.approx(
        cost(LITE, TEXT, streamed_result([b""], input_tokens=20, audio_tokens=8))
    )


async def test_the_route_streams_a_sentence_being_said(tmp_path: Path, monkeypatch) -> None:
    from app.routes import voix as route

    monkeypatch.setenv("VOIX_CACHE_DIR", str(tmp_path))
    from app.config import get_settings

    get_settings.cache_clear()
    digest = "a" * 32
    live = flux.open_flux(digest)
    live.push(b"\x05\x00" * 10)
    response = await route.lesson_audio(f"{digest}.wav")
    assert response.headers["cache-control"] == "no-store"
    body = response.body_iterator
    assert (await anext(body)).startswith(b"RIFF")
    assert await anext(body) == b"\x05\x00" * 10
    flux.close_flux(digest, live)
    assert [p async for p in body] == []
    missing = await route.lesson_audio(f"{digest}.wav")
    assert missing.status_code == 404
    get_settings.cache_clear()


async def test_a_stream_failing_before_its_first_piece_goes_to_the_backup(tmp_path: Path) -> None:
    inner = SlowStream(ProviderHTTPError(400, "bad"))
    voice = LessonVoice(LITE, limited(inner), VoiceCache(tmp_path), MemoryTtsJournal())
    voice.flux = True
    voice.backups = [(VOICES["inworld15-mini-mathieu"], limited(FakeTTS(name="inworld")))]
    said = await voice.say(TEXT)
    assert said is not None and said.hash == fingerprint(VOICES["inworld15-mini-mathieu"], TEXT)
    assert [r.outcome for r in voice.journal.records] == ["erreur", "ok"]


async def test_without_voix_flux_the_sentence_is_whole(tmp_path: Path) -> None:
    voice = LessonVoice(LITE, limited(FakeTTS(name="gemini")), VoiceCache(tmp_path))
    said = await voice.say(TEXT)
    assert said is not None and voice.cache.get(said.hash) is not None


def test_voix_flux_turns_the_stream_on(tmp_path: Path) -> None:
    from app.routes.generation import lesson_voice

    base = {"voix_cache_dir": str(tmp_path), "tts_provider": "fake"}
    on = Settings(_env_file=None, voix_flux="gemini", **base)
    assert lesson_voice(on, LITE.name, "l", "", True).flux
    assert not lesson_voice(on, "speechify-romain", "l", "", True).flux
    assert not lesson_voice(Settings(_env_file=None, **base), LITE.name, "l", "", True).flux


# --- 3. the switch of the tutors, ready -------------------------------------------------------


def test_voix_tuteurs_gemini_gives_each_tutor_its_voice() -> None:
    tutors = load_tutors(voices=set(VOICES), forced_voice="gemini").tutors
    assert {t: s.voice for t, s in tutors.items()} == {
        "lea": "gemini-lite-tuteur-zephyr",
        "hugo": "gemini-lite-tuteur-puck",
        "ines": "gemini-lite-tuteur-sulafat",
        "samuel": "gemini-lite-tuteur-charon",
    }
    for tutor in tutors.values():
        spec = VOICES[tutor.voice]
        assert spec.model == "gemini-3.8-flash-lite-tts" and not spec.word_timings
        assert spec.timbre == ("aigue" if tutor.gender == "femme" else "grave")


async def test_the_emotion_reaches_a_tutor_gemini_voice(tmp_path: Path) -> None:
    inner = SlowStream()
    inner.go.set()
    voice = LessonVoice(LITE, limited(inner), VoiceCache(tmp_path), MemoryTtsJournal())
    voice.flux = True
    plain = await voice.say(TEXT)
    moved = await voice.say(TEXT, emotion="bluffe")
    await voice.drain()
    assert plain.hash != moved.hash == fingerprint(LITE, TEXT, "bluffe")
    assert [r.emotion for r in inner.requests] == ["", emotion_style("bluffe", "gemini")]
    assert GeminiTTS.style(inner.requests[1]).startswith(LITE.style)
    # the words of a Gemini voice are estimated by the player (no timings)
    beat = await voice.beat("s1", TEXT)
    assert beat is not None and beat["words"] is None


async def test_relances_with_the_gemini_set(tmp_path: Path, capsys) -> None:
    args = argparse.Namespace(
        tuteur="", budget=1.0, sortie=tmp_path, simule=True, jeu="gemini", estimer=True
    )
    assert await voice_cli.relances(args) == 0
    out = capsys.readouterr().out
    assert "coût estimé" in out and "gemini-lite-tuteur-zephyr" in out


# --- 4. the cost at the right price -------------------------------------------------------


def test_the_price_changes_on_the_first_of_january_2027() -> None:
    result = streamed_result([b"\x00\x00" * 24000], input_tokens=1000, audio_tokens=1500)
    before, after = date(2026, 12, 31), date(2027, 1, 1)
    assert token_prices(LITE, before) == (0.50, 6.00)
    assert token_prices(LITE, after) == (1.00, 12.00)
    assert cost(LITE, TEXT, result, before) == pytest.approx((1000 * 0.5 + 1500 * 6) / 1e6)
    assert cost(LITE, TEXT, result, after) == pytest.approx((1000 * 1 + 1500 * 12) / 1e6)
    assert estimate(LITE, TEXT, after) == pytest.approx(2 * estimate(LITE, TEXT, before))
    flash = VOICES["gemini-flash-charon"]
    assert token_prices(flash, after) == (1.00, 18.00)
    assert token_prices(VOICES["speechify-romain"], after) == (0.0, 0.0)  # by characters


# --- 5. the measure of the first sound --------------------------------------------------------


async def test_measure_first_piece_and_whole_call() -> None:
    inner = SlowStream()

    async def release() -> None:
        await asyncio.sleep(0.05)
        inner.go.set()

    task = asyncio.create_task(release())
    m = await latence.measure_one(
        LITE, limited(inner), "reaction-4", "reaction", TEXT, "bluffe", "r"
    )
    await task
    assert m.streamed and m.pieces == 3
    assert m.first_s < 0.05 <= m.total_s
    assert m.cost_usd > 0 and inner.requests[0].emotion == emotion_style("bluffe", "gemini")


def test_latence_sentences_and_budget() -> None:
    found = latence.sentences()
    assert [k for _p, k, _t, _e in found] == ["etape"] * 4 + ["reaction"] * 4
    assert latence.estimated_cost([VOICES[n] for n in latence.VOICES]) < 0.10


def test_cli_latence_simulated(tmp_path: Path, capsys) -> None:
    (tmp_path / "couts.md").write_text("# Coûts\n\n## Autre\n\nà garder\n", "utf-8")
    args = argparse.Namespace(voix="latence", budget=None, sortie=tmp_path, simule=True)
    assert voice_cli.latence(args) == 0
    text = (tmp_path / "couts.md").read_text("utf-8")
    assert "à garder" in text and text.count(latence.SECTION) == 1
    assert all(n in text for n in latence.VOICES)
    assert voice_cli.latence(args) == 0  # again: the section replaced, not added
    assert (tmp_path / "couts.md").read_text("utf-8").count(latence.SECTION) == 1
    assert voice_cli.latence(argparse.Namespace(**{**vars(args), "budget": 0.01})) == 3


async def test_a_voice_without_credit_is_skipped(tmp_path: Path) -> None:
    class NoCredit(SlowStream):
        name = "speechify"

    tts = {"speechify": limited(NoCredit(ProviderCreditError(402, "payment required")))}
    run = latence.LatencyRun(tmp_path, [VOICES["speechify-romain"]], tts.__getitem__)
    await run.go()
    assert "pas de crédit" in run.skipped["speechify-romain"] and run.measures == []


def m(voice: str, first: float, cost_usd: float = 0.001, kind: str = "etape") -> latence.Measure:
    return latence.Measure("r", voice, "x", "p", kind, 10, first, first + 1, 6.0, cost_usd)


def test_the_decision_rule() -> None:
    fast = {v: [m(v, 1.0), m(v, 1.4)] for v in latence.TUTOR_VOICES}
    assert "Décision : Gemini" in "\n".join(latence.decision(fast, VOICES))
    peak = {**fast, latence.TUTOR_VOICES[0]: [m(latence.TUTOR_VOICES[0], 4.0)]}
    slow = {v: [m(v, 2.5)] for v in latence.TUTOR_VOICES}
    for case in (peak, slow):
        case = {
            **case,
            latence.INWORLD: [m(latence.INWORLD, 0.5, 0.001)],
            latence.SPEECHIFY: [m(latence.SPEECHIFY, 0.5, 0.002)],
        }
        text = "\n".join(latence.decision(case, VOICES))
        assert "pas Gemini" in text and "**Inworld 1.5 Mini**" in text
        assert "pas de voix de femme française" in text
    assert "pas encore" in latence.decision({}, VOICES)[0]
