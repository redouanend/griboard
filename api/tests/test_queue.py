"""Priority queue in front of the limiter, per-minute limits, per-student cap, light load
test with simulated providers (realistic latencies, scaled down)."""

import asyncio
import random

import pytest

from app.config import Settings
from app.generation.queue import StudentBusy, StudentSlots
from app.providers.limits import (
    LIVE_RESERVE,
    CallLimiter,
    Priority,
    PriorityGate,
    RateWindow,
    call_context,
)
from app.providers.llm import LimitedLLM, LLMMessage, LLMRequest
from app.providers.simulated import ScriptedLLM, SimulatedLLM

REQUEST = LLMRequest(messages=[LLMMessage("user", "x")], system="S")


async def test_gate_serves_by_priority_then_arrival() -> None:
    gate = PriorityGate(1)
    order: list[str] = []
    await gate.acquire()  # the slot is taken

    async def wait(name: str, priority: Priority) -> None:
        await gate.acquire(priority)
        order.append(name)
        gate.release()

    tasks = [
        asyncio.create_task(wait("library", Priority.LIBRARY)),
        asyncio.create_task(wait("lesson-1", Priority.LESSON)),
        asyncio.create_task(wait("voice", Priority.VOICE)),
        asyncio.create_task(wait("live", Priority.LIVE)),
        asyncio.create_task(wait("lesson-2", Priority.LESSON)),
    ]
    await asyncio.sleep(0)
    assert gate.waiting == 5
    gate.release()
    await asyncio.gather(*tasks)
    assert order == ["live", "lesson-1", "lesson-2", "voice", "library"]
    assert gate.active == 0


async def test_gate_reports_the_place_in_the_queue() -> None:
    gate = PriorityGate(1)
    await gate.acquire()
    places: dict[str, list[int]] = {"a": [], "b": []}
    ta = asyncio.create_task(gate.acquire(Priority.LESSON, places["a"].append))
    await asyncio.sleep(0)
    tb = asyncio.create_task(gate.acquire(Priority.LIVE, places["b"].append))
    await asyncio.sleep(0)
    assert places == {"a": [1, 2], "b": [1]}  # the live call went ahead of `a`
    gate.release()
    await tb
    assert places["a"] == [1, 2, 1]
    gate.release()
    await ta
    gate.release()
    assert gate.active == 0


async def test_cancelled_waiter_leaves_the_queue() -> None:
    gate = PriorityGate(1)
    await gate.acquire()
    task = asyncio.create_task(gate.acquire())
    await asyncio.sleep(0)
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    assert gate.waiting == 0
    gate.release()
    assert gate.active == 0


async def test_rate_window_waits_for_the_minute_to_free() -> None:
    now = [0.0]
    window = RateWindow(rpm=2, itpm=1000, otpm=0, share=1.0, clock=lambda: now[0])
    await window.reserve(100)
    event = await window.reserve(100)
    assert window.wait_s(100) == pytest.approx(60.0)  # 3rd request in the same minute
    now[0] = 30.0
    assert window.wait_s(100) == pytest.approx(30.0)
    now[0] = 60.0
    assert window.wait_s(100) == 0.0
    RateWindow.settle(event, 0, 0)
    other = RateWindow(itpm=1000, clock=lambda: 0.0)
    first = await other.reserve(100)
    RateWindow.settle(first, 900, 0)  # the real count is larger than the estimate
    assert other.wait_s(200) > 0


def test_rate_window_share_reserves_part_of_the_limits() -> None:
    s = Settings(_env_file=None, anthropic_share=0.25)
    from app.providers.llm import rate_window

    w = rate_window("anthropic", s)
    assert (w.rpm, w.itpm, w.otpm) == (1000, 500_000, 100_000)
    assert not rate_window("fake", s).enabled


def test_a_call_larger_than_the_limit_still_runs_alone() -> None:
    window = RateWindow(itpm=10)
    assert window.wait_s(50) == 0.0


async def test_limiter_reserves_estimate_and_settles_real_usage() -> None:
    now = [0.0]
    limiter = CallLimiter(
        "llm",
        max_concurrency=2,
        timeout_s=1,
        max_retries=0,
        backoff_base_s=0.001,
        backoff_max_s=0.001,
        rate=RateWindow(itpm=1_000_000, otpm=1_000_000, clock=lambda: now[0]),
    )
    llm = LimitedLLM(ScriptedLLM(replies=["abc"]), limiter)
    with call_context(est_input=5000, est_output=8000):
        response = await llm.complete(REQUEST)
    event = limiter.rate._events[0]
    real_in = response.usage.input_tokens + response.usage.cache_write_tokens
    assert event[1:] == [real_in, response.usage.output_tokens]


def test_student_slots() -> None:
    slots = StudentSlots(1)

    async def scenario() -> None:
        async with slots.hold("eve"):
            with pytest.raises(StudentBusy):
                async with slots.hold("eve"):
                    pass
            async with slots.hold("bob"):
                assert slots.running == {"eve": 1, "bob": 1}
        assert slots.running == {}

    asyncio.run(scenario())


async def test_light_load_priorities_hold_under_saturation() -> None:
    """60 simulated calls on 4 slots: every call finishes, never more than 4 at once (R34: plus
    the 2 slots kept for the live exchanges), and the live exchanges wait less than the batch."""
    random.seed(1)
    inner = SimulatedLLM(ttft_s=0.005, tokens_per_s=100_000)
    inner.reply_for = lambda request: "x" * 2000  # type: ignore[method-assign]
    in_flight = peak = 0
    original = inner.stream

    async def counted(request):
        nonlocal in_flight, peak
        in_flight += 1
        peak = max(peak, in_flight)
        try:
            async for item in original(request):
                yield item
        finally:
            in_flight -= 1

    inner.stream = counted  # type: ignore[method-assign]
    limiter = CallLimiter(
        "llm", max_concurrency=4, timeout_s=5, max_retries=0, backoff_base_s=0, backoff_max_s=0
    )
    llm = LimitedLLM(inner, limiter)
    loop = asyncio.get_running_loop()
    waits: dict[Priority, list[float]] = {p: [] for p in Priority}

    async def one(priority: Priority) -> None:
        start = loop.time()
        with call_context(priority=priority):
            async for _ in llm.stream(REQUEST):
                pass
        waits[priority].append(loop.time() - start)

    priorities = [random.choice(list(Priority)) for _ in range(60)]
    await asyncio.gather(*(one(p) for p in priorities))
    assert sum(len(v) for v in waits.values()) == 60
    assert peak <= 4 + LIVE_RESERVE
    mean = {p: sum(v) / len(v) for p, v in waits.items() if v}
    assert mean[Priority.LIVE] < mean[Priority.LIBRARY]


async def test_r34_a_live_call_never_waits_for_slots_held_by_lessons() -> None:
    """R34 (essai du 13/12, point 7): the 4 slots held by lessons written ahead: a live call
    (the intervention) takes one of its own at once; past the cap, the slot is given back."""
    gate = PriorityGate(4, LIVE_RESERVE)
    for _ in range(4):
        await gate.acquire(Priority.LESSON)
    await asyncio.wait_for(gate.acquire(Priority.LIVE), 0.1)  # never queued
    assert gate.active == 5
    lesson = asyncio.create_task(gate.acquire(Priority.LESSON))
    await asyncio.sleep(0)
    assert not lesson.done()  # the lessons stay at 4
    gate.release()  # the live slot: given back, the lesson still waits
    await asyncio.sleep(0)
    assert gate.active == 4 and not lesson.done()
    gate.release()  # a lesson's slot: to the lesson waiting
    await asyncio.wait_for(lesson, 0.1)
    assert gate.active == 4


async def test_r34_past_the_cap_a_freed_slot_goes_to_a_live_call_waiting() -> None:
    gate = PriorityGate(1, 1)
    await gate.acquire(Priority.LESSON)
    await gate.acquire(Priority.LIVE)  # its reserved slot
    live = asyncio.create_task(gate.acquire(Priority.LIVE))
    await asyncio.sleep(0)
    assert not live.done()
    gate.release()
    await asyncio.wait_for(live, 0.1)
    assert gate.active == 2
