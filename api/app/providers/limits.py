"""Call limits wrapped around every provider implementation.

For each provider kind (llm, tts, stt), one `CallLimiter` caps the number of
calls in flight (asyncio.Semaphore), bounds each attempt with a timeout and
retries 429/5xx with jittered exponential backoff, honouring `retry-after`.

Room is left for later blocks: a tokens-per-minute limiter (S08), a priority
queue and a Redis-backed shared limiter (block L) plug in at `_slot()`.
"""

import asyncio
import random
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager

from app.config import Settings
from app.providers.errors import (
    ProviderHTTPError,
    ProviderRetriesExhaustedError,
    ProviderTimeoutError,
)


class CallLimiter:
    def __init__(
        self,
        name: str,
        *,
        max_concurrency: int,
        timeout_s: float,
        max_retries: int,
        backoff_base_s: float,
        backoff_max_s: float,
    ) -> None:
        if max_concurrency < 1:
            raise ValueError(f"{name}: max concurrency must be >= 1")
        if max_retries < 0:
            raise ValueError(f"{name}: max retries must be >= 0")
        self.name = name
        self.max_concurrency = max_concurrency
        self.timeout_s = timeout_s
        self.max_retries = max_retries
        self.backoff_base_s = backoff_base_s
        self.backoff_max_s = backoff_max_s
        self._semaphore = asyncio.Semaphore(max_concurrency)

    @classmethod
    def from_settings(cls, kind: str, settings: Settings) -> "CallLimiter":
        return cls(
            kind,
            max_concurrency=getattr(settings, f"{kind}_max_concurrency"),
            timeout_s=settings.provider_timeout_s,
            max_retries=settings.provider_max_retries,
            backoff_base_s=settings.provider_backoff_base_s,
            backoff_max_s=settings.provider_backoff_max_s,
        )

    @property
    def attempts(self) -> int:
        return self.max_retries + 1

    @asynccontextmanager
    async def _slot(self) -> AsyncIterator[None]:
        # Future hooks: priority queue, tokens-per-minute budget, shared limiter.
        async with self._semaphore:
            yield

    def backoff_delay(self, retry: int, error: ProviderHTTPError) -> float:
        """Delay before retry number `retry` (0-based)."""
        if error.retry_after_s is not None:
            return max(0.0, error.retry_after_s) + random.uniform(0, self.backoff_base_s / 4)
        exp = min(self.backoff_max_s, self.backoff_base_s * (2**retry))
        return exp / 2 + random.uniform(0, exp / 2)

    def _timeout_error(self, what: str) -> ProviderTimeoutError:
        return ProviderTimeoutError(f"{self.name}: {what} exceeded {self.timeout_s}s")

    async def call[T](self, fn: Callable[[], Awaitable[T]]) -> T:
        """Run `fn()` under the limits. `fn` must start a fresh call each time."""
        last: ProviderHTTPError | None = None
        for attempt in range(self.attempts):
            if last is not None:
                # The slot is released while waiting, so other calls can proceed.
                await asyncio.sleep(self.backoff_delay(attempt - 1, last))
            try:
                async with self._slot():
                    try:
                        async with asyncio.timeout(self.timeout_s):
                            return await fn()
                    except TimeoutError as exc:
                        raise self._timeout_error("call") from exc
            except ProviderHTTPError as exc:
                if not exc.retryable:
                    raise
                last = exc
        assert last is not None
        raise ProviderRetriesExhaustedError(self.name, self.attempts, last) from last

    async def stream[T](self, fn: Callable[[], AsyncIterator[T]]) -> AsyncIterator[T]:
        """Stream `fn()` under the limits.

        The slot is held for the whole stream and the timeout applies to each
        chunk. Retries happen only before the first chunk: once data has been
        yielded, an error goes straight to the caller.
        """
        last: ProviderHTTPError | None = None
        for attempt in range(self.attempts):
            if last is not None:
                await asyncio.sleep(self.backoff_delay(attempt - 1, last))
            started = False
            try:
                async with self._slot():
                    iterator = aiter(fn())
                    while True:
                        try:
                            async with asyncio.timeout(self.timeout_s):
                                chunk = await anext(iterator)
                        except StopAsyncIteration:
                            return
                        except TimeoutError as exc:
                            raise self._timeout_error("wait for next chunk") from exc
                        started = True
                        yield chunk
            except ProviderHTTPError as exc:
                if started or not exc.retryable:
                    raise
                last = exc
        assert last is not None
        raise ProviderRetriesExhaustedError(self.name, self.attempts, last) from last
