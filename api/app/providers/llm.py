"""Text generation (LLM) interface, fake implementation and factory.

Adapters (anthropic_llm, gemini_llm, openrouter_llm, simulated) implement `LLMProvider`,
register in `_FACTORIES` and are only reached through `LimitedLLM` (the call limits).

Streaming: `stream()` yields text chunks, then exactly one final `LLMResponse` (whole text,
token counts, delays). `text_of()` keeps the text chunks only.

AG1 (tools): a request with `tools` may also yield `ToolCall` items (complete: the input JSON
assembled), in the order the model wrote them between its text chunks. Only the providers of
`TOOL_PROVIDERS` take tools; the others refuse the request (`ToolsUnsupportedError`).
"""

import time
from collections.abc import AsyncIterator, Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal, Protocol

from app.config import Settings, get_settings
from app.providers.errors import ProviderConfigError, UnknownProviderError
from app.providers.limits import CallLimiter, RateWindow
from app.providers.registry import ModelSpec, Usage

VIDEO_PROVIDERS = ("gemini", "simule", "fake", "scripted")  # S10: providers that take a VideoPart
IMAGE_TYPES = ("image/jpeg", "image/png", "image/webp", "image/gif")
TOOL_PROVIDERS = ("anthropic", "simule", "fake", "scripted")  # AG1: providers that take tools


class ToolsUnsupportedError(ProviderConfigError):
    """AG1: tools asked of a provider that has none here (Gemini, OpenRouter)."""


@dataclass(frozen=True)
class ToolSpec:
    """AG1: a tool the model may call: its name, what it does, the JSON schema of its input."""

    name: str
    description: str
    input_schema: dict


@dataclass(frozen=True)
class ToolCall:
    """AG1: a tool called by the model, its input whole (`args`: the JSON object it wrote)."""

    id: str
    name: str
    args: dict


@dataclass(frozen=True)
class ImagePart:
    """S09: an image sent with a message (raw bytes; adapters encode them)."""

    media_type: str
    data: bytes = field(repr=False)

    def __post_init__(self) -> None:
        if self.media_type not in IMAGE_TYPES:
            raise ValueError(f"image type must be one of {IMAGE_TYPES}")


def image_tokens(width: int, height: int) -> int:
    """Anthropic visual tokens of an image (doc « Vision », read on 02/12/2026)."""
    return -(-width // 28) * -(-height // 28)


@dataclass(frozen=True)
class VideoPart:
    """S10: a public video given by its link (YouTube), read by the provider itself (Gemini:
    `fileData.fileUri` + `videoMetadata`). Nothing is downloaded here."""

    url: str
    start_s: int = 0
    end_s: int | None = None  # None: to the end
    fps: float = 0.0  # frames per second read (0: the provider's default, 1)
    # S10b: a file sent through the provider's file API (its `uri`): its media type
    mime_type: str = ""
    clip: bool = True  # S10b: false for an audio file: no offsets nor frame rate sent


@dataclass(frozen=True)
class UploadedFile:
    """S10b: a video or audio file stored by the provider (Gemini Files API) for one reading."""

    name: str  # "files/abc123": to ask its state and delete it
    uri: str  # given to the model in a VideoPart
    mime_type: str
    state: str = "PROCESSING"  # PROCESSING, ACTIVE or FAILED


@dataclass(frozen=True)
class LLMMessage:
    role: Literal["user", "assistant"]
    content: str
    # S09: images of a user message, sent before its text (the doc's advice)
    images: tuple[ImagePart, ...] = ()
    videos: tuple[VideoPart, ...] = ()  # S10: Gemini only
    # AG1: the message as content blocks (Anthropic's shape: `text`, `tool_use`, `tool_result`),
    # sent instead of `content` when given (a turn of an agent with its tools and results)
    blocks: tuple[dict, ...] = ()


@dataclass(frozen=True)
class LLMRequest:
    messages: list[LLMMessage]
    system: str = ""
    model: str | None = None  # the provider's exact id; None: the adapter's default
    max_tokens: int = 1024
    effort: str = ""  # Anthropic output_config.effort
    thinking: str = ""  # Gemini thinkingLevel
    # S13r: no thinking at all (Anthropic `thinking: disabled`, accepted by Haiku 5.5 at effort
    # high or below): the first words come at once (the start of a lesson, an intervention)
    no_thinking: bool = False
    temperature: float | None = None
    json: bool = False  # a JSON text answer is expected
    cache_system: bool = True  # the system prompt is a fixed prefix: cache it
    providers: tuple[str, ...] = ()  # OpenRouter: allowed upstream providers
    schema: dict | None = None  # forced format (S08k): JSON schema of the answer
    prefill: bool = True  # S08m: false: the model refuses a last assistant message
    # S11d: lines sent after the common system prompt (the tone of the tutor), with their own
    # cache point: the common part stays the same bytes for every tutor
    system_extra: str = ""
    media_resolution: str = ""  # S10: Gemini generationConfig.mediaResolution (video frames)
    tools: tuple[ToolSpec, ...] = ()  # AG1: the tools the model may call (TOOL_PROVIDERS only)

    @property
    def full_system(self) -> str:
        """The system prompt as one text (providers without separate system blocks)."""
        if not self.system_extra:
            return self.system
        return self.system.rstrip("\n") + "\n\n" + self.system_extra


@dataclass(frozen=True)
class LLMResponse:
    text: str
    model: str
    usage: Usage = field(default_factory=Usage)
    ttft_s: float = 0.0  # delay before the first text chunk (streaming) or the answer
    total_s: float = 0.0
    stop_reason: str = ""
    tool_calls: tuple[ToolCall, ...] = ()  # AG1: the tools called, in order

    @property
    def input_tokens(self) -> int:
        return self.usage.prompt_tokens

    @property
    def output_tokens(self) -> int:
        return self.usage.output_tokens


StreamItem = str | ToolCall | LLMResponse


def request_for(
    spec: ModelSpec, system: str, messages: list[LLMMessage], *, json: bool = True
) -> LLMRequest:
    """The request for a registered model, with its settings."""
    return LLMRequest(
        messages=messages,
        system=system,
        model=spec.id,
        max_tokens=spec.max_tokens,
        effort=spec.effort,
        thinking=spec.thinking,
        temperature=spec.temperature,
        json=json,
        providers=spec.providers,
        prefill=spec.prefill,
    )


async def text_of(stream: AsyncIterator[StreamItem]) -> AsyncIterator[str]:
    async for item in stream:
        if isinstance(item, str):
            yield item


class LLMProvider(Protocol):
    name: str

    async def complete(self, request: LLMRequest) -> LLMResponse: ...

    def stream(self, request: LLMRequest) -> AsyncIterator[StreamItem]: ...


def rough_tokens(text: str) -> int:
    return max(1, round(len(text) / 3.2))


@dataclass
class FakeLLM:
    """Fixed answers, no network."""

    reply: str = "Réponse simulée."
    name: str = "fake"
    chunks: list[str] = field(default_factory=lambda: ["Réponse ", "simulée."])

    def _usage(self, request: LLMRequest, text: str) -> Usage:
        words_in = sum(len(m.content.split()) + 100 * len(m.images) for m in request.messages)
        return Usage(input_tokens=words_in, output_tokens=len(text.split()))

    async def complete(self, request: LLMRequest) -> LLMResponse:
        return LLMResponse(self.reply, "fake", self._usage(request, self.reply))

    async def stream(self, request: LLMRequest) -> AsyncIterator[StreamItem]:
        start = time.monotonic()
        for chunk in self.chunks:
            yield chunk
        text = "".join(self.chunks)
        elapsed = time.monotonic() - start
        yield LLMResponse(text, "fake", self._usage(request, text), 0.0, elapsed, "end_turn")


def _measure(item: object) -> tuple[int, int] | None:
    if isinstance(item, LLMResponse):
        u = item.usage
        return u.input_tokens + u.cache_write_tokens, u.output_tokens
    return None


class LimitedLLM:
    """Wraps any LLMProvider with the call limits. Every LLM call goes through it."""

    def __init__(self, inner: LLMProvider, limiter: CallLimiter) -> None:
        self.inner = inner
        self.limiter = limiter
        self.name = inner.name

    async def complete(self, request: LLMRequest) -> LLMResponse:
        if self.name not in VIDEO_PROVIDERS and any(m.videos for m in request.messages):
            raise ProviderConfigError(f"{self.name} cannot read a video (S10: Gemini only)")
        self._tools(request)
        return await self.limiter.call(lambda: self.inner.complete(request), _measure)

    def stream(self, request: LLMRequest) -> AsyncIterator[StreamItem]:
        self._tools(request)
        return self.limiter.stream(lambda: self.inner.stream(request), _measure)

    @property
    def supports_tools(self) -> bool:
        """AG1: the provider takes `LLMRequest.tools`."""
        return self.name in TOOL_PROVIDERS

    def _tools(self, request: LLMRequest) -> None:
        if (request.tools or any(m.blocks for m in request.messages)) and not self.supports_tools:
            raise ToolsUnsupportedError(f"{self.name}: outils non pris en charge (AG1)")

    # --- S10b: the provider's file API (a video or audio file), under the same limits ---------

    def _files(self, what: str):
        method = getattr(self.inner, what, None)
        if method is None:
            raise ProviderConfigError(f"{self.name} has no file API (S10b: Gemini only)")
        return method

    async def upload_file(self, path: Path, mime_type: str, display_name: str) -> UploadedFile:
        upload = self._files("upload_file")
        return await self.limiter.call(lambda: upload(path, mime_type, display_name))

    async def file_state(self, name: str) -> UploadedFile:
        state = self._files("file_state")
        return await self.limiter.call(lambda: state(name))

    async def delete_file(self, name: str) -> None:
        delete = self._files("delete_file")
        await self.limiter.call(lambda: delete(name))


def _anthropic(settings: Settings) -> LLMProvider:
    from app.providers.anthropic_llm import AnthropicLLM

    return AnthropicLLM(settings.anthropic_api_key)


def _gemini(settings: Settings) -> LLMProvider:
    from app.providers.gemini_llm import GeminiLLM

    return GeminiLLM(settings.gemini_api_key, settings.gemini_base_url)


def _openrouter(settings: Settings) -> LLMProvider:
    from app.providers.openrouter_llm import OpenRouterLLM

    return OpenRouterLLM(settings.openrouter_api_key, settings.openrouter_base_url)


def _simulated(settings: Settings) -> LLMProvider:
    from app.providers.simulated import SimulatedLLM

    # F1: realistic latencies for the e2e and the bench (none by default)
    return SimulatedLLM(ttft_s=settings.simule_ttft_s, tokens_per_s=settings.simule_tokens_s)


_FACTORIES: dict[str, Callable[[Settings], LLMProvider]] = {
    "fake": lambda settings: FakeLLM(),
    "simule": _simulated,
    "anthropic": _anthropic,
    "gemini": _gemini,
    "openrouter": _openrouter,
}


def rate_window(provider: str, settings: Settings) -> RateWindow:
    if provider == "anthropic":
        return RateWindow(
            settings.anthropic_rpm,
            settings.anthropic_itpm,
            settings.anthropic_otpm,
            settings.anthropic_share,
        )
    if provider == "gemini":
        return RateWindow(settings.gemini_rpm)
    if provider == "openrouter":
        return RateWindow(settings.openrouter_rpm)
    return RateWindow()


def build_llm(settings: Settings, provider: str | None = None) -> LimitedLLM:
    name = (provider or settings.llm_provider).strip().lower()
    factory = _FACTORIES.get(name)
    if factory is None:
        raise UnknownProviderError("llm", provider or settings.llm_provider, list(_FACTORIES))
    limiter = CallLimiter.from_settings(f"llm:{name}", settings, rate_window(name, settings))
    return LimitedLLM(factory(settings), limiter)


_SHARED: dict[str, LimitedLLM] = {}


def get_llm(settings: Settings | None = None, provider: str | None = None) -> LimitedLLM:
    """The LLM of `provider` (default: LLM_PROVIDER). Without settings, one shared instance
    per provider and process (so the concurrency cap and the rate window are global)."""
    if settings is not None:
        return build_llm(settings, provider)
    settings = get_settings()
    key = (provider or settings.llm_provider).strip().lower()
    if key not in _SHARED:
        _SHARED[key] = build_llm(settings, key)
    return _SHARED[key]
