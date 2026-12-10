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

R14 (essai du 10/12 vers 21 h, retour 82: « database unreachable (): set aside for 120 s » at
the start of a lesson, just after a restart): a FULL POOL is not a database out of reach. The
start of a lesson fires many writes at once (one `tts_cache` row per sentence said, the cost
journals, the minutes served), each in its own task: with 5 + 10 connections and a pool timeout
of 2 s, the 16th waited 2 s and set the whole database aside (reproduced on Postgres: 60 writes
of 0.5 s). Now: background writes go through a few slots (`WRITE_SLOTS`, the rest wait their
turn in memory, never counted in their timeout), the pool keeps more connections and waits
longer (`POOL_SIZE`, `POOL_TIMEOUT_S`); a pool still full (`sqlalchemy.exc.TimeoutError`) only
drops or delays that write; a write that times out (`TimeoutError`, no message: the empty
« () » of the log) counts as slow, and only `SLOW_STRIKES` slow writes in a row set the database
aside. The log always names the type of the error.
"""

import asyncio
import logging
import time
import weakref
from collections import deque
from collections.abc import AsyncIterator, Awaitable, Callable
from functools import lru_cache
from pathlib import Path
from typing import Any

from sqlalchemy import exc as sa_exc
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import (
    AsyncConnection,
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

from app.config import get_settings

log = logging.getLogger(__name__)

CONNECT_TIMEOUT_S = 2
POOL_SIZE = 10  # R14: connections kept (5 before), plus POOL_OVERFLOW made when needed
POOL_OVERFLOW = 10
POOL_TIMEOUT_S = 10  # R14: a full pool waits (2 s before, then the database was set aside)
WRITE_TIMEOUT_S = 5.0  # one write, once it has its slot (the wait for a slot is not counted)
WRITE_SLOTS = 4  # R14: background writes at once (journals, voice cache, minutes)
WRITES_WAITING_MAX = 2000  # background writes waiting for a slot at most (then dropped, logged)
SLOW_STRIKES = 3  # R14: slow writes in a row before the database is set aside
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
        pool_size=POOL_SIZE,
        max_overflow=POOL_OVERFLOW,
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


def described(exc: BaseException) -> str:
    """R14: the type of an error and its message, never an empty « () » in the log."""
    message = str(exc).strip().splitlines()[0][:200] if str(exc).strip() else ""
    return f"{type(exc).__name__}: {message}" if message else f"{type(exc).__name__}, sans message"


async def open_pool(count: int = POOL_SIZE) -> int:
    """R14: opens the pool's connections at startup (Postgres only), so that the first lesson
    never makes one while the warm-up computes; never raises. The number opened."""
    url = get_settings().database_url
    if not url or url.startswith("sqlite"):
        return 0
    engine = get_engine()

    async def one() -> AsyncConnection:
        return await engine.connect()

    t0 = time.monotonic()
    try:
        got = await asyncio.wait_for(
            asyncio.gather(*(one() for _ in range(count)), return_exceptions=True),
            CONNECT_TIMEOUT_S * 3,
        )
    except Exception as exc:  # noqa: BLE001 - the lessons open their own, as before
        log.warning("database pool: not opened at startup (%s)", described(exc))
        return 0
    opened = [c for c in got if isinstance(c, AsyncConnection)]
    for conn in opened:
        await conn.close()  # back to the pool, kept open
    errors = [c for c in got if isinstance(c, BaseException)]
    if errors:
        log.warning("database pool: %d/%d opened (%s)", len(opened), count, described(errors[0]))
    else:
        log.info("database pool: %d connections opened in %.2f s", count, time.monotonic() - t0)
    return len(opened)


class DbGuard:
    """Sets the database aside for `aside_s` after a failure (circuit breaker). `name`: which
    one in the log (the journals' or the starts')."""

    def __init__(
        self,
        aside_s: float = ASIDE_S,
        clock: Callable[[], float] = time.monotonic,
        name: str = "journal",
    ):
        self.aside_s = aside_s
        self.clock = clock
        self.name = name
        self.until = 0.0
        self.slow = 0  # R14: slow writes in a row

    def available(self) -> bool:
        return self.clock() >= self.until

    def failed(self, exc: BaseException) -> None:
        if self.available():  # one log line per outage, not one per write
            log.warning(
                "database unreachable (%s) [%s]: set aside for %.0f s",
                described(exc),
                self.name,
                self.aside_s,
            )
        self.until = self.clock() + self.aside_s
        self.slow = 0

    def slowed(self, exc: BaseException) -> None:
        """R14: a write too slow (or a pool still full): set aside only after SLOW_STRIKES in a
        row, the database answers but is busy."""
        self.slow += 1
        log.warning(
            "database slow (%s) [%s]: %d/%d in a row",
            described(exc),
            self.name,
            self.slow,
            SLOW_STRIKES,
        )
        if self.slow >= SLOW_STRIKES:
            self.failed(exc)

    def succeeded(self) -> None:
        self.slow = 0

    def reset(self) -> None:
        self.until = 0.0
        self.slow = 0


GUARD = DbGuard()
_TASKS: set[asyncio.Task] = set()
_SLOTS: "weakref.WeakKeyDictionary[asyncio.AbstractEventLoop, asyncio.Semaphore]" = (
    weakref.WeakKeyDictionary()
)
_dropped_writes = 0


def slow(exc: BaseException) -> bool:
    """R14: the database answers but slowly: a write that timed out (`TimeoutError`, raised by
    `wait_for`) or a pool still full after POOL_TIMEOUT_S (`sqlalchemy.exc.TimeoutError`)."""
    return isinstance(exc, (TimeoutError, asyncio.TimeoutError, sa_exc.TimeoutError))


def unreachable(exc: BaseException) -> bool:
    """B0h: the database cannot be reached (refused, connection lost or failed), as opposed to
    a write it refused (a constraint, a value too long): only the first sets it aside. R14: a
    slow write or a full pool is not (`slow`)."""
    if slow(exc):
        return False
    if isinstance(exc, sa_exc.DBAPIError) and exc.connection_invalidated:
        return True
    return isinstance(
        exc,
        (
            OSError,
            ConnectionError,
            sa_exc.OperationalError,
            sa_exc.InterfaceError,
            sa_exc.DisconnectionError,
        ),
    )


def write_slot() -> asyncio.Semaphore:
    """R14: the slots of the background writes of this event loop (WRITE_SLOTS at once)."""
    loop = asyncio.get_running_loop()
    found = _SLOTS.get(loop)
    if found is None:
        found = _SLOTS[loop] = asyncio.Semaphore(WRITE_SLOTS)
    return found


def _write_failed(exc: BaseException, guard: DbGuard) -> None:
    if slow(exc):
        guard.slowed(exc)
    elif unreachable(exc):
        guard.failed(exc)
    else:  # B0h: this write only (never the next ones)
        log.warning("database write refused: %s", described(exc))


async def guarded(write: Callable[[], Awaitable[Any]], guard: DbGuard = GUARD) -> None:
    """Runs one write unless the database is set aside; never raises. R14: waits for a slot
    first (not counted in WRITE_TIMEOUT_S)."""
    if not guard.available():
        return
    async with write_slot():
        if not guard.available():
            return
        try:
            await asyncio.wait_for(write(), WRITE_TIMEOUT_S)
        except Exception as exc:  # noqa: BLE001
            _write_failed(exc, guard)
        else:
            guard.succeeded()


def in_background(write: Callable[[], Awaitable[Any]], guard: DbGuard = GUARD) -> None:
    """Schedules a write; the caller never waits for the database."""
    global _dropped_writes
    if not guard.available():
        return
    if len(_TASKS) >= WRITES_WAITING_MAX:  # R14: never an endless queue in memory
        _dropped_writes += 1
        if _dropped_writes == 1 or _dropped_writes % 100 == 0:
            log.warning("database busy: %d background writes dropped", _dropped_writes)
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
                    async with write_slot():  # R14: as the other background writes
                        await asyncio.wait_for(self.inner.add(*args), WRITE_TIMEOUT_S)
                except Exception as exc:  # noqa: BLE001
                    if slow(exc) or unreachable(exc):  # R14: slow: waits too, never dropped
                        _write_failed(exc, self.guard)
                        log.warning("cost journal: %d records wait", len(self.pending))
                        return written
                    log.error("cost journal: a record refused (%s), dropped", described(exc))
                else:
                    written += 1
                    self.guard.succeeded()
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
