"""Lesson length (S08l): estimated from the voice and checked against the targets.

A warning, never an error: the targets of the prompt (PROMPT_SCENARIO.md, section 3) are
chosen by the plan from the difficulty (S11d, `header.length`: court 1.5 to 3 min, moyen 3 to
4, long 4 to 6), else by the mode (4 to 6 minutes for an exercise, 3 to 5 for a notion), thinking
time excluded. The estimate counts the words said (the solution of a question included, as if
it were shown); the mini-steps of a lesson « au fil » (not in the plan) are left out.

S11f: the estimate follows the real voice. A beat lasts its words at the speed of the voice
(`mots_par_s` of config/voix.toml, WORDS_PER_S without voice) or the time its writing needs
(clock.write_floor: the hand writes at most 14 characters a second), whichever is longer, plus
the pause after it; a step ends on a longer pause, and each step but the first opens with the
passage through the plan (≈ 3 s) when the lesson has its « Au programme ». The model is
given counts it can follow (`WORDS_LENGTH`: words said for the whole lesson, computed from
these times), not minutes.
"""

from collections.abc import Sequence

from .clock import with_writing, write_floor
from .models import Beat, Draw, Header, Step

WORDS_PER_S = 2.7  # without voice (the old estimate)
REFERENCE_WORDS_PER_S = 3.5  # S11f: speechify-romain, the voice of the default tutor
BEAT_MIN_S = 3.0  # a beat with a very short line still takes time (drawing, pause)
PAUSE_BEAT_S = 0.6  # S11f: pause after a beat (VOIX_PAUSE_S)
PAUSE_STEP_S = 1.2  # S11f: pause at the end of a step (VOIX_PAUSE_ETAPE_S)
# S13g: the passage as on screen (web transitions.ts: 1.7 s to the plan and the tick, the announce
# shown 1 s or said, 1.1 s back): 3.8 s (S11f-S13f: 3 s); S13h: 4.2 s, the announce said
# (≈ 1.4 s of voice instead of 1 s shown)
TRANSITION_S = 4.2  # S11f: passage through the plan (S13h: with the announce said)
WORDS_PER_BEAT = 20  # S11f: what a beat says on average (1 or 2 sentences of 15 to 25 words)
BEATS_PER_STEP = 5
TARGET_MIN = {"exercise": (4.0, 6.0), "exam": (4.0, 6.0), "notion": (3.0, 5.0)}
# S11d: the plan gives its target from the difficulty (header.length)
TARGET_LENGTH = {"court": (1.5, 3.0), "moyen": (3.0, 4.0), "long": (4.0, 6.0)}
STEPS_LENGTH = {"court": (4, 6), "moyen": (5, 8), "long": (7, 10)}
STEPS = (6, 10)
BEATS = (3, 6)  # beats accepted without a warning
BEATS_ASKED = (4, 6)  # S11f: beats asked of the model


def seconds_per_word(words_per_s: float = REFERENCE_WORDS_PER_S) -> float:
    """Lesson time of one word said, pauses and passages included (typical beats and steps)."""
    per_beat = PAUSE_BEAT_S / WORDS_PER_BEAT
    per_step = (PAUSE_STEP_S + TRANSITION_S) / (WORDS_PER_BEAT * BEATS_PER_STEP)
    return 1 / words_per_s + per_beat + per_step


def words_for(minutes: tuple[float, float], words_per_s: float = REFERENCE_WORDS_PER_S):
    """(min, max) words said for a target in minutes, rounded to 10."""
    per = seconds_per_word(words_per_s)
    return tuple(int(round(m * 60 / per / 10) * 10) for m in minutes)


# S11f: words said aimed at, by length (S13h: court ≈ 240-490, moyen 490-650, long 650-970)
WORDS_LENGTH = {k: words_for(v) for k, v in TARGET_LENGTH.items()}
WORDS_MODE = {k: words_for(v) for k, v in TARGET_MIN.items()}


def _mini(step_id: str) -> bool:
    """A mini-step answering a question of the student (fil.py: q1, q2...)."""
    return step_id[:1] == "q" and step_id[1:].isdigit()


def words(beat: Beat) -> int:
    return len(beat.say.split())


def said_beats(step: Step) -> list[Beat]:
    return list(step.beats) + (list(step.question.solution) if step.question else [])


def step_words(step: Step) -> int:
    """Words said in a step, its solution included."""
    return sum(words(b) for b in said_beats(step))


def beat_s(beat: Beat, words_per_s: float = WORDS_PER_S) -> float:
    voice = words(beat) / words_per_s
    return max(BEAT_MIN_S, with_writing(voice, write_floor(list(beat.do))) + PAUSE_BEAT_S)


def step_s(step: Step, words_per_s: float = WORDS_PER_S) -> float:
    """Voice time of a step, its solution included, and its final pause."""
    return sum(beat_s(b, words_per_s) for b in said_beats(step)) + PAUSE_STEP_S


def has_programme(steps: Sequence[Step]) -> bool:
    """The lesson draws an aside list (« Au programme »): the passage through the plan plays."""
    for step in steps:
        for beat in step.beats:
            for act in beat.do:
                el = act.el if isinstance(act, Draw) else None
                if el is not None and el.type == "list" and getattr(el, "aside", False):
                    return True
    return False


def lesson_min(
    header: Header,
    steps: Sequence[Step],
    words_per_s: float = WORDS_PER_S,
    programme: bool | None = None,
) -> float:
    """Estimated length of the lesson (minutes), steps of the plan only, at the speed of the
    voice (WORDS_PER_S without voice). `programme`: the lesson has its « Au programme »
    (S11g2: always au fil, written by the player); None: an aside list drawn by the model."""
    planned = {p.id for p in header.plan if not _mini(p.id)}
    mine = [s for s in steps if s.id in planned]
    total = sum(step_s(s, words_per_s) for s in mine)
    if has_programme(steps) if programme is None else programme:
        total += TRANSITION_S * max(0, len(mine) - 1)
    return total / 60


def lesson_words(header: Header, steps: Sequence[Step]) -> int:
    """Words said in the steps of the plan (solutions included)."""
    planned = {p.id for p in header.plan if not _mini(p.id)}
    return sum(step_words(s) for s in steps if s.id in planned)


def target(header: Header) -> tuple[float, float]:
    """(min, max) minutes of voice aimed at: by the length of the plan, else by the mode."""
    if header.length:
        return TARGET_LENGTH[header.length]
    return TARGET_MIN.get(header.mode, TARGET_MIN["exercise"])


def target_words(header: Header) -> tuple[int, int]:
    """(min, max) words said aimed at (S11f)."""
    if header.length:
        return WORDS_LENGTH[header.length]
    return WORDS_MODE.get(header.mode, WORDS_MODE["exercise"])


def step_words_aimed(header: Header, steps: Sequence[Step], step_id: str) -> int:
    """Words a step of the plan should say (S11f): its share of what is left of the target
    (middle of the range), between 50 and 160."""
    plan = [p.id for p in header.plan if not _mini(p.id)]
    done = {s.id for s in steps}
    left = [p for p in plan if p not in done or p == step_id] or [step_id]
    lo, hi = target_words(header)
    said = sum(step_words(s) for s in steps if s.id in plan and s.id != step_id)
    share = ((lo + hi) / 2 - said) / len(left)
    return int(round(min(160, max(50, share)) / 5) * 5)


def target_label(header: Header) -> str:
    return header.length or header.mode


def pace_warnings(
    header: Header, steps: Sequence[Step], words_per_s: float = WORDS_PER_S
) -> list[str]:
    """What is out of the targets (empty: all fine)."""
    out: list[str] = []
    lo, hi = target(header)
    est = lesson_min(header, steps, words_per_s)
    if not lo <= est <= hi:
        out.append(
            f"lesson ≈ {est:.1f} min of voice (target {lo:g} to {hi:g} min for"
            f" {target_label(header)})"
        )
    plan = [p for p in header.plan if not _mini(p.id)]
    planned = sum(p.dur for p in plan) / 60
    if not lo <= planned <= hi:
        out.append(f"plan of {planned:.1f} min (target {lo:g} to {hi:g} min)")
    smin, smax = STEPS_LENGTH.get(header.length or "", STEPS)
    if not smin <= len(plan) <= smax:
        out.append(f"{len(plan)} steps in the plan (target {smin} to {smax})")
    ids = {p.id for p in plan}
    first = plan[0].id if plan else None  # Q3: the first step may have 2 beats (the prompt)
    odd = [
        s.id
        for s in steps
        if s.id in ids and not BEATS[0] - (s.id == first) <= len(s.beats) <= BEATS[1]
    ]
    if odd:
        out.append(
            f"steps with fewer than {BEATS[0]} (2 for the first) or more than {BEATS[1]}"
            f" beats: {odd}"
        )
    return out
