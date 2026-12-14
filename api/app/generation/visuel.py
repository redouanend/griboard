"""M1: how visual a lesson is, measured by the code (no call).

A lesson is « visual » like the hand-made cone (`cone-cahier`): the water rises **while** the
curve h(t) is drawn, one variable moves both. Measured on a whole scenario ({header, steps}):

- `figures`: the figures drawn;
- `animated_figures`: the figures with a drawing bound to an **animated variable** (one an
  `animate` or a running `clock` changes over time) that binds at least two drawings in the
  lesson (the level and the point of the curve);
- `linked_curves`: the curves bound to an animated variable that also moves a drawing of the
  scene (a drawing that is neither a curve nor placed `on` axes);
- `gestures`: the felt-pen marks and annotations (circle, underline, mark, box, tick, cross,
  annotate);
- `refusals_about`: the refusals and repairs of the checks that concern an animated figure,
  by kind (géométrie, débordement, vars, moteurs, autre);
- `dropped_animated`: the elements bound to a variable left out by the code (`drop.Kept`
  marks them `[animated]`).
Expressions are read by the restricted parser (`expr.names_of`), never evaluated.
"""

from __future__ import annotations

import re
from collections import Counter
from collections.abc import Iterable, Iterator
from dataclasses import asdict, dataclass, field
from typing import Any

from app.scenario import expr

_rx = re.compile  # patterns only
GEOMETRY = frozenset(
    "x y x1 y1 x2 y2 cx cy r rx ry w h dx dy rotate scale domain points fn px py".split()
)
TEXTS = frozenset({"text", "math", "list", "note"})
GESTURES = frozenset({"circle", "underline", "mark", "box", "tick", "cross", "annotate"})
ENGINES = ("table", "tree", "flow", "timeline", "crowd", "icon_array")
ANIMATED_MARK = "[animated]"  # set by drop.Kept.lines() on an element bound to a variable
# M2, M3 (`anime.error`): a declared variable the scene ignores, no curve traced with the
# time, a second variable for a quantity of the time, the time animated backward
SCENE_CHECKS = ("vars_unused", "curve_missing", "time_double", "time_back")
BOARD = "(tableau)"  # the drawings outside any figure (older layouts, not cahier)
KINDS = ("géométrie", "débordement", "vars", "moteurs", "autre")


def _names(value: Any) -> set[str]:
    """The names used by a geometric value (a number, an expression, a list of them)."""
    if isinstance(value, str):
        try:
            return set(expr.names_of(value))
        except Exception:  # noqa: BLE001 - an unreadable expression binds nothing
            return set()
    if isinstance(value, list | tuple):
        out: set[str] = set()
        for v in value:
            out |= _names(v)
        return out
    return set()


def bound_names(el: dict) -> set[str]:
    """The names an element's geometry uses (a curve's own parameter excepted)."""
    out: set[str] = set()
    for key, value in el.items():
        if key in GEOMETRY:
            out |= _names(value)
    if el.get("type") == "curve":
        out.discard(str(el.get("var") or "x"))
    return out


def _actions(step: dict) -> Iterator[dict]:
    beats = list(step.get("beats") or [])
    q = step.get("question")
    if isinstance(q, dict):
        beats += list(q.get("solution") or [])
    for b in beats:
        if isinstance(b, dict):
            for a in b.get("do") or []:
                if isinstance(a, dict):
                    yield a


def _var_deps(header: dict) -> dict[str, set[str]]:
    """Each name of `vars` and `defs` -> the variables it depends on."""
    variables = {v.get("name") for v in header.get("vars") or [] if isinstance(v, dict)}
    out: dict[str, set[str]] = {v: {v} for v in variables if isinstance(v, str)}
    for d in header.get("defs") or []:  # a def uses only earlier names
        if not isinstance(d, dict) or not isinstance(d.get("name"), str):
            continue
        deps: set[str] = set()
        for n in _names(d.get("expr")):
            deps |= out.get(n, set())
        out[d["name"]] = deps
    return out


@dataclass
class Drawing:
    id: str
    type: str
    figure: str
    variables: set[str]
    on: str = ""


def drawings(scenario: dict) -> tuple[list[str], list[Drawing]]:
    """The figures (in order) and every drawing of the lesson with the variables it moves
    with (through `defs` and the groups that hold it)."""
    header = scenario.get("header") or {}
    deps = _var_deps(header)
    figures: list[str] = []
    out: list[Drawing] = []
    where: dict[str, str] = {}  # element id -> its figure

    def visit(el: dict, figure: str, inherited: set[str]) -> None:
        own = set()
        for n in bound_names(el):
            own |= deps.get(n, set())
        moved = inherited | own
        el_id = str(el.get("id") or "")
        if el_id:
            where[el_id] = figure
        if el.get("type") not in TEXTS and el.get("type") != "figure":
            out.append(Drawing(el_id, str(el.get("type")), figure, moved, str(el.get("on") or "")))
        for item in el.get("items") or []:
            if isinstance(item, dict):
                visit(item, figure, moved if el.get("type") == "group" else set())

    for step in scenario.get("steps") or []:
        if not isinstance(step, dict):
            continue
        for act in _actions(step):
            el = act.get("el")
            if act.get("do") != "draw" or not isinstance(el, dict):
                continue
            if el.get("type") == "figure":
                figures.append(str(el.get("id")))
                visit(el, str(el.get("id")), set())
            elif isinstance(el.get("in"), str):
                visit(el, where.get(el["in"], el["in"]), set())
            elif el.get("type") not in TEXTS:  # a drawing on the board itself (zones layout)
                if BOARD not in figures:
                    figures.append(BOARD)
                visit(el, BOARD, set())
    return figures, out


def animated_variables(scenario: dict) -> set[str]:
    """The variables changed over time: an `animate`, or a `clock` that runs."""
    out: set[str] = set()
    for step in scenario.get("steps") or []:
        if not isinstance(step, dict):
            continue
        for act in _actions(step):
            if act.get("do") == "animate" or (act.get("do") == "clock" and act.get("rate")):
                if isinstance(act.get("var"), str):
                    out.add(act["var"])
    return out


@dataclass
class Visual:
    figures: int = 0
    animated_figures: list[str] = field(default_factory=list)
    linked_curves: list[str] = field(default_factory=list)
    gestures: int = 0
    animated_vars: list[str] = field(default_factory=list)
    animated_ids: list[str] = field(default_factory=list)  # drawings moved by them
    refusals_about: int = 0  # refused calls whose errors touch an animated figure
    refusal_kinds: dict[str, int] = field(default_factory=dict)
    refusal_lines: list[str] = field(default_factory=list)
    dropped_animated: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


def measure(scenario: dict) -> Visual:
    """The visual measures of a whole scenario (no refusal: see `with_records`)."""
    figures, drawn = drawings(scenario)
    moving = animated_variables(scenario)
    per_var: Counter[str] = Counter()
    for d in drawn:
        for v in d.variables & moving:
            per_var[v] += 1
    live = {v for v, n in per_var.items() if n >= 2}  # at least two drawings move with it
    animated = [f for f in figures if any(d.figure == f and d.variables & live for d in drawn)]
    scene_vars = {
        v for d in drawn if d.type != "curve" and not d.on and d.type != "axes" for v in d.variables
    }
    linked = [d.id for d in drawn if d.type == "curve" and d.variables & live & scene_vars and d.id]
    gestures = sum(
        1
        for step in scenario.get("steps") or []
        if isinstance(step, dict)
        for act in _actions(step)
        if act.get("do") in GESTURES
    )
    return Visual(
        figures=len(figures),
        animated_figures=animated,
        linked_curves=linked,
        gestures=gestures,
        animated_vars=sorted(live),
        animated_ids=sorted({d.id for d in drawn if d.id and d.variables & moving}),
    )


_MESSAGE = _rx(r"^(?P<type>[a-z_]+) (?P<where>\S+) \[(?P<ids>[^\]]*)\]: (?P<msg>.*)$", re.S)


def kind_of(message: str) -> str:
    """The kind of a validator message (`str(Problem)`): géométrie, débordement, vars,
    moteurs or autre."""
    m = _MESSAGE.match(message)
    kind = m.group("type") if m else ""
    low = message.casefold()
    if kind in ("out_of_board", "zone_overflow") or "out_of_figure" in low or "outside" in low:
        return "débordement"
    if kind == "overlap":
        return "géométrie"
    if kind == "expr" or re.search(r"\bvars?\b|\bdefs?\b|\{\{|unknown name|\bdomain\b", low):
        return "vars"
    if any(re.search(rf"\b{e}\b", low) for e in ENGINES):
        return "moteurs"
    return "autre"


def _ids_of(message: str) -> set[str]:
    m = _MESSAGE.match(message)
    ids = {i.strip().split(".")[0] for i in m.group("ids").split(",")} if m else set()
    return ids | set(re.findall(r"'([a-z][a-z0-9_]{0,31})'", message))


def touches(message: str, ids: set[str], names: set[str]) -> bool:
    """A message about an animated figure: one of its ids or figures, a name of `vars` or
    `defs` quoted, or an expression error."""
    if message.startswith(SCENE_CHECKS):  # M2, M3: the variables of the scene
        return True
    found = _ids_of(message)
    if found & ids or found & names:
        return True
    m = _MESSAGE.match(message)
    return bool(m and m.group("type") == "expr")


def with_records(visual: Visual, scenario: dict, records: Iterable[Any]) -> Visual:
    """The refusals and removals of the checks that concern an animated figure."""
    header = scenario.get("header") or {}
    names = set(_var_deps(header))
    figures, drawn = drawings(scenario)
    animated_figs = set(visual.animated_figures)
    ids = set(visual.animated_ids) | animated_figs
    ids |= {d.id for d in drawn if d.figure in animated_figs and d.id}
    kinds: Counter[str] = Counter()
    lines: list[str] = []
    about = 0
    dropped: list[str] = []
    for r in records:
        for line in getattr(r, "dropped", []) or []:
            if ANIMATED_MARK in line:
                dropped.append(f"{getattr(r, 'step', '') or 'départ'} : {line}")
        if getattr(r, "outcome", "valide") == "valide":
            continue
        hit = [m for m in getattr(r, "error_messages", []) or [] if touches(m, ids, names)]
        if not hit:
            continue
        about += 1
        for m in hit:
            kinds[kind_of(m)] += 1
            lines.append(f"{getattr(r, 'step', '') or 'départ'} · {kind_of(m)} : {m[:300]}")
    visual.refusals_about = about
    visual.refusal_kinds = {k: kinds[k] for k in KINDS if kinds[k]}
    visual.refusal_lines = lines[:20]
    visual.dropped_animated = dropped[:20]
    return visual


def kinds_text(kinds: dict[str, int]) -> str:
    return ", ".join(f"{k} {n}" for k, n in kinds.items()) or "–"
