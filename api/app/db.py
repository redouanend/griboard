"""Database engine and sessions (SQLAlchemy 2.x, async, psycopg 3).

S13s: the database never slows a lesson. Connections give up after ~2 s; after a failure the
database is set aside for ~2 min (no attempt, nothing waits, one log line); lesson routes never
await a write: `Deferred` runs journal and cache writes as background tasks.

B0h (the cost of /admin lower than /cout): only an error of the CONNECTION (refused, timeout,
pool exhausted) sets the database aside; before, any failed write did (a second insert of the
same voice in `tts_cache`, a value too long), and every journal write of the next 2 minutes was
dropped without a word, so the costs of a lesson went missing from `llm_calls` / `tts_calls`.
And the cost journals go through a `Ledger`: a record is never dropped while the database is
set aside or slow, it waits in memory and is written with the next ones (and before /admin
reads the costs).
"""

import asyncio
import logging
import time
from collections import deque
from collections.abc import AsyncIterator, Awaitable, Callable
from functools import lru_cache
from pathlib import Path
from typing import Any

from sqlalchemy import exc as sa_exc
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


def unreachable(exc: BaseException) -> bool:
    """B0h: the database cannot be reached (refused, timeout, pool exhausted), as opposed to a
    write it refused (a constraint, a value too long): only the first sets it aside."""
    if isinstance(exc, sa_exc.DBAPIError) and exc.connection_invalidated:
        return True
    return isinstance(
        exc,
        (
            TimeoutError,
            asyncio.TimeoutError,
            OSError,
            ConnectionError,
            sa_exc.OperationalError,
            sa_exc.InterfaceError,
            sa_exc.DisconnectionError,
            sa_exc.TimeoutError,
        ),
    )


async def guarded(write: Callable[[], Awaitable[Any]], guard: DbGuard = GUARD) -> None:
    """Runs one write unless the database is set aside; never raises."""
    if not guard.available():
        return
    try:
        await asyncio.wait_for(write(), WRITE_TIMEOUT_S)
    except Exception as exc:  # noqa: BLE001
        if unreachable(exc):
            guard.failed(exc)
        else:  # B0h: this write only (never the next ones)
            log.warning("database write refused: %s", type(exc).__name__)


def in_background(write: Callable[[], Awaitable[Any]], guard: DbGuard = GUARD) -> None:
    """Schedules a write; the caller never waits for the database."""
    if not guard.available():
        return
    task = asyncio.get_running_loop().create_task(guarded(write, guard))
    _TASKS.add(task)
    task.add_done_callback(_TASKS.discard)


LEDGER_MAX = 20_000  # records kept in memory at most while the database is away
_LEDGERS: list["Ledger"] = []


class Ledger:
    """B0h: the cost journals (`llm_calls`, `tts_calls`). Like `Deferred` (the caller never
    waits), but a record is never dropped silently: while the database is set aside or a write
    fails for the connection, it waits in memory (LEDGER_MAX at most, then the oldest go, with an
    error in the log) and is written with the next records, or by `flush_ledgers` (/admin). A
    record the database refuses (a value it cannot take) is logged and dropped: retrying it
    would never help."""

    def __init__(self, inner: Any, guard: DbGuard | None = None, limit: int = LEDGER_MAX) -> None:
        self.inner = inner
        self._guard = guard  # None: the module's GUARD, read at each write
        self.pending: deque[tuple[Any, ...]] = deque()
        self.limit = limit
        self.flushing = False
        self.dropped = 0
        _LEDGERS.append(self)

    @property
    def guard(self) -> DbGuard:
        return self._guard if self._guard is not None else GUARD

    async def add(self, *args: Any) -> None:
        if len(self.pending) >= self.limit:
            self.pending.popleft()
            self.dropped += 1
            log.error("cost journal: %d records lost (database away too long)", self.dropped)
        self.pending.append(args)
        if self.guard.available() and not self.flushing:
            task = asyncio.get_running_loop().create_task(self.flush())
            _TASKS.add(task)
            task.add_done_callback(_TASKS.discard)

    async def flush(self, force: bool = False) -> int:
        """Writes what waits, in order; stops at the first error of the connection (the rest
        waits). The number written. `force`: even while the database is set aside (/admin,
        which reads it anyway)."""
        if self.flushing or not (force or self.guard.available()):
            return 0
        self.flushing = True
        written = 0
        try:
            while self.pending:
                args = self.pending[0]
                try:
                    await asyncio.wait_for(self.inner.add(*args), WRITE_TIMEOUT_S)
                except Exception as exc:  # noqa: BLE001
                    if unreachable(exc):
                        self.guard.failed(exc)
                        log.warning("cost journal: %d records wait", len(self.pending))
                        return written
                    log.error("cost journal: a record refused (%s), dropped", type(exc).__name__)
                else:
                    written += 1
                if self.pending and self.pending[0] is args:
                    self.pending.popleft()
        finally:
            self.flushing = False
        return written


_SHARED: dict[str, tuple[Any, Ledger]] = {}


def shared_ledger(name: str, sessionmaker: Any, make: Callable[[], Any]) -> Ledger:
    """One ledger per journal (`name`) of the current database, shared by every lesson: what
    waits for one lesson is written with the records of the next ones."""
    found = _SHARED.get(name)
    if found is not None and found[0] is sessionmaker:
        return found[1]
    if found is not None and found[1] in _LEDGERS:  # another database (tests): forgotten
        _LEDGERS.remove(found[1])
    ledger = Ledger(make())
    _SHARED[name] = (sessionmaker, ledger)
    return ledger


async def flush_ledgers() -> None:
    """Writes the cost records that wait (before /admin reads the costs: the database answers
    it), two tries each; never raises."""
    for ledger in list(_LEDGERS):
        for _ in range(2):
            try:
                await ledger.flush(force=True)
            except Exception:  # noqa: BLE001
                log.exception("cost journal: flush failed")
            if not ledger.pending:
                break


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
