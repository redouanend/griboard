"""Speech synthesis (TTS) interface with word timings, fake implementation and factory.

Real adapters (Gemini TTS and its fallback) arrive in S11.
"""

from collections.abc import Callable
from dataclasses import dataclass
from functools import lru_cache
from typing import Protocol

from app.config import Settings, get_settings
from app.providers.errors import UnknownProviderError
from app.providers.limits import CallLimiter


@dataclass(frozen=True)
class TTSRequest:
    text: str
    language: str = "fr"
    voice: str | None = None  # None: the adapter's default voice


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


class TTSProvider(Protocol):
    name: str

    async def synthesize(self, request: TTSRequest) -> TTSResult: ...


@dataclass
class FakeTTS:
    """Silent audio placeholder with regular word timings, no network."""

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
        return TTSResult(audio=b"", mime_type="audio/wav", duration_s=duration, words=words)


class LimitedTTS:
    """Wraps any TTSProvider with the call limits. Every TTS call goes through it."""

    def __init__(self, inner: TTSProvider, limiter: CallLimiter) -> None:
        self.inner = inner
        self.limiter = limiter
        self.name = inner.name

    async def synthesize(self, request: TTSRequest) -> TTSResult:
        return await self.limiter.call(lambda: self.inner.synthesize(request))


_FACTORIES: dict[str, Callable[[Settings], TTSProvider]] = {
    "fake": lambda settings: FakeTTS(),
}


def build_tts(settings: Settings) -> LimitedTTS:
    name = settings.tts_provider.strip().lower()
    factory = _FACTORIES.get(name)
    if factory is None:
        raise UnknownProviderError("tts", settings.tts_provider, list(_FACTORIES))
    return LimitedTTS(factory(settings), CallLimiter.from_settings("tts", settings))


@lru_cache
def _default_tts() -> LimitedTTS:
    return build_tts(get_settings())


def get_tts(settings: Settings | None = None) -> LimitedTTS:
    """The configured TTS. Without arguments, one shared instance per process."""
    return _default_tts() if settings is None else build_tts(settings)
