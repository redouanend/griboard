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
while a lesson starts (`starting`, `WAIT_MAX_S` at most): the first lesson never waits for it."""

from __future__ import annotations

import asyncio
import contextlib
import logging
import time
from collections.abc import Callable, Iterator

log = logging.getLogger(__name__)

WAIT_MAX_S = 60.0  # a lesson start lasting longer never stops the warm-up for good
_POLL_S = 0.2
_starting = 0  # lessons being started now


@contextlib.contextmanager
def starting() -> Iterator[None]:
    """A lesson is starting: the warm-up waits between two pieces until it is over."""
    global _starting
    _starting += 1
    try:
        yield
    finally:
        _starting -= 1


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
    try:
        for name, run in pieces():
            waited = 0.0
            while _starting and waited < WAIT_MAX_S:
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
