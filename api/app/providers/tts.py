"""Speech synthesis (TTS) interface with word timings, fake implementation and factory.

Real adapters (S11), one module each: `gemini_tts` (Gemini 3.8 Flash / Flash-Lite TTS),
`google_tts` (Google Cloud Text-to-Speech, WaveNet and Neural2), `speechify_tts` (Simba)
and `inworld_tts` (TTS-2); SV1: `pocket_tts` (Kyutai Pocket TTS, open source, on our CPU,
optional dependency `voix-libres`). The voice registry (`config/voix.toml`, `voices.py`) names the
provider, model, voice and price of each voice; every call goes through `LimitedTTS`.
"""

import asyncio
import importlib.util
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Protocol

from app.config import Settings, get_settings
from app.providers.audio import silent_wav
from app.providers.errors import UnknownProviderError
from app.providers.limits import CallLimiter


@dataclass(frozen=True)
class TTSRequest:
    text: str
    language: str = "fr-FR"
    voice: str | None = None  # None: the adapter's default voice
    model: str | None = None  # None: the adapter's default model
    style: str = ""  # delivery instruction, for the providers that take one (Gemini)
    pitch: str = ""  # S12b: SSML pitch (« +30% »), for the providers that take it (Speechify)
    rate: str = ""  # S13u: SSML speaking rate (« +15% »), Speechify only


@dataclass(frozen=True)
class WordTiming:
    word: str
    start_s: float
    end_s: float


@dataclass(frozen=True)
class TTSResult:
    audio: bytes
    mime_type: str
    duration_s: float
    words: list[WordTiming]
    # what the provider says it billed (0: unknown, the cost is computed from the text)
    billed_chars: int = 0
    input_tokens: int = 0
    audio_tokens: int = 0
    model: str = ""
    raw_usage: dict = field(default_factory=dict)


@dataclass(frozen=True)
class VoiceInfo:
    """One voice offered by a provider (`cli voix lister`)."""

    id: str
    name: str = ""
    gender: str = ""
    language: str = ""
    detail: str = ""


class TTSProvider(Protocol):
    name: str

    async def synthesize(self, request: TTSRequest) -> TTSResult: ...

    async def voices(self, language: str = "fr-FR") -> list[VoiceInfo]: ...


@dataclass
class FakeTTS:
    """Silent audio with regular word timings, no network (tests, `--simule`)."""

    seconds_per_word: float = 0.3
    name: str = "fake"

    async def synthesize(self, request: TTSRequest) -> TTSResult:
        words = [
            WordTiming(
                word=w, start_s=i * self.seconds_per_word, end_s=(i + 1) * self.seconds_per_word
            )
            for i, w in enumerate(request.text.split())
        ]
        duration = words[-1].end_s if words else 0.0
        return TTSResult(
            audio=silent_wav(duration),
            mime_type="audio/wav",
            duration_s=duration,
            words=words,
            billed_chars=len(request.text),
            model=request.model or "fake",
        )

    async def voices(self, language: str = "fr-FR") -> list[VoiceInfo]:
        return [VoiceInfo("fake-grave", "Grave", "male", language)]


WAKE_EVERY_S = 20.0  # F1: a connection kept alive is reused for about this long
WAKE_TIMEOUT_S = 3.0


class LimitedTTS:
    """Wraps any TTSProvider with the call limits. Every TTS call goes through it."""

    def __init__(self, inner: TTSProvider, limiter: CallLimiter) -> None:
        self.inner = inner
        self.limiter = limiter
        self.name = inner.name
        self._woken = -WAKE_EVERY_S  # F1: last wake (monotonic s)

    async def synthesize(self, request: TTSRequest) -> TTSResult:
        return await self.limiter.call(lambda: self.inner.synthesize(request))

    async def voices(self, language: str = "fr-FR") -> list[VoiceInfo]:
        return await self.limiter.call(lambda: self.inner.voices(language))

    async def warm(self) -> None:
        """SV1: load a local model before the first call (no-op for the remote providers).
        Not a provider call (nothing leaves the machine), so not under the call limits: the
        first load may download the weights, longer than the call timeout."""
        warm = getattr(self.inner, "warm", None)
        if warm is not None:
            await warm()

    async def wake(self) -> bool:
        """F1: before a decision, the provider's connection opened (TLS, keep-alive) so that the
        first sentence of the answer does not pay for it: a bare HEAD on its base URL, without
        any key nor any synthesis (nothing billed). At most once every WAKE_EVERY_S; never
        raises. True when a request went out."""
        client = getattr(self.inner, "client", None)
        base = getattr(self.inner, "base_url", None)
        now = time.monotonic()
        if client is None or not isinstance(base, str) or now - self._woken < WAKE_EVERY_S:
            return False
        self._woken = now
        try:
            await asyncio.wait_for(client.head(base), WAKE_TIMEOUT_S)
        except Exception:  # noqa: BLE001 - a wake that fails changes nothing
            return True
        return True


def _gemini(settings: Settings) -> TTSProvider:
    from app.providers.gemini_tts import GeminiTTS

    return GeminiTTS(settings.gemini_api_key, settings.gemini_base_url)


def _google(settings: Settings) -> TTSProvider:
    from app.providers.google_tts import GoogleTTS

    return GoogleTTS(settings.google_tts_api_key, settings.google_tts_base_url)


def _speechify(settings: Settings) -> TTSProvider:
    from app.providers.speechify_tts import SpeechifyTTS

    return SpeechifyTTS(settings.speechify_api_key, settings.speechify_base_url)


def _pocket(settings: Settings) -> TTSProvider:
    from app.providers.pocket_tts import PocketTTS

    return PocketTTS(settings.pocket_tts_langue, level_db=settings.pocket_tts_niveau_db)


def _inworld(settings: Settings) -> TTSProvider:
    from app.providers.inworld_tts import InworldTTS

    return InworldTTS(settings.inworld_api_key, settings.inworld_base_url)


_FACTORIES: dict[str, Callable[[Settings], TTSProvider]] = {
    "fake": lambda settings: FakeTTS(),
    "gemini": _gemini,
    "google": _google,
    "speechify": _speechify,
    "inworld": _inworld,
    "pocket": _pocket,
}
PROVIDERS = tuple(_FACTORIES)


# SV1b: providers computed on this machine that need an optional package to run
_LOCAL_PACKAGES = {"pocket": "pocket_tts"}


def provider_available(name: str) -> bool:
    """False for a local provider whose optional package is not installed (Pocket TTS without
    `uv sync --extra voix-libres`); nothing is imported, nothing is loaded."""
    package = _LOCAL_PACKAGES.get(name.strip().lower())
    if package is None:
        return True
    try:
        return importlib.util.find_spec(package) is not None
    except (ImportError, ValueError):
        return False


def build_tts(settings: Settings, provider: str | None = None) -> LimitedTTS:
    name = (provider or settings.tts_provider).strip().lower()
    factory = _FACTORIES.get(name)
    if factory is None:
        raise UnknownProviderError("tts", provider or settings.tts_provider, list(_FACTORIES))
    return LimitedTTS(factory(settings), CallLimiter.from_settings("tts", settings))


_SHARED: dict[str, LimitedTTS] = {}


def get_tts(settings: Settings | None = None, provider: str | None = None) -> LimitedTTS:
    """The TTS of `provider` (default: TTS_PROVIDER). Without settings, one shared instance
    per provider and process (so the concurrency cap is global)."""
    if settings is not None:
        return build_tts(settings, provider)
    settings = get_settings()
    key = (provider or settings.tts_provider).strip().lower()
    if key not in _SHARED:
        _SHARED[key] = build_tts(settings, key)
    return _SHARED[key]
