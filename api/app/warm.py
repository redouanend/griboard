"""R6 (test of 10/12, point 47): what the first lesson after a restart did cold, done at
startup instead, in a thread (the API answers at once; a lesson started meanwhile only waits
for what is not ready yet).

Measured before R6 (simulated lesson, fresh process): the first step's validation loaded the
board fonts (bold instances built by fontTools ≈ 0.9 s per set, the hand-drawn formula glyphs
≈ 0.6 s), ≈ 2.4 s in the event loop, i.e. before the first step and while every other request
waited."""

from __future__ import annotations

import asyncio
import logging
import time

log = logging.getLogger(__name__)


def warm_sync() -> float:
    """Fills the caches the first lesson needs; returns the seconds it took."""
    t0 = time.monotonic()
    from app.scenario import handmath, metrics, tex

    for bold in (False, True):
        metrics._fonts(bold, None)
        for key in metrics.FONT_KEYS:
            metrics._fonts(bold, key)
    handmath.hand_glyphs()
    tex.tex_extent(r"\frac{a}{b}+\sqrt{x^2}")
    _prompts()
    return time.monotonic() - t0


def _prompts() -> None:
    """The base system prompt of a lesson (its file read once)."""
    from app.generation import prompts

    prompts.system_prompt()


async def warm() -> None:
    """Started by the lifespan, never awaited by it (startup stays instant)."""
    try:
        took = await asyncio.to_thread(warm_sync)
    except Exception:  # noqa: BLE001 - a warm-up never stops the API
        log.exception("warm-up failed")
        return
    log.info("warm-up done in %.1f s (fonts, formula glyphs, prompts)", took)
