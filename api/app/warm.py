"""R6 (test of 10/12, point 47): what the first lesson after a restart did cold, done at
startup instead, in a thread (the API answers at once; a lesson started meanwhile only waits
for what is not ready yet).

Measured before R6 (simulated lesson, fresh process): the first step's validation loaded the
board fonts (bold instances built by fontTools ≈ 0.9 s per set, the hand-drawn formula glyphs
≈ 0.6 s), ≈ 2.4 s in the event loop, i.e. before the first step and while every other request
waited.

R11 (essai du 10/12 18 h 28, point 77): measured 19 to 23 s after a restart on the dev machine,
the whole warm-up in one thread weighed on the first lesson (the GIL taken from the event loop
that streams it). It is now done in short pieces, the most needed first (the board font, then
the bold ones, then the formula glyphs), each its own thread call; between two pieces it waits
while a lesson starts (`starting`, `WAIT_MAX_S` at most): the first lesson never waits for it.

R14 (retour 82, reproduced three times: the first lesson 40 to 70 s after a restart, the
database set aside with an empty « () » and two 500 of the proxy): the warm-up paused only
while step 1 was written, and took up again right after, when the lesson's voices, layouts and
database writes all come at once. A thread that computes fonts takes the GIL from the event loop
(measured here: 60 database writes 0.15 s alone, 15.5 s with a computing thread, one of them
timing out with a bare `TimeoutError`). Now it waits while any lesson asks the API
(`active`, called for each request of a lesson; QUIET_S of silence before the next piece), and
the database pool is opened first (`db.open_pool`): no connection is made during a start."""

from __future__ import annotations

import asyncio
import contextlib
import logging
import time
from collections.abc import Callable, Iterator

log = logging.getLogger(__name__)

WAIT_MAX_S = 60.0  # a lesson start lasting longer never stops the warm-up for good
QUIET_S = 15.0  # R14: seconds without a request of a lesson before the next piece
_POLL_S = 0.2
_starting = 0  # lessons being started now
_last_active = float("-inf")  # R14: the last request of a lesson (monotonic)


def active() -> None:
    """R14: a request of a lesson now (the warm-up waits QUIET_S after the last one)."""
    global _last_active
    _last_active = time.monotonic()


def busy() -> bool:
    """A lesson starts, or asked the API less than QUIET_S ago: the warm-up waits."""
    return _starting > 0 or time.monotonic() - _last_active < QUIET_S


@contextlib.contextmanager
def starting() -> Iterator[None]:
    """A lesson is starting: the warm-up waits between two pieces until it is over."""
    global _starting
    _starting += 1
    active()
    try:
        yield
    finally:
        _starting -= 1
        active()


def pieces() -> list[tuple[str, Callable[[], object]]]:
    """The warm-up in short pieces, the most needed first."""
    from app.scenario import handmath, metrics, tex

    out: list[tuple[str, Callable[[], object]]] = [
        ("police", lambda: metrics._fonts(False, None)),
        ("police grasse", lambda: metrics._fonts(True, None)),
        ("glyphes", handmath.hand_glyphs),
        ("formule", lambda: tex.tex_extent(r"\frac{a}{b}+\sqrt{x^2}")),
        ("prompt", _prompts),
    ]
    for key in metrics.FONT_KEYS:
        out.append((f"police {key}", lambda key=key: metrics._fonts(False, key)))
        out.append((f"police grasse {key}", lambda key=key: metrics._fonts(True, key)))
    return out


def warm_sync() -> float:
    """Fills the caches the first lesson needs; returns the seconds it took."""
    t0 = time.monotonic()
    for _name, run in pieces():
        run()
    return time.monotonic() - t0


def _prompts() -> None:
    """The base system prompt of a lesson (its file read once)."""
    from app.generation import prompts

    prompts.system_prompt()


async def warm() -> None:
    """Started by the lifespan, never awaited by it (startup stays instant). R11: piece by
    piece, giving way to a lesson that starts."""
    t0 = time.monotonic()
    work = 0.0
    from app.db import open_pool

    await open_pool()  # R14: the connections of the first lesson, made before any lesson
    try:
        for name, run in pieces():
            waited = 0.0
            while busy() and waited < WAIT_MAX_S:
                await asyncio.sleep(_POLL_S)
                waited += _POLL_S
            t = time.monotonic()
            await asyncio.to_thread(run)
            work += time.monotonic() - t
            log.debug("warm-up: %s in %.2f s", name, time.monotonic() - t)
    except Exception:  # noqa: BLE001 - a warm-up never stops the API
        log.exception("warm-up failed")
        return
    log.info(
        "warm-up done in %.1f s of work (%.1f s in all; fonts, formula glyphs, prompts)",
        work,
        time.monotonic() - t0,
    )
