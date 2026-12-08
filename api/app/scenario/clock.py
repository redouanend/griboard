"""Lesson time and animated variables, as the player plays them (S05).

Python twin of web/src/lib/board/timing.ts (rhythm without voice) and vars.ts (clock of the
variables): the value of every variable at any instant of the lesson, with the same rules on
both sides. The cross-check fixtures (fixtures.py -> vars.json) are replayed by Vitest.

Rules (docs/LECTEUR.md):
- a beat lasts len(say) / 15 s, at least 1.5 s; its actions share 85 % of it by weight;
- S11f: the hand writes at most WRITE_CPS characters a second (a formula: 0.6 per character of
  LaTeX): a beat whose writing needs more than its voice lasts longer (`write_floor`);
- `set` gives a value at once; `animate` goes from the current value to `to` in `dur` s
  (`smooth`: smoothstep, `linear`); `clock` runs at `rate` units/s towards the bound (max if
  rate > 0, min if rate < 0) and stops there, `rate: 0` stops it where it is;
- a motion goes on across beats until it ends or until the next action on the same variable.
"""

import re
from dataclasses import dataclass, field

from .models import (
    Animate,
    Beat,
    Clock,
    Draw,
    Erase,
    Highlight,
    Mark,
    Scenario,
    Section,
    SetVar,
    Strike,
)

READING_CPS = 15.0
MIN_BEAT = 1.5
ACTIVE = 0.85
ASK_DUR = 0.8
WRITE_CPS = 14.0  # S11f: characters written per second at most (timing.ts, WRITE_CPS)


def _js_len(text: str) -> int:
    """Length as JavaScript counts it (UTF-16 code units)."""
    return len(text.encode("utf-16-le")) // 2


def beat_duration(say: str, cps: float = READING_CPS) -> float:
    return max(MIN_BEAT, _js_len(re.sub(r"\s+", " ", say).strip()) / cps)


def _text_length(el) -> float:
    if el.type == "text":
        return _js_len(el.text)
    if el.type == "math":
        return _js_len(el.tex) * 0.6
    if el.type == "list":
        return sum(_js_len(s) for s in el.items)
    return 0


def action_weight(act) -> float:
    if isinstance(act, Draw):
        if act.fade:
            return 0.5
        el = act.el
        if el.type in ("text", "math", "list"):
            return max(1.0, _text_length(el) / 24)
        if el.type == "note":
            return 0.8
        if el.type == "axes":
            return 1.5
        if el.type == "group":
            return 1 + 0.25 * len(el.items)
        return 1.0
    if isinstance(act, Erase):
        return 0.4
    if isinstance(act, Highlight):
        return 0.6
    if isinstance(act, Section):
        return max(1.0, _js_len(act.title) / 24)
    if isinstance(act, Strike):
        return 0.5
    if isinstance(act, Mark):  # felt-pen emphasis (S08g): a quick gesture, a tick quicker
        return MARK_WEIGHTS[act.do]
    return 0.0  # point, animate, clock, set


def _written(act) -> float:
    """Characters the hand writes for an action (0: not written letter by letter)."""
    if isinstance(act, Draw) and not act.fade and act.el.type in ("text", "math", "list"):
        return _text_length(act.el)
    if isinstance(act, Section):
        return _js_len(act.title)
    return 0.0


MUTE_MAX_S = 1.5  # S13n: at most this much silent writing per beat (timing.MUTE_MAX in TS)


def with_writing(said: float, floor: float) -> float:
    """S13n: a beat lasts its voice, longer when its writing needs it, never more than
    MUTE_MAX_S of silent writing (the hand writes faster beyond)."""
    return max(said, min(floor, said + MUTE_MAX_S))


def write_floor(actions: list, cps: float = WRITE_CPS) -> float:
    """Shortest beat (s at 1x) in which no text is written faster than `cps` (S11f): each
    action gets ACTIVE * its weight share of the beat."""
    weights = beat_weights(actions)
    total = sum(weights)
    need = 0.0
    for act, w in zip(actions, weights, strict=True):
        chars = _written(act)
        if chars and w > 0:
            need = max(need, chars / cps * total / w)
    return need / ACTIVE


# Weights of the felt-pen marks (web/src/lib/board/timing.ts, markWeights)
MARK_WEIGHTS = {"circle": 0.6, "underline": 0.5, "mark": 0.6, "box": 0.7, "tick": 0.3, "cross": 0.4}


def _figure_of(act) -> str | None:
    """Figure a faded drawing goes in (cahier), else None."""
    if isinstance(act, Draw) and act.fade:
        return getattr(act.el, "in_", None)
    return None


def beat_weights(actions: list) -> list[float]:
    """Weights of the actions of a beat (S08e, cahier): a figure appears at once (one fade);
    the faded drawings that follow one another in the same figure appear together (the
    first one carries the weight; the player gives the others the same time slot)."""
    out = []
    prev = None
    for act in actions:
        fig = _figure_of(act)
        if isinstance(act, Draw) and act.el.type == "figure":
            # its drawings fade in together; once flattened (engines.flatten_figures), the empty
            # frame takes no time and its drawings carry the same weight
            out.append(0.5 if act.el.items else 0.0)
        elif fig is not None and fig == prev:
            out.append(0.0)
        else:
            out.append(action_weight(act))
        prev = fig
    return out


@dataclass
class Segment:
    step: str
    kind: str  # "beat", "ask" or "solution"
    dur: float
    acts: list[tuple[object, float]]  # (action, start in the segment)


def build_lesson(scenario: Scenario) -> list[Segment]:
    out: list[Segment] = []

    def beat(step_id: str, kind: str, b: Beat) -> None:
        dur = with_writing(beat_duration(b.say), write_floor(b.do))
        weights = beat_weights(b.do)
        total = sum(weights)
        t = 0.0
        acts = []
        for act, w in zip(b.do, weights, strict=True):
            acts.append((act, t))
            t += dur * ACTIVE * w / total if total > 0 else 0.0
        out.append(Segment(step_id, kind, dur, acts))

    for step in scenario.steps:
        for b in step.beats:
            beat(step.id, "beat", b)
        if step.question is not None:
            out.append(Segment(step.id, "ask", ASK_DUR, []))
            for b in step.question.solution:
                beat(step.id, "solution", b)
    return out


@dataclass
class Event:
    t: float
    var: str
    kind: str  # "set", "animate", "clock"
    value: float = 0.0  # set
    to: float = 0.0  # animate
    dur: float = 0.0
    ease: str = "smooth"
    rate: float = 0.0  # clock


@dataclass
class Tracks:
    vars: dict[str, tuple[float, float, float]]  # name -> (init, min, max)
    events: list[Event] = field(default_factory=list)
    starts: list[float | None] = field(default_factory=list)  # None: segment not played
    end: float = 0.0


def build_tracks(scenario: Scenario, shown: set[str] = frozenset()) -> Tracks:
    """Events on the lesson time line (seconds at 1x, played segments only)."""
    tracks = Tracks({v.name: (v.init, v.min, v.max) for v in scenario.header.vars})
    t = 0.0
    for seg in build_lesson(scenario):
        if seg.kind == "solution" and seg.step not in shown:
            tracks.starts.append(None)
            continue
        tracks.starts.append(t)
        for act, at in seg.acts:
            if isinstance(act, SetVar):
                tracks.events.append(Event(t + at, act.var, "set", value=act.value))
            elif isinstance(act, Animate):
                tracks.events.append(
                    Event(
                        t + at,
                        act.var,
                        "animate",
                        to=act.to,
                        dur=act.dur,
                        ease=act.ease or "smooth",
                    )
                )
            elif isinstance(act, Clock):
                tracks.events.append(Event(t + at, act.var, "clock", rate=act.rate))
        t += seg.dur
    tracks.end = t
    return tracks


def ease(p: float, kind: str) -> float:
    x = min(1.0, max(0.0, p))
    return x if kind == "linear" else x * x * (3 - 2 * x)


@dataclass
class _Motion:
    kind: str  # "still", "animate", "clock"
    v: float = 0.0
    t0: float = 0.0
    frm: float = 0.0
    to: float = 0.0
    dur: float = 0.0
    ease: str = "smooth"
    rate: float = 0.0
    bound: float = 0.0

    def value(self, t: float) -> float:
        if self.kind == "still":
            return self.v
        if self.kind == "animate":
            if self.dur <= 0 or t >= self.t0 + self.dur:
                return self.to
            return self.frm + (self.to - self.frm) * ease((t - self.t0) / self.dur, self.ease)
        v = self.frm + self.rate * max(0.0, t - self.t0)
        return min(v, self.bound) if self.rate > 0 else max(v, self.bound)


def _apply(m: _Motion, ev: Event, lo: float, hi: float) -> _Motion:
    now = m.value(ev.t)
    if ev.kind == "set":
        return _Motion("still", v=ev.value)
    if ev.kind == "animate":
        return _Motion("animate", t0=ev.t, frm=now, to=ev.to, dur=ev.dur, ease=ev.ease)
    if ev.rate == 0:
        return _Motion("still", v=now)
    return _Motion("clock", t0=ev.t, frm=now, rate=ev.rate, bound=hi if ev.rate > 0 else lo)


def values_at(tracks: Tracks, t: float) -> dict[str, float]:
    """Values of the variables at lesson time `t` (an event at exactly `t` has happened)."""
    cur = {n: _Motion("still", v=init) for n, (init, _, _) in tracks.vars.items()}
    for ev in tracks.events:
        if ev.t > t:
            break
        if ev.var in cur:
            _, lo, hi = tracks.vars[ev.var]
            cur[ev.var] = _apply(cur[ev.var], ev, lo, hi)
    return {n: m.value(t) for n, m in cur.items()}
