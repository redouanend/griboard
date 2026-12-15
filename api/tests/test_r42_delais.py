"""R42 (essai du 15/12, points 1 and 2): the delays of a live lesson.

- Chronology: the browser asks the step after N as soon as N starts playing (web,
  `lib/lesson/ahead.ts`); the writing of N+1 begins while N plays, so the end of N waits for
  nothing. After a wrong answer, the prepared step is kept: only the take-up is written.
- Event loop: the validation of a step (labels placed by M4: 2 s in the test of 15/12) runs in a
  thread; the loop keeps answering the other requests meanwhile.
"""

import asyncio
import time
from dataclasses import replace
from typing import Any

from app.generation import fil as fil_module
from app.generation.fil import Event, FilGenerator, FilSession
from app.providers.simulated import SimulatedLLM
from tests.test_fil import CAHIER_REQ
from tests.test_generation import HAIKU, limited

STEP_S = 0.4  # a step written by the model (12-15 s in the test of 15/12, scaled)
PLAY_S = 1.0  # a step played (30-40 s, scaled)


class _Timed:
    """The simulated model, with the moment each call starts (the writing of a step)."""

    def __init__(self, inner: SimulatedLLM) -> None:
        self.inner = inner
        self.starts: list[float] = []

    async def stream(self, request: Any):
        self.starts.append(time.monotonic())
        async for item in self.inner.stream(request):
            yield item

    async def complete(self, request: Any):
        self.starts.append(time.monotonic())
        return await self.inner.complete(request)

    def __getattr__(self, name: str) -> Any:
        return getattr(self.inner, name)


def _generator() -> tuple[FilGenerator, _Timed]:
    timed = _Timed(SimulatedLLM(ttft_s=STEP_S))
    llm = limited(timed)
    return FilGenerator(replace(HAIKU, forced=False), llm_for=lambda spec: llm), timed


async def test_the_next_step_is_written_while_a_step_plays() -> None:
    """Asked at the start of each step: the end of the step waits for nothing (old rule: asked
    15 s before its end, or after the answer: 12 to 15 s of « Je prépare la suite »)."""
    g, timed = _generator()
    session = FilSession(CAHIER_REQ, "interactif")
    _ = [e async for e in g.start(session)]
    await g.drain()
    after = "s1"
    waits: list[float] = []
    for _n in range(3):  # s1 -> s2 -> s3 -> s4
        started = time.monotonic()
        calls = len(timed.starts)
        asked = asyncio.create_task(g.next_step(session, after, []))  # at the start of `after`
        await asyncio.sleep(PLAY_S)  # `after` plays
        ended = time.monotonic()
        assert len(timed.starts) > calls, "the next step is not written while the step plays"
        assert timed.starts[calls] - started < 0.2  # its writing began at once
        assert timed.starts[calls] < ended
        out = await asked
        waits.append(time.monotonic() - ended)
        after = out["step"]["id"]
    assert after == "s4"
    assert max(waits) < 0.1  # no wait between two steps


async def test_after_a_wrong_answer_only_the_take_up_is_written() -> None:
    """s3 is a question: s4 is written while the student thinks; a wrong answer keeps it whole,
    only the take-up (short) is written after the answer, never the whole step again."""
    g, timed = _generator()
    session = FilSession(CAHIER_REQ, "interactif")
    _ = [e async for e in g.start(session)]
    await g.drain()
    await g.next_step(session, "s1", [])
    await g.next_step(session, "s2", [])
    prepared = await g.next_step(session, "s3", [])  # asked when s3 starts: s4 ready
    attempts = len(g.records)
    events = [Event("s3", "reponse", "augmente", False)]
    out = await g.next_step(session, "s3", events)
    assert out["step"]["id"] == "s4" and session.discarded == 0
    new = [r.attempt for r in g.records[attempts:]]
    assert new and all("remediation" in a for a in new)  # never `suite` (a whole step) again
    said = [b["say"] for b in out["step"]["beats"]]
    kept = [b["say"] for b in prepared["step"]["beats"]]
    assert said[-len(kept) :] == kept


async def _held(work) -> float:
    """The longest time the event loop was held while `work` runs (a ticker every 10 ms)."""
    worst = 0.0
    done = asyncio.Event()

    async def ticker() -> None:
        nonlocal worst
        while not done.is_set():
            before = time.monotonic()
            await asyncio.sleep(0.01)
            worst = max(worst, time.monotonic() - before - 0.01)

    tick = asyncio.create_task(ticker())
    try:
        result = await work
    finally:
        done.set()
        await tick
    assert result is not None
    return worst


async def test_the_validation_of_a_step_never_holds_the_event_loop(monkeypatch) -> None:
    """A validation of 0.3 s (labels placed, M4) runs in a thread: the loop is never held for
    more than 0.15 s (it was held 2.0 s on 15/12: every request waited)."""
    g, _ = _generator()
    session = FilSession(CAHIER_REQ, "interactif")
    _ = [e async for e in g.start(session)]
    await g.drain()
    real = fil_module.validate_step

    def slow(*args: Any, **kwargs: Any):
        time.sleep(0.3)  # synchronous work, as the placement of the labels
        return real(*args, **kwargs)

    monkeypatch.setattr(fil_module, "validate_step", slow)
    held = await _held(g.next_step(session, "s1", []))
    assert held < 0.15, f"event loop held {held:.2f} s"
    # the start too (step 1 read from the stream, its first beat)
    g2, _ = _generator()
    session2 = FilSession(CAHIER_REQ, "interactif")

    async def start() -> list[dict]:
        return [e async for e in g2.start(session2)]

    held = await _held(start())
    assert held < 0.15, f"event loop held {held:.2f} s at the start"
