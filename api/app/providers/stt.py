"""Speech recognition (STT) interface, fake implementation and factory.

S12: `mistral` (Voxtral, app/providers/mistral_stt.py), the fallback of the microphone when the
browser has no speech recognition; `fake` in the tests.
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
    seconds: float = 0.0  # audio billed
    cost_usd: float = 0.0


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


def _mistral(settings: Settings) -> STTProvider:
    from app.providers.mistral_stt import MistralSTT

    return MistralSTT(settings.mistral_api_key, settings.mistral_base_url)


_FACTORIES: dict[str, Callable[[Settings], STTProvider]] = {
    "fake": lambda settings: FakeSTT(),
    "mistral": _mistral,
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
