"""Call limits wrapped around every provider implementation.

For each provider, one `CallLimiter`:
- gives call slots through a `PriorityGate` (a capped number of calls in flight; waiting
  calls are served by priority: live exchanges, then lesson generation, then voice, then the
  library batch; first come first served within a priority);
- respects the provider's per-minute limits (`RateWindow`: requests, input and output
  tokens, scaled by the part reserved for Griboard);
- bounds each attempt with a timeout and retries **once** on a timeout before any data;
- retries 429/5xx with jittered exponential backoff, honouring `retry-after`.

The priority, an estimate of the tokens and a waiting callback travel with the call in a
context variable (`call_context`), so the adapters' signatures stay simple. A Redis-backed
shared limiter (block L) plugs in at `_slot()`.
"""

import asyncio
import heapq
import itertools
import random
import time
from collections import deque
from collections.abc import AsyncIterator, Awaitable, Callable, Iterator
from contextlib import asynccontextmanager, contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, replace
from enum import IntEnum
from typing import Any

from app.config import Settings
from app.providers.errors import (
    ProviderHTTPError,
    ProviderRetriesExhaustedError,
    ProviderTimeoutError,
)

TIMEOUT_RETRIES = 1  # decision of block B: one new attempt after a timeout, before any data


class Priority(IntEnum):
    LIVE = 1  # live exchanges (answer, hint, question)
    LESSON = 2  # generation of a lesson being watched, next step first
    VOICE = 3  # voice of the steps
    LIBRARY = 4  # library pre-generation (batch)


@dataclass(frozen=True)
class CallContext:
    priority: Priority = Priority.LESSON
    # called with the place in the queue (1 = next) while the call waits for a slot
    on_wait: Callable[[int], None] | None = None
    est_input: int = 0  # estimated tokens, reserved in the rate window before the call
    est_output: int = 0


_CONTEXT: ContextVar[CallContext | None] = ContextVar("call_context", default=None)


@contextmanager
def call_context(**changes: Any) -> Iterator[CallContext]:
    """Set the priority / waiting callback / token estimate of the calls made inside."""
    token = _CONTEXT.set(replace(current_context(), **changes))
    try:
        yield current_context()
    finally:
        _CONTEXT.reset(token)


def current_context() -> CallContext:
    return _CONTEXT.get() or CallContext()


LIVE_RESERVE = 2  # R34: slots past the cap for the live exchanges only (Priority.LIVE)


class PriorityGate:
    """At most `capacity` holders; waiters are served by (priority, arrival)."""

    def __init__(self, capacity: int, live_reserve: int = 0) -> None:
        if capacity < 1:
            raise ValueError("capacity must be >= 1")
        self.capacity = capacity
        self.live_reserve = max(0, live_reserve)  # R34: slots past the cap, live calls only
        self.active = 0
        self._seq = itertools.count()
        self._waiters: list[list[Any]] = []  # heap of [priority, seq, future, on_wait, place]

    @property
    def waiting(self) -> int:
        return sum(1 for w in self._waiters if not w[2].done())

    def _notify(self) -> None:
        for rank, w in enumerate(sorted(self._waiters, key=lambda w: (w[0], w[1])), start=1):
            if w[3] is not None and w[4] != rank:
                w[4] = rank
                w[3](rank)

    async def acquire(
        self, priority: int = Priority.LESSON, on_wait: Callable[[int], None] | None = None
    ) -> None:
        if self.active < self.capacity and not self._waiters:
            self.active += 1
            return
        if int(priority) <= Priority.LIVE and self.active < self.capacity + self.live_reserve:
            # R34 (point 7): a live exchange never waits for a slot held by a lesson being
            # written ahead (a slot is never taken back): it has slots of its own past the cap
            self.active += 1
            return
        future = asyncio.get_running_loop().create_future()
        entry = [int(priority), next(self._seq), future, on_wait, 0]
        heapq.heappush(self._waiters, entry)
        self._notify()
        try:
            await future
        except asyncio.CancelledError:
            if future.done() and not future.cancelled():
                self.release()  # the slot was handed over just before the cancel
            else:
                self._waiters.remove(entry)
                heapq.heapify(self._waiters)
                self._notify()
            raise

    def release(self) -> None:
        if self.active > self.capacity:
            # R34: a slot past the cap goes to a live exchange waiting, else it is given back
            while self._waiters and self._waiters[0][2].done():
                heapq.heappop(self._waiters)
            if not self._waiters or self._waiters[0][0] > Priority.LIVE:
                self.active -= 1
                return
        while self._waiters:
            entry = heapq.heappop(self._waiters)
            if not entry[2].done():
                entry[2].set_result(None)  # the slot goes straight to the next waiter
                self._notify()
                return
        self.active -= 1

    @asynccontextmanager
    async def slot(
        self, priority: int = Priority.LESSON, on_wait: Callable[[int], None] | None = None
    ) -> AsyncIterator[None]:
        await self.acquire(priority, on_wait)
        try:
            yield
        finally:
            self.release()


class RateWindow:
    """Requests, input tokens and output tokens per sliding minute (0: no limit)."""

    WINDOW_S = 60.0

    def __init__(
        self,
        rpm: int = 0,
        itpm: int = 0,
        otpm: int = 0,
        share: float = 1.0,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        share = min(1.0, max(0.0, share)) or 1.0
        self.rpm = int(rpm * share)
        self.itpm = int(itpm * share)
        self.otpm = int(otpm * share)
        self.clock = clock
        self._events: deque[list[float]] = deque()  # [time, input, output]

    @property
    def enabled(self) -> bool:
        return bool(self.rpm or self.itpm or self.otpm)

    def _prune(self, now: float) -> None:
        while self._events and now - self._events[0][0] >= self.WINDOW_S:
            self._events.popleft()

    def _fits(self, est_in: int, est_out: int) -> bool:
        if not self._events:
            return True  # a single call larger than the limit still runs, alone
        used_in = sum(e[1] for e in self._events)
        used_out = sum(e[2] for e in self._events)
        return (
            (not self.rpm or len(self._events) + 1 <= self.rpm)
            and (not self.itpm or used_in + est_in <= self.itpm)
            and (not self.otpm or used_out + est_out <= self.otpm)
        )

    def wait_s(self, est_in: int = 0, est_out: int = 0) -> float:
        """0 if a call fits now, else the time until the oldest event leaves the window."""
        if not self.enabled:
            return 0.0
        now = self.clock()
        self._prune(now)
        if self._fits(est_in, est_out):
            return 0.0
        return max(0.01, self.WINDOW_S - (now - self._events[0][0]))

    async def reserve(self, est_in: int = 0, est_out: int = 0) -> list[float] | None:
        if not self.enabled:
            return None
        # time-based: the window frees itself when its oldest event turns one minute old
        while (delay := self.wait_s(est_in, est_out)) > 0:  # noqa: ASYNC110
            await asyncio.sleep(delay)
        event = [self.clock(), float(est_in), float(est_out)]
        self._events.append(event)
        return event

    @staticmethod
    def settle(event: list[float] | None, real_in: int, real_out: int) -> None:
        """Replace the estimate by the real counts once the call is done."""
        if event is not None:
            event[1], event[2] = float(real_in), float(real_out)


# measure(item) -> (input tokens, output tokens) when `item` carries the final usage
Measure = Callable[[Any], tuple[int, int] | None]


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
        first_chunk_timeout_s: float | None = None,
        rate: RateWindow | None = None,
    ) -> None:
        if max_concurrency < 1:
            raise ValueError(f"{name}: max concurrency must be >= 1")
        if max_retries < 0:
            raise ValueError(f"{name}: max retries must be >= 0")
        self.name = name
        self.max_concurrency = max_concurrency
        self.timeout_s = timeout_s
        self.first_chunk_timeout_s = first_chunk_timeout_s or timeout_s
        self.max_retries = max_retries
        self.backoff_base_s = backoff_base_s
        self.backoff_max_s = backoff_max_s
        self.gate = PriorityGate(max_concurrency, LIVE_RESERVE)
        self.rate = rate or RateWindow()

    @classmethod
    def from_settings(
        cls, kind: str, settings: Settings, rate: RateWindow | None = None
    ) -> "CallLimiter":
        is_llm = kind == "llm" or kind.startswith("llm:")
        return cls(
            kind,
            max_concurrency=getattr(settings, f"{kind.split(':')[0]}_max_concurrency"),
            timeout_s=settings.provider_timeout_s,
            max_retries=settings.provider_max_retries,
            backoff_base_s=settings.provider_backoff_base_s,
            backoff_max_s=settings.provider_backoff_max_s,
            first_chunk_timeout_s=settings.llm_first_chunk_timeout_s if is_llm else None,
            rate=rate,
        )

    @property
    def attempts(self) -> int:
        return self.max_retries + 1

    @asynccontextmanager
    async def _slot(self) -> AsyncIterator[list[float] | None]:
        ctx = current_context()
        async with self.gate.slot(ctx.priority, ctx.on_wait):
            yield await self.rate.reserve(ctx.est_input, ctx.est_output)

    def backoff_delay(self, retry: int, error: ProviderHTTPError) -> float:
        """Delay before retry number `retry` (0-based)."""
        if error.retry_after_s is not None:
            return max(0.0, error.retry_after_s) + random.uniform(0, self.backoff_base_s / 4)
        exp = min(self.backoff_max_s, self.backoff_base_s * (2**retry))
        return exp / 2 + random.uniform(0, exp / 2)

    def _timeout_error(self, what: str, limit: float) -> ProviderTimeoutError:
        return ProviderTimeoutError(f"{self.name}: {what} exceeded {limit}s")

    async def call[T](self, fn: Callable[[], Awaitable[T]], measure: Measure | None = None) -> T:
        """Run `fn()` under the limits. `fn` must start a fresh call each time."""
        last: ProviderHTTPError | None = None
        http_retries = timeouts = 0
        while True:
            try:
                async with self._slot() as event:
                    try:
                        async with asyncio.timeout(self.first_chunk_timeout_s):
                            result = await fn()
                    except TimeoutError as exc:
                        RateWindow.settle(event, 0, 0)
                        raise self._timeout_error("call", self.first_chunk_timeout_s) from exc
                    real = measure(result) if measure else None
                    if real is not None:
                        RateWindow.settle(event, *real)
                    return result
            except ProviderTimeoutError:
                if timeouts >= TIMEOUT_RETRIES:
                    raise
                timeouts += 1
            except ProviderHTTPError as exc:
                if not exc.retryable:
                    raise
                last = exc
                if http_retries >= self.max_retries:
                    break
                await asyncio.sleep(self.backoff_delay(http_retries, exc))
                http_retries += 1
        assert last is not None
        raise ProviderRetriesExhaustedError(self.name, self.attempts, last) from last

    async def stream[T](
        self, fn: Callable[[], AsyncIterator[T]], measure: Measure | None = None
    ) -> AsyncIterator[T]:
        """Stream `fn()` under the limits.

        The slot is held for the whole stream. The first chunk may take up to
        `first_chunk_timeout_s`, each next one `timeout_s`. Retries (429/5xx, and one retry
        on a timeout) happen only before the first chunk: once data has been yielded, an
        error goes straight to the caller.
        """
        last: ProviderHTTPError | None = None
        http_retries = timeouts = 0
        while True:
            started = False
            try:
                async with self._slot() as event:
                    iterator = aiter(fn())
                    while True:
                        limit = self.timeout_s if started else self.first_chunk_timeout_s
                        try:
                            async with asyncio.timeout(limit):
                                chunk = await anext(iterator)
                        except StopAsyncIteration:
                            return
                        except TimeoutError as exc:
                            what = "wait for next chunk" if started else "wait for first chunk"
                            raise self._timeout_error(what, limit) from exc
                        real = measure(chunk) if measure else None
                        if real is not None:
                            RateWindow.settle(event, *real)
                        started = True
                        yield chunk
            except ProviderTimeoutError:
                if started or timeouts >= TIMEOUT_RETRIES:
                    raise
                timeouts += 1
            except ProviderHTTPError as exc:
                if started or not exc.retryable:
                    raise
                last = exc
                if http_retries >= self.max_retries:
                    break
                await asyncio.sleep(self.backoff_delay(http_retries, exc))
                http_retries += 1
        assert last is not None
        raise ProviderRetriesExhaustedError(self.name, self.attempts, last) from last
