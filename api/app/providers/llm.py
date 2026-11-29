"""Text generation (LLM) interface, fake implementation and factory.

Real adapters (Anthropic, OpenRouter) arrive in S08: they implement
`LLMProvider`, register in `_FACTORIES` and are never called directly.
"""

from collections.abc import AsyncIterator, Callable
from dataclasses import dataclass, field
from functools import lru_cache
from typing import Literal, Protocol

from app.config import Settings, get_settings
from app.providers.errors import UnknownProviderError
from app.providers.limits import CallLimiter


@dataclass(frozen=True)
class LLMMessage:
    role: Literal["user", "assistant"]
    content: str


@dataclass(frozen=True)
class LLMRequest:
    messages: list[LLMMessage]
    system: str = ""
    model: str | None = None  # None: the adapter's default model
    max_tokens: int = 1024


@dataclass(frozen=True)
class LLMResponse:
    text: str
    model: str
    input_tokens: int = 0
    output_tokens: int = 0


class LLMProvider(Protocol):
    name: str

    async def complete(self, request: LLMRequest) -> LLMResponse: ...

    def stream(self, request: LLMRequest) -> AsyncIterator[str]: ...


@dataclass
class FakeLLM:
    """Fixed answers, no network."""

    reply: str = "Réponse simulée."
    name: str = "fake"
    chunks: list[str] = field(default_factory=lambda: ["Réponse ", "simulée."])

    async def complete(self, request: LLMRequest) -> LLMResponse:
        words_in = sum(len(m.content.split()) for m in request.messages)
        return LLMResponse(
            text=self.reply,
            model="fake",
            input_tokens=words_in,
            output_tokens=len(self.reply.split()),
        )

    async def stream(self, request: LLMRequest) -> AsyncIterator[str]:
        for chunk in self.chunks:
            yield chunk


class LimitedLLM:
    """Wraps any LLMProvider with the call limits. Every LLM call goes through it."""

    def __init__(self, inner: LLMProvider, limiter: CallLimiter) -> None:
        self.inner = inner
        self.limiter = limiter
        self.name = inner.name

    async def complete(self, request: LLMRequest) -> LLMResponse:
        return await self.limiter.call(lambda: self.inner.complete(request))

    def stream(self, request: LLMRequest) -> AsyncIterator[str]:
        return self.limiter.stream(lambda: self.inner.stream(request))


_FACTORIES: dict[str, Callable[[Settings], LLMProvider]] = {
    "fake": lambda settings: FakeLLM(),
}


def build_llm(settings: Settings) -> LimitedLLM:
    name = settings.llm_provider.strip().lower()
    factory = _FACTORIES.get(name)
    if factory is None:
        raise UnknownProviderError("llm", settings.llm_provider, list(_FACTORIES))
    return LimitedLLM(factory(settings), CallLimiter.from_settings("llm", settings))


@lru_cache
def _default_llm() -> LimitedLLM:
    return build_llm(get_settings())


def get_llm(settings: Settings | None = None) -> LimitedLLM:
    """The configured LLM. Without arguments, one shared instance per process
    (so the concurrency cap is global)."""
    return _default_llm() if settings is None else build_llm(settings)
