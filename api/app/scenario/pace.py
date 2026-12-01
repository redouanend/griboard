"""Lesson length (S08l): estimated from the voice and checked against the targets.

A warning, never an error: the targets of the prompt (PROMPT_SCENARIO.md, section 3) are
4 to 6 minutes for an exercise, 3 to 5 for a notion (thinking time excluded), 6 to 10 steps of
3 to 6 beats, a beat being about 6 to 9 s of voice. The estimate counts the words said (the
solution of a question included, as if it were shown); the mini-steps of a lesson « au fil »
(not in the plan) are left out.
"""

from collections.abc import Sequence

from .models import Beat, Header, Step

WORDS_PER_S = 2.7  # French spoken by the tutor: about 160 words a minute
BEAT_MIN_S = 3.0  # a beat with a very short line still takes time (drawing, pause)
TARGET_MIN = {"exercise": (4.0, 6.0), "exam": (4.0, 6.0), "notion": (3.0, 5.0)}
STEPS = (6, 10)
BEATS = (3, 6)


def _mini(step_id: str) -> bool:
    """A mini-step answering a question of the student (fil.py: q1, q2...)."""
    return step_id[:1] == "q" and step_id[1:].isdigit()


def beat_s(beat: Beat) -> float:
    return max(BEAT_MIN_S, len(beat.say.split()) / WORDS_PER_S)


def step_s(step: Step) -> float:
    """Voice time of a step, its solution included."""
    beats = list(step.beats) + (list(step.question.solution) if step.question else [])
    return sum(beat_s(b) for b in beats)


def lesson_min(header: Header, steps: Sequence[Step]) -> float:
    """Estimated length of the lesson (minutes), steps of the plan only."""
    planned = {p.id for p in header.plan if not _mini(p.id)}
    return sum(step_s(s) for s in steps if s.id in planned) / 60


def pace_warnings(header: Header, steps: Sequence[Step]) -> list[str]:
    """What is out of the targets (empty: all fine)."""
    out: list[str] = []
    lo, hi = TARGET_MIN.get(header.mode, TARGET_MIN["exercise"])
    est = lesson_min(header, steps)
    if not lo <= est <= hi:
        out.append(
            f"lesson ≈ {est:.1f} min of voice (target {lo:g} to {hi:g} min for {header.mode})"
        )
    plan = [p for p in header.plan if not _mini(p.id)]
    planned = sum(p.dur for p in plan) / 60
    if not lo <= planned <= hi:
        out.append(f"plan of {planned:.1f} min (target {lo:g} to {hi:g} min)")
    if not STEPS[0] <= len(plan) <= STEPS[1]:
        out.append(f"{len(plan)} steps in the plan (target {STEPS[0]} to {STEPS[1]})")
    ids = {p.id for p in plan}
    odd = [s.id for s in steps if s.id in ids and not BEATS[0] <= len(s.beats) <= BEATS[1]]
    if odd:
        out.append(f"steps with fewer than {BEATS[0]} or more than {BEATS[1]} beats: {odd}")
    return out
