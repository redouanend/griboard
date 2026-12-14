"""D3 (DECISIONS 11/12 02 h 15): the partial repair of C5 (only the faulty beats asked again,
`faulty_parts`, `fil_part_repair_message`) for every step, not only step 1; the whole step, then
the escalation (Sonnet), only after it.

The simulated bench (`python -m tests.test_d3_reparation`): lessons of 7 steps written by a
scripted model where each beat it writes is faulty with the probability `p` (a text without
text, refused for `schema`, never mended by the code), whether it writes a whole step or only
the beats asked; the fallback model always answers right. The share of the steps 2 to 7 that
went to the fallback is measured with the whole step asked again (before D3) and with the
faulty beats only (after). No paid call.
"""

from __future__ import annotations

import asyncio
import copy
import json
import random
import re
import sys
from dataclasses import dataclass, field

import app.generation.fil as fil_module
from app.generation.fil import FilGenerator, FilSession
from app.providers.simulated import ScriptedLLM
from tests.test_g1_refus import RAW
from tests.test_generation import HAIKU, REQUEST, SONNET, dumps, limited

_PART_BEATS = re.compile(r"`beats\[(\d+)\]`")
# « J'écoute » (expose): every step explains, no question (R7 sets the kinds of the other mode)
CLEAN = {
    s["id"]: {**{k: v for k, v in s.items() if k != "question"}, "kind": "explain"}
    for s in RAW["steps"]
}


@dataclass
class BeatFaults(ScriptedLLM):
    """Each beat written is faulty with the probability `p` (seeded); the start is right."""

    p: float = 0.0
    seed: int = 0
    current: str = ""
    asked: list[str] = field(default_factory=list)
    n: int = 0

    def __post_init__(self) -> None:
        self.rng = random.Random(self.seed)
        self.clean = CLEAN

    def _beat(self, beat: dict) -> dict:
        beat = copy.deepcopy(beat)
        if self.rng.random() < self.p:
            self.n += 1
            el = {"type": "text", "id": f"t_vide_{self.n}", "text": ""}
            beat["do"] = [*beat.get("do", []), {"do": "draw", "el": el}]
        return beat

    def _next(self, request) -> str:
        self.requests.append(request)
        if len(self.requests) == 1:  # the start: header + step 1, right
            return dumps({"header": RAW["header"], "steps": [CLEAN["s1"]]})
        step = self.clean[self.current]
        last = request.messages[-1].content
        first_line = last.split("\n", 1)[0]
        if "seulement dans" in first_line and _PART_BEATS.search(first_line):
            parts = [int(i) for i in _PART_BEATS.findall(first_line)]
            self.asked.append("partielle")
            return dumps({"beats": {str(i): self._beat(step["beats"][i]) for i in parts}})
        self.asked.append("entiere")
        return dumps({"step": {**step, "beats": [self._beat(b) for b in step["beats"]]}})


@dataclass
class Right(ScriptedLLM):
    current: str = ""

    def _next(self, request) -> str:
        self.requests.append(request)
        return dumps({"step": CLEAN[self.current]})


async def _lesson(p: float, seed: int) -> tuple[int, int, int]:
    """(steps written, steps escalated, calls of the main model) for one lesson."""
    main, backup = BeatFaults(p=p, seed=seed), Right()
    llms = {HAIKU.name: limited(main), SONNET.name: limited(backup)}
    g = FilGenerator(HAIKU, SONNET, llm_for=lambda s: llms[s.name], system="SYSTEM")
    session = FilSession(REQUEST, "expose")
    _ = [e async for e in g.start(session)]
    ids = [s["id"] for s in RAW["steps"]]
    for after, nxt in zip(ids, ids[1:], strict=False):
        main.current = backup.current = nxt
        await g.next_step(session, after, [])
    escalated = {r.attempt.split(":", 1)[0] for r in g.records if r.role == "escalade"}
    return len(ids) - 1, len(escalated), len(main.requests) - 1


def bench(p: float, lessons: int, partial: bool, seed: int = 7) -> dict:
    """The share of steps escalated over `lessons` lessons (same seeds before and after)."""
    whole = fil_module.faulty_parts
    # Q6: this bench measures the repairs of faulty beats; its saved lesson never boxes x
    unboxed = fil_module.structure.unboxed
    fil_module.structure.unboxed = lambda *a, **k: []
    # Q9: nor writes « À retenir » at its last step
    retenir = fil_module.rappels.retenir_error
    fil_module.rappels.retenir_error = lambda *a, **k: ""
    if not partial:  # before D3: steps after the first one were asked again whole
        fil_module.faulty_parts = lambda *a, **k: None
    try:
        steps = escalated = calls = 0
        for i in range(lessons):
            s, e, c = asyncio.run(_lesson(p, seed + i))
            steps, escalated, calls = steps + s, escalated + e, calls + c
    finally:
        fil_module.faulty_parts = whole
        fil_module.structure.unboxed = unboxed
        fil_module.rappels.retenir_error = retenir
    return {"etapes": steps, "escalades": escalated, "part": escalated / steps, "appels": calls}


async def test_a_refused_step_after_the_first_asks_its_faulty_beat_only() -> None:
    main, backup = BeatFaults(p=0.0), Right()
    llms = {HAIKU.name: limited(main), SONNET.name: limited(backup)}
    g = FilGenerator(HAIKU, SONNET, llm_for=lambda s: llms[s.name], system="SYSTEM")
    session = FilSession(REQUEST, "expose")
    _ = [e async for e in g.start(session)]
    main.current = backup.current = "s2"
    main.p = 0.5
    draws = iter([0.0, 0.9])  # s2 has 2 beats: the 1st faulty, the 2nd right; then right
    main.rng.random = lambda: next(draws, 0.9)
    step = await g.next_step(session, "s1", [])
    assert step["type"] == "step" and step["step"]["id"] == "s2"
    assert main.asked == ["entiere", "partielle"]
    repair = main.requests[-1].messages[-1].content
    assert "seulement dans les temps `beats[0]`" in repair and '"beats": {"0"' in repair
    attempts = [r.attempt for r in g.records[1:]]
    assert attempts == ["suite", "s2:reprise_1_partielle"]
    assert not backup.requests  # never the fallback
    out = step["step"]
    assert all(a.get("el", {}).get("text") != "" for b in out["beats"] for a in b.get("do", []))


async def test_every_beat_at_fault_asks_the_whole_step() -> None:
    main, backup = BeatFaults(p=1.0), Right()
    llms = {HAIKU.name: limited(main), SONNET.name: limited(backup)}
    g = FilGenerator(HAIKU, SONNET, llm_for=lambda s: llms[s.name], system="SYSTEM")
    session = FilSession(REQUEST, "expose")
    _ = [e async for e in g.start(session)]
    main.current = backup.current = "s2"
    await g.next_step(session, "s1", [])
    assert main.asked == ["entiere"] * 3  # never a « partial » repair of every beat
    assert len(backup.requests) == 1  # then the fallback, as before


def test_the_bench_sends_fewer_steps_to_the_fallback() -> None:
    before = bench(0.26, 12, partial=False)
    after = bench(0.26, 12, partial=True)
    assert before["etapes"] == after["etapes"] == 72
    assert after["part"] < before["part"]


def main() -> int:
    for p in (0.15, 0.26):
        for partial in (False, True):
            r = bench(p, 60, partial)
            what = "temps fautifs" if partial else "étape entière"
            print(f"p={p:.2f} {what:<14} {json.dumps(r)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
