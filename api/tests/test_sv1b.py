"""SV1b: level of the Pocket voices, Estelle as the backup voice (all simulated, 0 $)."""

import asyncio
import math
import struct
from pathlib import Path

import pytest

from app.config import Settings
from app.providers import voices as voices_module
from app.providers.errors import (
    ProviderConfigError,
    ProviderError,
    ProviderHTTPError,
    ProviderTimeoutError,
)
from app.providers.limits import CallLimiter
from app.providers.pocket_tts import (
    DEFAULT_LEVEL_DB,
    PEAK_DB,
    PocketTTS,
    normalize_level,
    pcm16,
)
from app.providers.tts import FakeTTS, LimitedTTS, TTSRequest, build_tts, provider_available
from app.providers.voices import backup_voice, get_voices
from app.routes import generation
from app.voice.lesson import LessonVoice, MemoryTtsJournal, VoiceCache, fingerprint

VOICES = get_voices(Settings(_env_file=None))
ROMAIN, ESTELLE = VOICES["speechify-romain"], VOICES["pocket-estelle"]
TEXT = "On pose x égal à deux."


def rms_db(samples: list[float]) -> float:
    return 20 * math.log10(math.sqrt(sum(x * x for x in samples) / len(samples)))


def sine(amplitude: float, n: int = 2400) -> list[float]:
    return [amplitude * math.sin(2 * math.pi * 220 * i / 24000) for i in range(n)]


# --- 1. the cloned voice is gone -----------------------------------------------------------


def test_the_cloned_voice_is_removed() -> None:
    assert [n for n in VOICES if n.startswith("pocket-")] == ["pocket-estelle"]
    assert not any("cml" in v.voice.lower() or v.voice.startswith("hf://") for v in VOICES.values())


# --- 2. level ------------------------------------------------------------------------------


def test_a_weak_sound_is_raised_to_the_target_level() -> None:
    weak = sine(0.02)  # ≈ -37 dBFS
    out = normalize_level(weak, -20.0)
    assert rms_db(out) == pytest.approx(-20.0, abs=0.1)
    assert rms_db(out) > rms_db(weak) + 15


def test_pauses_do_not_change_the_level_of_the_speech() -> None:
    speech = sine(0.02)
    out = normalize_level([0.0] * 2400 + speech + [0.0] * 2400, -20.0)
    assert rms_db(out[2400:4800]) == pytest.approx(-20.0, abs=0.1)
    assert out[:2400] == [0.0] * 2400


def test_a_loud_sound_never_clips() -> None:
    ceiling = 10 ** (PEAK_DB / 20)
    for samples in (sine(0.9), [0.001] * 1000 + [0.05] * 10 + [1.0], [0.5, -2.0] * 100):
        out = normalize_level(samples, -3.0)
        assert max(abs(x) for x in out) <= ceiling + 1e-9
        ints = struct.unpack(f"<{len(out)}h", pcm16(out))
        assert max(abs(v) for v in ints) <= round(ceiling * 32767) + 1
    # a peaky sound is lowered as a whole (same shape), not flattened
    out = normalize_level([0.5, -2.0] * 100, -3.0)
    assert out[1] / out[0] == pytest.approx(-4.0)


def test_silence_stays_at_zero() -> None:
    assert normalize_level([0.0] * 500, -20.0) == [0.0] * 500
    assert normalize_level([], -20.0) == []
    assert pcm16(normalize_level([0.0] * 4, -20.0)) == b"\x00" * 8
    hiss = [0.0005, -0.0005] * 100  # under the gate: not made a shout
    assert normalize_level(hiss, -20.0) == hiss


def test_level_zero_or_more_leaves_the_sound_as_it_is() -> None:
    weak = sine(0.02)
    assert normalize_level(weak, 0.0) == weak


class LowModel:
    sample_rate = 24000

    def get_state_for_audio_prompt(self, voice: str) -> str:
        return voice

    def generate_audio(self, state: str, text: str) -> list[float]:
        return sine(0.02)


def wav_samples(wav: bytes) -> list[float]:
    data = wav[wav.index(b"data") + 8 :]
    return [v / 32767 for v in struct.unpack(f"<{len(data) // 2}h", data)]


def test_the_adapter_normalizes_before_the_wav_and_reads_the_setting() -> None:
    result = asyncio.run(
        PocketTTS("french", loader=lambda _: LowModel()).synthesize(TTSRequest("bonjour"))
    )
    assert rms_db(wav_samples(result.audio)) == pytest.approx(DEFAULT_LEVEL_DB, abs=0.1)
    assert result.raw_usage["niveau_db"] == DEFAULT_LEVEL_DB
    assert Settings(_env_file=None).pocket_tts_niveau_db == DEFAULT_LEVEL_DB
    tts = build_tts(Settings(_env_file=None, tts_provider="pocket", pocket_tts_niveau_db=-26))
    assert tts.inner.level_db == -26
    tts.inner.loader = lambda _: LowModel()
    quieter = asyncio.run(tts.synthesize(TTSRequest("bonjour")))
    assert rms_db(wav_samples(quieter.audio)) == pytest.approx(-26.0, abs=0.1)


# --- 3. backup voice -----------------------------------------------------------------------


def limited(inner) -> LimitedTTS:
    s = Settings(
        _env_file=None,
        provider_backoff_base_s=0.001,
        provider_backoff_max_s=0.001,
        provider_max_retries=1,
    )
    return LimitedTTS(inner, CallLimiter.from_settings("tts", s))


class Speechify(FakeTTS):
    """Stands for Speechify: fails with `error` when there is one."""

    provider = "speechify"

    def __init__(self, error: Exception | None = None) -> None:
        super().__init__()
        self.name = self.provider
        self.error = error
        self.calls: list[TTSRequest] = []

    async def synthesize(self, request: TTSRequest):
        self.calls.append(request)
        if self.error is not None:
            raise self.error
        return await super().synthesize(request)


class Pocket(Speechify):
    provider = "pocket"

    def __init__(self, error: Exception | None = None) -> None:
        super().__init__(error)
        self.warmed = 0

    async def warm(self) -> None:
        self.warmed += 1


def lesson(tmp_path: Path, main: Speechify, backup: Speechify | None) -> LessonVoice:
    v = LessonVoice(ROMAIN, limited(main), VoiceCache(tmp_path), MemoryTtsJournal(), "L1", "e7")
    if backup is not None:
        v.backup = (ESTELLE, limited(backup))
    return v


@pytest.mark.parametrize(
    "error",
    [ProviderHTTPError(503, "unavailable"), ProviderTimeoutError("tts: timeout after 60 s")],
)
async def test_a_failed_sentence_is_said_by_the_backup_voice(
    tmp_path: Path, error: Exception, caplog: pytest.LogCaptureFixture
) -> None:
    main, pocket = Speechify(error), Pocket()
    v = lesson(tmp_path, main, pocket)
    with caplog.at_level("WARNING"):
        said = await v.say(TEXT, "s1-0")
    assert said is not None and said.hash == fingerprint(ESTELLE, TEXT)
    assert len(main.calls) == 2  # the limiter's retry came first
    assert [r.voice for r in pocket.calls] == ["estelle"] and pocket.warmed == 1
    first, second = v.journal.records
    assert (first.voice, first.outcome) == ("speechify-romain", "erreur")
    assert (second.voice, second.provider, second.outcome) == ("pocket-estelle", "pocket", "ok")
    assert second.error.startswith("secours de speechify-romain") and second.cost_usd == 0
    assert second.lesson == "L1" and second.phrase == "s1-0"
    for line in [first.error, second.error, *(r.getMessage() for r in caplog.records)]:
        assert TEXT not in line and "x égal" not in line  # never the text
    assert any("secours de speechify-romain" in r.getMessage() for r in caplog.records)
    # the lesson voice is unchanged: the next sentence asks Speechify again
    assert v.spec == ROMAIN
    main.error = None
    after = await v.say("Ensuite, on calcule.", "s1-1")
    assert after is not None and after.hash == fingerprint(ROMAIN, "Ensuite, on calcule.")
    assert len(pocket.calls) == 1
    # the backup audio never sits under the lesson voice's fingerprint
    assert v.cache.get(fingerprint(ROMAIN, TEXT)) is None


async def test_the_backup_audio_is_cached_under_its_own_voice(tmp_path: Path) -> None:
    main, pocket = Speechify(ProviderHTTPError(500)), Pocket()
    v = lesson(tmp_path, main, pocket)
    first = await v.say(TEXT)
    again = await v.say(TEXT)
    assert first == again and len(pocket.calls) == 1


async def test_without_a_backup_voice_the_failure_is_what_it_was(tmp_path: Path) -> None:
    v = lesson(tmp_path, Speechify(ProviderHTTPError(503)), None)
    assert await v.say(TEXT) is None
    assert [(r.voice, r.outcome) for r in v.journal.records] == [("speechify-romain", "erreur")]
    assert "HTTP 503" in v.journal.records[0].error


async def test_a_backup_that_fails_too_leaves_the_beat_without_sound(tmp_path: Path) -> None:
    v = lesson(tmp_path, Speechify(ProviderHTTPError(503)), Pocket(ProviderError("pocket: boom")))
    assert await v.say(TEXT) is None
    assert [r.outcome for r in v.journal.records] == ["erreur", "erreur"]
    assert "secours" in v.journal.records[1].error and v.calls == 0


async def test_a_configuration_error_is_not_hidden_by_the_backup(tmp_path: Path) -> None:
    pocket = Pocket()
    v = lesson(tmp_path, Speechify(ProviderConfigError("SPEECHIFY_API_KEY manquante")), pocket)
    assert await v.say(TEXT) is None and pocket.calls == []


def settings(**kw) -> Settings:
    return Settings(_env_file=None, **kw)


def test_backup_setting_empty_unknown_or_pocket_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    assert settings().voix_secours == ""  # by default: no backup
    assert backup_voice(settings()) is None
    assert backup_voice(settings(voix_secours="inconnue")) is None
    # here Pocket TTS is not installed (no extra `voix-libres` in the CI): no backup, no error
    monkeypatch.setattr(voices_module, "provider_available", lambda name: name != "pocket")
    assert backup_voice(settings(voix_secours="pocket-estelle")) is None
    monkeypatch.setattr(voices_module, "provider_available", lambda name: True)
    assert backup_voice(settings(voix_secours=" pocket-estelle ")) == ESTELLE


def test_provider_available_looks_for_the_optional_package(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import importlib.util

    assert provider_available("speechify") and provider_available("fake")
    monkeypatch.setattr(importlib.util, "find_spec", lambda name: None)
    assert not provider_available("pocket")
    monkeypatch.setattr(importlib.util, "find_spec", lambda name: object())
    assert provider_available("Pocket")


def test_lesson_voice_wires_the_backup_only_when_pocket_can_run(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    conf = settings(voix_secours="pocket-estelle", voix_cache_dir=str(tmp_path))
    monkeypatch.setattr(voices_module, "provider_available", lambda name: name != "pocket")
    assert generation.lesson_voice(conf, None, "L1", "e7", True).backup is None
    monkeypatch.setattr(voices_module, "provider_available", lambda name: True)
    v = generation.lesson_voice(conf, None, "L1", "e7", True)
    spec, tts = v.backup
    assert spec == ESTELLE and isinstance(tts, LimitedTTS) and tts.name == "pocket"
    assert v.spec.name == conf.voix_lecon  # the default voice is unchanged
    empty = settings(voix_cache_dir=str(tmp_path))
    assert generation.lesson_voice(empty, None, "L1", "e7", True).backup is None
