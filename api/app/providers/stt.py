"""Speech recognition (STT) interface, fake implementation and factory.

S12: `mistral` (Voxtral, app/providers/mistral_stt.py), the fallback of the microphone when the
browser has no speech recognition; `fake` in the tests. STT1: `soniox` and `mistral-flux`
(Voxtral Realtime), recognition in a stream (app/providers/stt_flux.py): the browser opens the
stream itself with a temporary token (`ticket()`), the bench streams recordings (`run()`).
"""

from collections.abc import Callable
from dataclasses import dataclass
from functools import lru_cache
from typing import TYPE_CHECKING, Any, Protocol

from app.config import Settings, get_settings
from app.providers.errors import UnknownProviderError
from app.providers.limits import CallLimiter

if TYPE_CHECKING:
    from app.providers.stt_flux import FluxRun, StreamTicket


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

    @property
    def streams(self) -> bool:
        """STT1: a provider in a stream (the browser opens it with `ticket()`)."""
        return hasattr(self.inner, "ticket")

    @property
    def price_per_min(self) -> float:
        return float(getattr(self.inner, "price_per_min", 0.0))

    async def ticket(self) -> "StreamTicket":
        """STT1: a temporary token for the browser (never the key)."""
        inner: Any = self.inner
        return await self.limiter.call(lambda: inner.ticket())

    async def run(self, pcm: bytes, pace: float = 1.0) -> "FluxRun":
        """STT1: one utterance (PCM 16 kHz mono) streamed at the speed of speech (bench)."""
        inner: Any = self.inner
        return await self.limiter.call(lambda: inner.run(pcm, pace))


def _mistral(settings: Settings) -> STTProvider:
    from app.providers.mistral_stt import MistralSTT

    return MistralSTT(settings.mistral_api_key, settings.mistral_base_url)


def _soniox(settings: Settings) -> STTProvider:
    from app.providers.stt_flux import SonioxSTT

    return SonioxSTT(
        settings.soniox_api_key,
        base_url=settings.soniox_base_url,
        ws_url=settings.soniox_ws_url,
        model=settings.soniox_model,
        end_ms=settings.stt_flux_fin_ms,
    )


def _mistral_flux(settings: Settings) -> STTProvider:
    from app.providers.stt_flux import MistralFluxSTT

    return MistralFluxSTT(
        settings.mistral_api_key,
        base_url=settings.mistral_base_url,
        model=settings.mistral_flux_model,
        end_ms=settings.stt_flux_fin_ms,
        delay_ms=settings.stt_flux_delai_ms,
    )


_FACTORIES: dict[str, Callable[[Settings], STTProvider]] = {
    "fake": lambda settings: FakeSTT(),
    "mistral": _mistral,
    "soniox": _soniox,  # STT1
    "mistral-flux": _mistral_flux,  # STT1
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
