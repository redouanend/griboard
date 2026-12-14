"""Replay of a scenario, step by step and beat by beat, into frames to check.

A frame is a moment of the lesson: the board shown, the elements visible on it in drawing
order, and samples of the variables (one sample when nothing moves; start, end and
intermediate points when a variable is animated or runs on a clock). Each beat gives a frame
before every erase and one at its end; actions of a beat run in order, motions of a beat
are sampled over the whole beat (prudent).

Conventions (shared with the player, S04):
- `animate` moves a variable from its current value to `to`; afterwards it equals `to`;
- `clock` runs a variable towards its bound (max if rate > 0, min if rate < 0); since beat
  durations are only known once spoken, afterwards the variable may hold any value between
  its start and that bound, until `set` or `animate` gives it a value again (`rate: 0`
  stops the clock where it is: still any value of that range);
- a question shows its "À toi" box (`ask:<step id>`) after the step's beats, then its
  solution; the box goes away at the end of the step, the solution's elements stay;
- the solution's elements are always replayed, so the space they take is kept even when the
  solution is not shown (one layout for both paths);
- a highlight band lasts until the end of its step (question and solution included), or
  until its element is erased: the next step starts without it;
- cahier layout: a `section` action writes its title as a text element
  `section:<step id>:<k>` (k: its rank in the step); erasing a figure erases everything
  drawn in it; `strike` changes nothing on the frames (the stroke stays inside the text).

Lesson « au fil » (S08k2, `played`): the layout follows what was really played. The solution
of a step in `Played.hidden` (not shown) goes away at the end of its step like the box (it was
never drawn: it takes no place, see validate._place_cahier), and the place of an erased "À toi"
box is used again by the next block when nothing was written under it.
"""

from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field

from .expr import ExprError, evaluate
from .layout import SECTION_SIZE
from .models import (
    Animate,
    Beat,
    Clock,
    Draw,
    Erase,
    Header,
    Highlight,
    Scenario,
    Section,
    SetVar,
    Text,
)

SAMPLES = 13  # samples of a motion: start, end and 11 intermediate points


@dataclass(frozen=True)
class Played:
    """What was really played of a lesson « au fil »: steps whose solution was not shown."""

    hidden: frozenset[str] = frozenset()


_PLAYED: ContextVar[Played | None] = ContextVar("played", default=None)


def played() -> Played | None:
    """The lesson « au fil » being laid out (None: a whole scenario, laid out as always)."""
    return _PLAYED.get()


@contextmanager
def playing(state: Played | None) -> Iterator[None]:
    """Validate and lay out inside this block as a lesson « au fil » (`state`)."""
    token = _PLAYED.set(state)
    try:
        yield
    finally:
        _PLAYED.reset(token)


@dataclass(frozen=True)
class Frame:
    step: int  # index in scenario.steps
    beat: str  # "beats[i]", "question" or "solution[i]"
    board: int  # board index (0 = first board)
    visible: tuple[str, ...]  # element ids in drawing order (ask boxes: "ask:<step>")
    envs: tuple[tuple[tuple[str, float], ...], ...]  # variable samples (vars and defs)
    highlights: tuple[str, ...] = ()  # highlighted ids ("<engine>.<part>" for a part)


@dataclass
class Drawn:
    """An element (or a question box) as the timeline met it."""

    id: str
    el: object  # pydantic element, or the Question for an ask box
    step: int
    beat: str
    board: int
    order: int  # global drawing order
    before: tuple[str, ...]  # elements visible on the board when it was drawn
    # values of the variables when it was drawn (None: moving or in a range)
    values: dict[str, float | None] = field(default_factory=dict)


@dataclass
class ExprIssue:
    step: int
    beat: str
    name: str
    msg: str


@dataclass
class _Var:
    lo: float  # current value, or range of possible values
    hi: float
    target: float | None = None  # motion of the current beat: from (lo..hi) to target
    dur: float = 0.0  # duration of that motion in seconds


@dataclass
class Timeline:
    frames: list[Frame] = field(default_factory=list)
    drawn: dict[str, Drawn] = field(default_factory=dict)
    issues: list[ExprIssue] = field(default_factory=list)
    sections: dict[str, str] = field(default_factory=dict)  # section text id -> step id
    blank_sections: set[str] = field(default_factory=set)  # X1: sections opening a blank zone


def section_id(step_id: str, k: int) -> str:
    return f"section:{step_id}:{k}"


def section_text(el_id: str, title: str, bold: bool = True) -> Text:
    """The text element a section title is written as (cahier layout; bold by default)."""
    return Text.model_construct(
        type="text", id=el_id, text=title, at=None, size=SECTION_SIZE, checks=[], bold=bold
    )


def header_env(header: Header, values: dict[str, float]) -> dict[str, float]:
    """Variables given, plus the constants and the defs computed from them."""
    env = {c.name: c.value for c in header.consts}
    env.update(values)
    for d in header.defs:
        env[d.name] = evaluate(d.expr, env)
    return env


def header_env_partial(header: Header, values: dict[str, float]) -> dict[str, float]:
    """M3: like `header_env`, a def that does not evaluate there left out instead of raising
    (an expression that uses it then reports its own `expr` error where it is drawn)."""
    env = {c.name: c.value for c in header.consts}
    env.update(values)
    for d in header.defs:
        try:
            env[d.name] = evaluate(d.expr, env)
        except ExprError:
            continue
    return env


class _Replay:
    def __init__(self, scenario: Scenario):
        self.s = scenario
        self.header = scenario.header
        self.vars = {v.name: _Var(v.init, v.init) for v in self.header.vars}
        self.bounds = {v.name: (v.min, v.max) for v in self.header.vars}
        self.out = Timeline()
        self.boards: list[str] = []
        self.visible: list[str] = []
        self.highlights: list[str] = []
        self.order = 0
        self.step = 0
        self.beat = ""
        self.dirty = False

    def run(self) -> Timeline:
        fil = played()
        hidden = fil.hidden if fil else frozenset()
        for i, step in enumerate(self.s.steps):
            self.step = i
            if step.board is not None:
                self.boards.append(step.board.id)
                self.visible = []
            for b, beat in enumerate(step.beats):
                self.play(f"beats[{b}]", beat)
            if step.question is not None:
                ask = f"ask:{step.id}"
                self.beat = "question"
                self.add(ask, step.question)
                self.frame()
                before = list(self.visible)
                for b, beat in enumerate(step.question.solution):
                    self.play(f"solution[{b}]", beat)
                if step.id in hidden:  # never played: the board is as before the solution
                    self.visible = before
                self.visible.remove(ask)
            self.highlights = []  # a band goes away at the end of its step
        return self.out

    def add(self, el_id: str, el) -> None:
        board = len(self.boards) - 1
        before = tuple(self.visible)
        values = {
            n: v.lo if v.lo == v.hi and v.target is None else None for n, v in self.vars.items()
        }
        self.out.drawn[el_id] = Drawn(
            el_id, el, self.step, self.beat, board, self.order, before, values
        )
        self.order += 1
        self.visible.append(el_id)
        self.dirty = True

    def play(self, label: str, beat: Beat) -> None:
        self.beat = label
        for act in beat.do:
            if isinstance(act, Draw):
                self.add(act.el.id, act.el)
            elif isinstance(act, Section):
                step_id = self.s.steps[self.step].id
                k = sum(1 for v in self.out.sections.values() if v == step_id)
                sid = section_id(step_id, k)
                self.out.sections[sid] = step_id
                if getattr(act, "blank", False):
                    self.out.blank_sections.add(sid)
                self.add(sid, section_text(sid, act.title, act.bold))
            elif isinstance(act, Erase):
                if self.dirty:
                    self.frame()
                gone = set(act.ids)
                gone |= {  # a figure goes with everything drawn in it
                    v for v in self.visible if getattr(self.out.drawn[v].el, "in_", None) in gone
                }
                self.visible = [v for v in self.visible if v not in gone]
                self.highlights = [
                    h for h in self.highlights if h not in gone and h.split(".")[0] not in gone
                ]
            elif isinstance(act, Highlight):
                if act.id not in self.highlights:
                    self.highlights.append(act.id)
                    self.dirty = True
            elif isinstance(act, SetVar):
                self.vars[act.var] = _Var(act.value, act.value)
            elif isinstance(act, Animate):
                var = self.vars[act.var]
                self.vars[act.var] = _Var(var.lo, var.hi, act.to, act.dur)
            elif isinstance(act, Clock):
                var = self.vars[act.var]
                lo, hi = self.bounds[act.var]
                if act.rate == 0:
                    self.vars[act.var] = _Var(var.lo, var.hi)
                else:
                    bound = hi if act.rate > 0 else lo
                    start = var.hi if act.rate > 0 else var.lo
                    self.vars[act.var] = _Var(
                        var.lo, var.hi, bound, abs(bound - start) / abs(act.rate)
                    )
        self.frame()
        for name, var in self.vars.items():  # end of the beat: motions are over
            if var.target is not None:
                if name in self._clocked(beat):
                    self.vars[name] = _Var(min(var.lo, var.target), max(var.hi, var.target))
                else:
                    self.vars[name] = _Var(var.target, var.target)

    @staticmethod
    def _clocked(beat: Beat) -> set[str]:
        last: dict[str, str] = {}
        for act in beat.do:
            if isinstance(act, Animate | SetVar | Clock):
                last[act.var] = act.do
        return {n for n, d in last.items() if d == "clock"}

    def samples(self) -> list[dict[str, float]]:
        moving = {n: v for n, v in self.vars.items() if v.target is not None or v.lo != v.hi}
        if not moving:
            return [{n: v.lo for n, v in self.vars.items()}]
        total = max([v.dur for v in moving.values()] + [1.0])
        out = []
        for k in range(SAMPLES):
            tau = total * k / (SAMPLES - 1)
            values = {}
            for n, v in self.vars.items():
                if v.target is not None:
                    p = 1.0 if v.dur == 0 else min(1.0, tau / v.dur)
                    start = v.lo + (v.hi - v.lo) * k / (SAMPLES - 1)
                    values[n] = start + (v.target - start) * p
                else:
                    values[n] = v.lo + (v.hi - v.lo) * k / (SAMPLES - 1)
            out.append(values)
        return out

    def frame(self) -> None:
        self.dirty = False
        envs = []
        for values in self.samples():
            try:
                env = header_env(self.header, values)
            except ExprError as err:
                self.out.issues.append(ExprIssue(self.step, self.beat, "header.defs", str(err)))
                continue
            envs.append(tuple(sorted(env.items())))
        envs = tuple(dict.fromkeys(envs))  # drop repeated samples, keep order
        if not envs:
            return
        self.out.frames.append(
            Frame(
                self.step,
                self.beat,
                len(self.boards) - 1,
                tuple(self.visible),
                envs,
                tuple(self.highlights),
            )
        )


def replay(scenario: Scenario) -> Timeline:
    """Frames of a (structurally valid) scenario."""
    return _Replay(scenario).run()
