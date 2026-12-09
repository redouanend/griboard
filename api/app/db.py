"""Database engine and sessions (SQLAlchemy 2.x, async, psycopg 3).

S13s: the database never slows a lesson. Connections give up after ~2 s; after a failure the
database is set aside for ~2 min (no attempt, nothing waits, one log line); lesson routes never
await a write: `Deferred` runs journal and cache writes as background tasks.
"""

import asyncio
import logging
import time
from collections.abc import AsyncIterator, Awaitable, Callable
from functools import lru_cache
from pathlib import Path
from typing import Any

from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

from app.config import get_settings

log = logging.getLogger(__name__)

CONNECT_TIMEOUT_S = 2
POOL_TIMEOUT_S = 2
WRITE_TIMEOUT_S = 5.0
ASIDE_S = 120.0


class Base(DeclarativeBase):
    """Base class for ORM models (no tables yet)."""


@lru_cache
def get_engine() -> AsyncEngine:
    url = get_settings().database_url
    if not url:
        raise RuntimeError("DATABASE_URL is not set (see .env.example)")
    if url.startswith("sqlite"):  # B0a: tests and e2e only (aiosqlite, dev dependency)
        path = make_url(url).database
        if path and path != ":memory:":
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        return create_async_engine(url)
    return create_async_engine(
        url,
        pool_pre_ping=True,
        pool_timeout=POOL_TIMEOUT_S,
        connect_args={"connect_timeout": CONNECT_TIMEOUT_S},
    )


@lru_cache
def get_sessionmaker() -> async_sessionmaker[AsyncSession]:
    return async_sessionmaker(get_engine(), expire_on_commit=False)


async def get_session() -> AsyncIterator[AsyncSession]:
    """FastAPI dependency: one session per request."""
    async with get_sessionmaker()() as session:
        yield session


class DbGuard:
    """Sets the database aside for `aside_s` after a failure (circuit breaker)."""

    def __init__(self, aside_s: float = ASIDE_S, clock: Callable[[], float] = time.monotonic):
        self.aside_s = aside_s
        self.clock = clock
        self.until = 0.0

    def available(self) -> bool:
        return self.clock() >= self.until

    def failed(self, exc: BaseException) -> None:
        if self.available():  # one log line per outage, not one per write
            log.warning("database unreachable (%s): set aside for %.0f s", exc, self.aside_s)
        self.until = self.clock() + self.aside_s

    def reset(self) -> None:
        self.until = 0.0


GUARD = DbGuard()
_TASKS: set[asyncio.Task] = set()


async def guarded(write: Callable[[], Awaitable[Any]], guard: DbGuard = GUARD) -> None:
    """Runs one write unless the database is set aside; never raises."""
    if not guard.available():
        return
    try:
        await asyncio.wait_for(write(), WRITE_TIMEOUT_S)
    except Exception as exc:  # noqa: BLE001
        guard.failed(exc)


def in_background(write: Callable[[], Awaitable[Any]], guard: DbGuard = GUARD) -> None:
    """Schedules a write; the caller never waits for the database."""
    if not guard.available():
        return
    task = asyncio.get_running_loop().create_task(guarded(write, guard))
    _TASKS.add(task)
    task.add_done_callback(_TASKS.discard)


async def drain() -> None:
    """Tests: waits for the pending background writes."""
    while _TASKS:
        await asyncio.gather(*list(_TASKS), return_exceptions=True)


class Deferred:
    """Wraps any `add(...)` writer (journal, cache index): the write runs in the background."""

    def __init__(self, inner: Any, guard: DbGuard = GUARD) -> None:
        self.inner = inner
        self.guard = guard

    async def add(self, *args: Any) -> None:
        in_background(lambda: self.inner.add(*args), self.guard)
