"""S11 voices: the four TTS adapters against fake servers, the voice registry, the audio
helpers, the samples command (`--simule`) and the routes of /dev/voix.

No network: every adapter gets an `httpx2.MockTransport` answering in the shapes of the
official documentation (read on 02/12/2026).
"""

import asyncio
import base64
import json
from pathlib import Path
from typing import Any

import httpx2 as httpx
import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import app
from app.providers.audio import mp3_duration, silent_wav, wav_duration, wav_from_pcm
from app.providers.errors import (
    ProviderConfigError,
    ProviderHTTPError,
    ProviderRetriesExhaustedError,
)
from app.providers.gemini_tts import GeminiTTS
from app.providers.google_tts import GoogleTTS
from app.providers.inworld_tts import InworldTTS
from app.providers.limits import CallLimiter
from app.providers.speechify_tts import SpeechifyTTS
from app.providers.tts import FakeTTS, LimitedTTS, TTSRequest, TTSResult, build_tts
from app.providers.voices import VoiceSpec, cost, estimate, load, parse
from app.routes import voix as voix_routes
from app.scenario.cli import main as cli_main
from app.voice import samples
from app.voice.journal import TtsJsonlJournal


def mp3_frames(n: int) -> bytes:
    """n MPEG-1 layer III frames, 128 kbit/s, 44.1 kHz (417 bytes, 1152 samples each)."""
    header = bytes([0xFF, 0xFB, 0x90, 0x00])
    return b"ID3" + bytes([4, 0, 0, 0, 0, 0, 2]) + b"\x00\x00" + (header + b"\x00" * 413) * n


MP3 = mp3_frames(100)  # 100 × 1152 / 44100 = 2.612 s
MP3_SECONDS = 100 * 1152 / 44100
B64_MP3 = base64.b64encode(MP3).decode()

Handler = Any


def transport(handler: Handler, seen: list[httpx.Request]) -> httpx.MockTransport:
    def wrapped(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return handler(request)

    return httpx.MockTransport(wrapped)


def limited(inner: Any, **kw: Any) -> LimitedTTS:
    values: dict[str, Any] = {
        "provider_timeout_s": 1.0,
        "provider_max_retries": 2,
        "provider_backoff_base_s": 0.001,
        "provider_backoff_max_s": 0.002,
    }
    values.update(kw)
    return LimitedTTS(inner, CallLimiter.from_settings("tts", Settings(_env_file=None, **values)))


def body_of(request: httpx.Request) -> dict:
    return json.loads(request.content)


# --- audio helpers ---------------------------------------------------------------------


def test_mp3_duration_counts_frames_after_id3() -> None:
    assert mp3_duration(MP3) == pytest.approx(MP3_SECONDS)
    assert mp3_duration(b"not audio") == 0.0


def test_wav_round_trip() -> None:
    wav = wav_from_pcm(b"\x00\x00" * 24000, rate=24000)
    assert wav_duration(wav) == pytest.approx(1.0)
    assert wav_duration(silent_wav(2.5)) == pytest.approx(2.5)
    assert wav_duration(b"RIFF") == 0.0


# --- adapters --------------------------------------------------------------------------


def test_google_request_and_answer() -> None:
    seen: list[httpx.Request] = []
    tts = GoogleTTS(
        "k",
        transport=transport(lambda r: httpx.Response(200, json={"audioContent": B64_MP3}), seen),
    )
    result = asyncio.run(limited(tts).synthesize(TTSRequest("Bonjour", voice="fr-FR-Neural2-G")))
    req = seen[0]
    assert req.url.path == "/v1/text:synthesize"
    assert req.headers["x-goog-api-key"] == "k"
    body = body_of(req)
    assert body["voice"] == {"languageCode": "fr-FR", "name": "fr-FR-Neural2-G"}
    assert body["audioConfig"]["audioEncoding"] == "MP3"
    assert result.audio == MP3 and result.mime_type == "audio/mpeg"
    assert result.duration_s == pytest.approx(MP3_SECONDS)
    assert result.words == [] and result.billed_chars == 7


def test_speechify_request_words_and_billing() -> None:
    seen: list[httpx.Request] = []
    answer = {
        "audio_data": B64_MP3,
        "audio_format": "mp3",
        "billable_characters_count": 12,
        "speech_marks": {
            "chunks": [
                {"type": "word", "value": "Bien", "start_time": 120, "end_time": 400},
                {"type": "word", "value": "vu", "start_time": 420, "end_time": 700},
            ]
        },
    }
    tts = SpeechifyTTS("s", transport=transport(lambda r: httpx.Response(200, json=answer), seen))
    req = TTSRequest("Bien vu !", voice="romain-agent", model="simba-3.5")
    result = asyncio.run(limited(tts).synthesize(req))
    assert seen[0].url.path == "/v1/audio/speech"
    assert seen[0].headers["authorization"] == "Bearer s"
    assert body_of(seen[0]) == {
        "input": "Bien vu !",
        "voice_id": "romain-agent",
        "audio_format": "mp3",
        "model": "simba-3.5",
        "language": "fr-FR",
    }
    assert [(w.word, w.start_s, w.end_s) for w in result.words] == [
        ("Bien", 0.12, 0.4),
        ("vu", 0.42, 0.7),
    ]
    assert result.billed_chars == 12


def test_inworld_request_words_and_usage() -> None:
    seen: list[httpx.Request] = []
    answer = {
        "audioContent": B64_MP3,
        "usage": {"processedCharactersCount": 9, "modelId": "inworld-tts-2-flash"},
        "timestampInfo": {
            "wordAlignment": {
                "words": ["Bien", "vu"],
                "wordStartTimeSeconds": [0.1, 0.5],
                "wordEndTimeSeconds": [0.4, 0.8],
            }
        },
    }
    tts = InworldTTS(
        "aW46a2V5", transport=transport(lambda r: httpx.Response(200, json=answer), seen)
    )
    result = asyncio.run(limited(tts).synthesize(TTSRequest("Bien vu !", voice="Alain")))
    assert seen[0].url.path == "/tts/v1/voice"
    assert seen[0].headers["authorization"] == "Basic aW46a2V5"
    body = body_of(seen[0])
    assert body["timestampType"] == "WORD" and body["modelId"] == "inworld-tts-2-flash"
    assert body["audioConfig"]["audioEncoding"] == "MP3"
    assert [w.word for w in result.words] == ["Bien", "vu"]
    assert result.words[1].end_s == 0.8
    assert result.billed_chars == 9 and result.model == "inworld-tts-2-flash"


def test_gemini_interactions_wav_and_pcm() -> None:
    wav = wav_from_pcm(b"\x00\x00" * 24000, rate=24000)  # 1 s
    answer = {
        "model": "gemini-3.8-flash-tts",
        "steps": [
            {
                "type": "model_output",
                "content": [
                    {
                        "type": "audio",
                        "mime_type": "audio/wav",
                        "data": base64.b64encode(wav).decode(),
                    }
                ],
            }
        ],
        "usage": {"total_input_tokens": 30, "total_output_tokens": 25},
    }
    seen: list[httpx.Request] = []
    tts = GeminiTTS("g", transport=transport(lambda r: httpx.Response(200, json=answer), seen))
    req = TTSRequest("Bonjour", voice="Charon", model="gemini-3.8-flash-tts", style="chaleureux")
    result = asyncio.run(limited(tts).synthesize(req))
    assert seen[0].url.path == "/v1beta/interactions"
    assert seen[0].headers["x-goog-api-key"] == "g"
    body = body_of(seen[0])
    assert body["generation_config"]["speech_config"] == [{"voice": "Charon"}]
    assert body["input"][0]["content"][0]["annotations"][0]["style"] == "chaleureux"
    assert result.duration_s == pytest.approx(1.0)
    assert (result.input_tokens, result.audio_tokens) == (30, 25)

    # raw PCM (audio/l16) is wrapped in a WAV header
    pcm = {
        "steps": [
            {"content": [{"type": "audio", "data": base64.b64encode(b"\x00\x00" * 48000).decode()}]}
        ]
    }
    tts2 = GeminiTTS("g", transport=transport(lambda r: httpx.Response(200, json=pcm), []))
    result2 = asyncio.run(limited(tts2).synthesize(TTSRequest("x")))
    assert result2.audio.startswith(b"RIFF") and result2.duration_s == pytest.approx(2.0)


def test_gemini_without_audio_is_an_error() -> None:
    tts = GeminiTTS("g", transport=transport(lambda r: httpx.Response(200, json={"steps": []}), []))
    with pytest.raises(ProviderRetriesExhaustedError):
        asyncio.run(limited(tts).synthesize(TTSRequest("x")))


def test_retries_on_429_then_success() -> None:
    calls = {"n": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        calls["n"] += 1
        if calls["n"] == 1:
            return httpx.Response(429, json={"error": "slow down"})
        return httpx.Response(200, json={"audioContent": B64_MP3})

    tts = GoogleTTS("k", transport=transport(handler, []))
    asyncio.run(limited(tts).synthesize(TTSRequest("x")))
    assert calls["n"] == 2


def test_client_error_is_not_retried() -> None:
    calls: list[httpx.Request] = []
    tts = InworldTTS("k", transport=transport(lambda r: httpx.Response(400, json={}), calls))
    with pytest.raises(ProviderHTTPError) as err:
        asyncio.run(limited(tts).synthesize(TTSRequest("x")))
    assert err.value.status == 400 and len(calls) == 1


def test_missing_keys_and_factory() -> None:
    for cls in (GoogleTTS, SpeechifyTTS, InworldTTS, GeminiTTS):
        with pytest.raises(ProviderConfigError):
            cls("")
    settings = Settings(_env_file=None, google_tts_api_key="k", speechify_api_key="s")
    assert isinstance(build_tts(settings, "google").inner, GoogleTTS)
    assert isinstance(build_tts(settings, "speechify").inner, SpeechifyTTS)
    assert isinstance(build_tts(settings).inner, FakeTTS)


def test_voice_lists() -> None:
    google = {
        "voices": [{"name": "fr-FR-Neural2-G", "ssmlGender": "MALE", "languageCodes": ["fr-FR"]}]
    }
    seen: list[httpx.Request] = []
    tts = GoogleTTS("k", transport=transport(lambda r: httpx.Response(200, json=google), seen))
    voices = asyncio.run(limited(tts).voices())
    assert voices[0].id == "fr-FR-Neural2-G" and voices[0].gender == "male"
    assert seen[0].url.params["languageCode"] == "fr-FR"

    inworld = {"voices": [{"voiceId": "Alain", "displayName": "Alain", "gender": "male"}]}
    seen = []
    tts2 = InworldTTS("k", transport=transport(lambda r: httpx.Response(200, json=inworld), seen))
    assert asyncio.run(limited(tts2).voices())[0].id == "Alain"
    assert seen[0].url.path == "/voices/v1/voices"
    assert seen[0].url.params["filter"] == 'lang_code = "fr"'


# --- registry --------------------------------------------------------------------------


def test_registry_file_is_complete() -> None:
    voices = load()
    providers = {v.provider for v in voices.values()}
    # SV1: pocket; SV2: mistral (Voxtral TTS)
    assert providers == {"gemini", "google", "speechify", "inworld", "pocket", "mistral"}
    # SV1b: Pocket has one voice (Estelle); SV2: Voxtral's French voices are all female
    for provider in providers - {"pocket", "mistral"}:
        timbres = {v.timbre for v in voices.values() if v.provider == provider}
        assert timbres == {"grave", "aigue"}, provider
    assert all(v.word_timings for v in voices.values() if v.provider in ("speechify", "inworld"))
    assert not any(v.word_timings for v in voices.values() if v.provider in ("gemini", "google"))


def test_registry_rejects_bad_entries() -> None:
    with pytest.raises(ValueError, match="unknown provider"):
        parse({"voix": {"x": {"fournisseur": "nope", "modele": "m", "voix": "v"}}})
    with pytest.raises(ValueError, match="no price"):
        parse({"voix": {"x": {"fournisseur": "google", "modele": "m", "voix": "v"}}})
    with pytest.raises(ValueError, match="tokens_par_seconde"):
        parse(
            {
                "voix": {
                    "x": {
                        "fournisseur": "gemini",
                        "modele": "m",
                        "voix": "v",
                        "sortie_par_million_tokens": 9,
                    }
                }
            }
        )


def test_costs() -> None:
    chars = VoiceSpec("c", "speechify", "simba-3.5", "romain-agent", per_million_chars=15.0)
    result = TTSResult(b"", "audio/mpeg", 4.0, [], billed_chars=100)
    assert cost(chars, "x" * 90, result) == pytest.approx(100 * 15 / 1e6)
    assert estimate(chars, "x" * 90) == pytest.approx(90 * 15 / 1e6)
    tokens = VoiceSpec(
        "g",
        "gemini",
        "gemini-3.8-flash-tts",
        "Charon",
        input_per_million_tokens=0.5,
        output_per_million_tokens=9.0,
        tokens_per_second=25,
    )
    # no counts in the answer: 60 s of audio = 1500 tokens, 40 characters = 10 tokens
    minute = TTSResult(b"", "audio/wav", 60.0, [])
    assert cost(tokens, "x" * 40, minute) == pytest.approx((10 * 0.5 + 1500 * 9) / 1e6)
    counted = TTSResult(b"", "audio/wav", 60.0, [], input_tokens=20, audio_tokens=1000)
    assert cost(tokens, "x" * 40, counted) == pytest.approx((20 * 0.5 + 1000 * 9) / 1e6)
    assert tokens.request("t").model == "gemini-3.8-flash-tts"
    google = VoiceSpec("w", "google", "wavenet", "fr-FR-Wavenet-G", per_million_chars=4)
    assert google.request("t").model is None


# --- samples command -------------------------------------------------------------------


def fake_run(
    out: Path, voices: list[VoiceSpec], budget: float = 2.0, **kw: Any
) -> samples.SampleRun:
    shared = limited(FakeTTS())
    return samples.SampleRun(
        out, voices, lambda p: shared, budget, simulated=True, log=lambda m: None, **kw
    )


VOICES = [
    VoiceSpec("a", "google", "wavenet", "fr-FR-Wavenet-G", per_million_chars=4, timbre="grave"),
    VoiceSpec("b", "speechify", "simba-3.5", "x", per_million_chars=15, word_timings=True),
]


def test_samples_codes_key_and_resume(tmp_path: Path) -> None:
    run = fake_run(tmp_path, VOICES)
    asyncio.run(run.phrases())
    listing = json.loads((tmp_path / "echantillons.json").read_text("utf-8"))["echantillons"]
    key = json.loads((tmp_path / "cle.json").read_text("utf-8"))
    assert len(listing) == 12 and key["simule"] is True
    codes = [s["code"] for s in listing]
    assert codes == sorted(codes) and len(set(codes)) == 12
    # the list names no voice; the key does
    assert all(set(s) == {"code", "fichier", "serie", "phrase", "texte"} for s in listing)
    assert {e["voix"] for e in key["echantillons"].values()} == {"a", "b"}
    for s in listing:
        assert (tmp_path / "audio" / s["fichier"]).is_file()
        assert s["fichier"].startswith(s["code"])
    calls = len(run.journal.records)
    # started again: nothing is generated twice
    again = fake_run(tmp_path, VOICES)
    asyncio.run(again.phrases())
    assert len(again.journal.records) == calls
    assert "| phrases | a | 6 | 0 |" in (tmp_path / "couts.md").read_text("utf-8")


def test_samples_budget_stops_cleanly(tmp_path: Path) -> None:
    run = fake_run(tmp_path, VOICES, budget=0.004)
    with pytest.raises(samples.BudgetReached):
        asyncio.run(run.phrases())
    run._save()
    assert run.journal.spent_usd <= 0.004
    assert 0 < len(run.key) < 12


def test_samples_budget_counts_this_run_only(tmp_path: Path) -> None:
    # S13e: a folder that already spent more than the cap: a new run still says its samples
    first = fake_run(tmp_path, VOICES[:1])
    asyncio.run(first.phrases())
    spent = first.journal.spent_usd
    again = fake_run(tmp_path, VOICES[1:], budget=spent * 0.9)
    assert again.journal.spent_usd > again.budget_usd and again.spent_now == 0
    with pytest.raises(samples.BudgetReached, match="ce lancement"):
        asyncio.run(again.phrases())
    again._save()
    assert 0 < again.spent_now <= again.budget_usd
    assert again.journal.spent_usd > spent


def test_samples_simulated_and_real_never_mix(tmp_path: Path) -> None:
    asyncio.run(fake_run(tmp_path, VOICES[:1]).phrases({"relance": "Bien vu !"}))
    with pytest.raises(ValueError, match="simulés"):
        samples.SampleRun(tmp_path, VOICES, lambda p: limited(FakeTTS()), 2.0, simulated=False)


class Failing:
    name = "failing"

    async def synthesize(self, request: TTSRequest) -> TTSResult:
        raise ProviderHTTPError(400, "voice not found")

    async def voices(self, language: str = "fr-FR") -> list:
        return []


def test_samples_failed_voice_is_skipped(tmp_path: Path) -> None:
    good = limited(FakeTTS())
    bad = limited(Failing())
    run = samples.SampleRun(
        tmp_path,
        VOICES,
        lambda p: bad if p == "google" else good,
        2.0,
        simulated=True,
        log=lambda m: None,
    )
    asyncio.run(run.phrases())
    assert set(run.failed) == {"a"}
    errors = [r for r in run.journal.records if r.outcome == "erreur"]
    assert len(errors) == 1  # the other phrases of a broken voice are not tried
    assert len(run.key) == 6
    run._save()
    assert "Voix en erreur" in (tmp_path / "couts.md").read_text("utf-8")


def test_lesson_joined_and_resumed(tmp_path: Path) -> None:
    phrases = samples.lesson_phrases("reservoir")
    assert len(phrases) > 10 and list(phrases)[0] == "reservoir-01"
    few = dict(list(phrases.items())[:3])
    run = fake_run(tmp_path, VOICES[:1])
    asyncio.run(run.lesson("reservoir", few))
    (entry,) = run.key.values()
    assert entry["serie"] == "lecon-reservoir"
    audio = (tmp_path / "audio" / entry["fichier"]).read_bytes()
    expected = sum(len(t.split()) * 0.3 for t in few.values()) + 2 * 0.4
    assert wav_duration(audio) == pytest.approx(expected, abs=0.01)
    words = json.loads((tmp_path / "mots" / f"{next(iter(run.key))}.json").read_text("utf-8"))
    assert words[-1]["fin"] == pytest.approx(expected, abs=0.01)
    again = fake_run(tmp_path, VOICES[:1])
    asyncio.run(again.lesson("reservoir", few))
    assert len(again.journal.records) == 3


def test_join_mp3_drops_inner_id3() -> None:
    joined = samples.join_audio([MP3, MP3], "mp3")
    assert mp3_duration(joined) == pytest.approx(2 * MP3_SECONDS)
    assert joined.count(b"ID3") == 0


def test_cli_simulated(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    code = cli_main(
        [
            "voix",
            "echantillons",
            "--simule",
            "--sortie",
            str(tmp_path),
            "--voix",
            "google-wavenet-g,inworld-alain",
        ]
    )
    assert code == 0
    assert len(TtsJsonlJournal.read(tmp_path / "journal.jsonl")) == 12
    code = cli_main(
        ["voix", "echantillons", "--simule", "--sortie", str(tmp_path), "--lecon", "reservoir"]
    )
    assert code == 2  # a lesson needs --voix
    assert cli_main(["voix", "echantillons", "--simule", "--voix", "nope"]) == 2
    assert "inconnues" in capsys.readouterr().out


# --- routes ----------------------------------------------------------------------------


def test_routes(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    asyncio.run(fake_run(tmp_path, VOICES[:1]).phrases({"relance": "Bien vu !"}))
    monkeypatch.setattr(voix_routes, "SIMULATED_DIR", tmp_path)
    client = TestClient(app)
    listing = client.get("/voix/echantillons?simule=1").json()["echantillons"]
    name = listing[0]["fichier"]
    audio = client.get(f"/voix/audio/{name}?simule=1")
    assert audio.status_code == 200 and audio.headers["content-type"] == "audio/wav"
    assert (
        client.get("/voix/cle?simule=1").json()["echantillons"][listing[0]["code"]]["voix"] == "a"
    )
    assert client.get("/voix/audio/..%2Fcle.json?simule=1").status_code == 404
    assert client.get("/voix/audio/zzzzzz.mp3?simule=1").status_code == 404
    monkeypatch.setattr(voix_routes, "SIMULATED_DIR", tmp_path / "vide")
    assert client.get("/voix/echantillons?simule=1").status_code == 404
