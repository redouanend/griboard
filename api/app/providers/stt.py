"""Speech recognition (STT) interface, fake implementation and factory.

Real adapters arrive with the voice features (S11 or later).
"""

from collections.abc import Callable
from dataclasses import dataclass
from functools import lru_cache
from typing import Protocol

from app.config import Settings, get_settings
from app.providers.errors import UnknownProviderError
from app.providers.limits import CallLimiter


@dataclass(frozen=True)
class STTRequest:
    audio: bytes
    mime_type: str = "audio/webm"
    language: str = "fr"


@dataclass(frozen=True)
class STTResult:
    text: str
    language: str


class STTProvider(Protocol):
    name: str

    async def transcribe(self, request: STTRequest) -> STTResult: ...


@dataclass
class FakeSTT:
    """Fixed transcript, no network."""

    text: str = "Transcription simulée."
    name: str = "fake"

    async def transcribe(self, request: STTRequest) -> STTResult:
        return STTResult(text=self.text, language=request.language)


class LimitedSTT:
    """Wraps any STTProvider with the call limits. Every STT call goes through it."""

    def __init__(self, inner: STTProvider, limiter: CallLimiter) -> None:
        self.inner = inner
        self.limiter = limiter
        self.name = inner.name

    async def transcribe(self, request: STTRequest) -> STTResult:
        return await self.limiter.call(lambda: self.inner.transcribe(request))


_FACTORIES: dict[str, Callable[[Settings], STTProvider]] = {
    "fake": lambda settings: FakeSTT(),
}


def build_stt(settings: Settings) -> LimitedSTT:
    name = settings.stt_provider.strip().lower()
    factory = _FACTORIES.get(name)
    if factory is None:
        raise UnknownProviderError("stt", settings.stt_provider, list(_FACTORIES))
    return LimitedSTT(factory(settings), CallLimiter.from_settings("stt", settings))


@lru_cache
def _default_stt() -> LimitedSTT:
    return build_stt(get_settings())


def get_stt(settings: Settings | None = None) -> LimitedSTT:
    """The configured STT. Without arguments, one shared instance per process."""
    return _default_stt() if settings is None else build_stt(settings)
