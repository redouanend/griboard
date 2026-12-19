"""Speech synthesis (TTS) interface with word timings, fake implementation and factory.

Real adapters (S11), one module each: `gemini_tts` (Gemini 3.8 Flash / Flash-Lite TTS),
`google_tts` (Google Cloud Text-to-Speech, WaveNet and Neural2), `speechify_tts` (Simba)
and `inworld_tts` (TTS-2; SV2: TTS-1.5 Max and Mini); SV2: `mistral_tts` (Voxtral TTS); SV1:
`pocket_tts` (Kyutai Pocket TTS, open source, on our CPU, optional dependency `voix-libres`).
The voice registry (`config/voix.toml`, `voices.py`) names the provider, model, voice and
price of each voice; every call goes through `LimitedTTS`.
"""

import asyncio
import importlib.util
import logging
import time
from collections.abc import AsyncIterator, Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Protocol

from app.config import Settings, get_settings
from app.providers.audio import silent_wav, wav_from_pcm
from app.providers.errors import ProviderCreditError, UnknownProviderError
from app.providers.limits import CallLimiter

log = logging.getLogger("griboard.tts")

# R21: a provider out of credit is not called again for this long (each sentence of a lesson
# used to try, and fail, one after the other); then one call tries again
CREDIT_PAUSE_S = 600.0
_CREDIT_OUT: dict[str, float] = {}  # provider -> time.monotonic() until which it is not called
_CREDIT_AT: dict[str, datetime] = {}  # provider -> when it last refused for credit (UTC)


def credit_exhausted(provider: str, now: float | None = None) -> bool:
    """R21: True while `provider` is known to have no credit left (no call is made)."""
    until = _CREDIT_OUT.get(provider.strip().lower())
    return until is not None and (time.monotonic() if now is None else now) < until


def mark_credit_out(provider: str, err: Exception, pause_s: float = CREDIT_PAUSE_S) -> None:
    """R21: the provider said its credit is gone: one alert line (not one per sentence), and
    no call to it for `pause_s` seconds."""
    key = provider.strip().lower()
    first = not credit_exhausted(key)
    _CREDIT_OUT[key] = time.monotonic() + pause_s
    _CREDIT_AT[key] = datetime.now(UTC)
    if first:
        log.error(
            "ALERTE crédit épuisé chez %s : voix coupée %d min (phrases sans voix, ou voix de "
            "secours) : %s",
            key,
            round(pause_s / 60),
            str(err)[:200],
        )


def credit_alerts(now: float | None = None) -> list[dict[str, str]]:
    """R22 (`/admin` tile): the providers out of credit while their pause runs, with the time
    of the refusal (UTC, ISO); empty when all is well. Per process, like the pause."""
    return [
        {"fournisseur": key, "refus": _CREDIT_AT[key].isoformat()}
        for key in sorted(_CREDIT_OUT)
        if key in _CREDIT_AT and credit_exhausted(key, now)
    ]


def reset_credit(provider: str | None = None) -> None:
    """Forget the providers out of credit (tests; a credit topped up, the server restarted)."""
    if provider is None:
        _CREDIT_OUT.clear()
        _CREDIT_AT.clear()
    else:
        _CREDIT_OUT.pop(provider.strip().lower(), None)
        _CREDIT_AT.pop(provider.strip().lower(), None)


@dataclass(frozen=True)
class TTSRequest:
    text: str
    language: str = "fr-FR"
    voice: str | None = None  # None: the adapter's default voice
    model: str | None = None  # None: the adapter's default model
    style: str = ""  # delivery instruction, for the providers that take one (Gemini)
    pitch: str = ""  # S12b: SSML pitch (« +30% »), for the providers that take it (Speechify)
    rate: str = ""  # S13u: SSML speaking rate (« +15% »), Speechify only
    # SV4: an emotion for this sentence only, in the provider's words (`voices.emotion_style`):
    # added to `style` by Gemini, put in brackets before the text by Inworld TTS-2, ignored by
    # the other providers and models
    emotion: str = ""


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
class TTSChunk:
    """SV5: one piece of a streamed synthesis. The pieces carry raw PCM (16 bits, little-endian,
    mono, at `rate`) as it arrives; the last one carries only `result`: the whole sentence (a
    WAV of every piece) with what the provider counted (tokens, characters)."""

    pcm: bytes = b""
    rate: int = 24_000
    result: TTSResult | None = None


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
    delay_s: float = 0.0  # MOB2: a synthesis that takes this long (measures, never in tests)

    async def synthesize(self, request: TTSRequest) -> TTSResult:
        if self.delay_s:
            await asyncio.sleep(self.delay_s)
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

    async def stream(self, request: TTSRequest) -> AsyncIterator[TTSChunk]:
        """SV5: the same silent sentence in three pieces, then the whole (no network)."""
        whole = await self.synthesize(request)
        pcm = whole.audio[44:]
        third = max(2, len(pcm) // 3 // 2 * 2)
        for start in range(0, len(pcm), third):
            yield TTSChunk(pcm[start : start + third], rate=8000)  # silent_wav's rate
        yield TTSChunk(result=whole)


def streamed_result(pieces: list[bytes], rate: int = 24_000, **counted: object) -> TTSResult:
    """SV5: the whole sentence of a stream (a WAV around every PCM piece, words estimated)."""
    pcm = b"".join(pieces)
    pcm = pcm[: len(pcm) // 2 * 2]
    return TTSResult(
        audio=wav_from_pcm(pcm, rate),
        mime_type="audio/wav",
        duration_s=len(pcm) / 2 / rate,
        words=[],
        **counted,  # type: ignore[arg-type]
    )


def can_stream(provider: object) -> bool:
    """SV5: the adapter sends the sound as it comes (`stream`)."""
    return callable(getattr(provider, "stream", None))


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
        # R21: out of credit: no call (and no new attempt) until the pause is over
        if credit_exhausted(self.name):
            raise ProviderCreditError(
                402, f"{self.name}: crédit épuisé (pas d'appel)", skipped=True
            )
        try:
            return await self.limiter.call(lambda: self.inner.synthesize(request))
        except ProviderCreditError as err:
            mark_credit_out(self.name, err)
            raise

    async def voices(self, language: str = "fr-FR") -> list[VoiceInfo]:
        return await self.limiter.call(lambda: self.inner.voices(language))

    @property
    def streams(self) -> bool:
        """SV5: the provider can send the sound in pieces (Gemini, Inworld, Speechify)."""
        return can_stream(self.inner)

    async def stream(self, request: TTSRequest) -> AsyncIterator[TTSChunk]:
        """SV5: the synthesis in pieces, under the same limits as `synthesize` (one slot for the
        whole stream, first-piece timeout, retries on 429/5xx before the first piece only). A
        provider that cannot stream gives its whole answer as one piece."""
        if credit_exhausted(self.name):
            raise ProviderCreditError(
                402, f"{self.name}: crédit épuisé (pas d'appel)", skipped=True
            )
        try:
            if not self.streams:
                result = await self.limiter.call(lambda: self.inner.synthesize(request))
                yield TTSChunk(result=result)
                return
            inner = self.inner
            async for chunk in self.limiter.stream(lambda: inner.stream(request)):  # type: ignore[attr-defined]
                yield chunk
        except ProviderCreditError as err:
            mark_credit_out(self.name, err)
            raise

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


def _mistral(settings: Settings) -> TTSProvider:
    from app.providers.mistral_tts import MistralTTS

    return MistralTTS(settings.mistral_api_key, settings.mistral_base_url)


def _pocket(settings: Settings) -> TTSProvider:
    from app.providers.pocket_tts import PocketTTS

    return PocketTTS(settings.pocket_tts_langue, level_db=settings.pocket_tts_niveau_db)


def _inworld(settings: Settings) -> TTSProvider:
    from app.providers.inworld_tts import InworldTTS

    return InworldTTS(settings.inworld_api_key, settings.inworld_base_url)


_FACTORIES: dict[str, Callable[[Settings], TTSProvider]] = {
    "fake": lambda settings: FakeTTS(delay_s=settings.simule_tts_s),
    "gemini": _gemini,
    "google": _google,
    "speechify": _speechify,
    "inworld": _inworld,
    "mistral": _mistral,  # SV2: Voxtral TTS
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
