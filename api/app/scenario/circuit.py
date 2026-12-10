"""D1: an electric circuit drawn with the library's symbols is a real circuit.

In a figure holding a dipole of the library (a resistor, a lamp, a source…: a `use` of a
symbol with two terminals) and at least one wire (a `line` or `lib:fil_elec`):
- each terminal of a dipole touches a wire end, a terminal of another symbol or a wire (a
  junction): a dipole « floating » next to the wire is refused (`circuit`);
- a wire that runs straight under a dipole, through both its terminals, is cut at them
  (fixed: the line stops at the first terminal, a new line starts at the second);
- a voltage arrow (`lib:fleche_tension`) lies next to a dipole and parallel to it;
- a current arrow (`lib:fleche_courant`) lies on a wire.
Only the steps in scope are checked (and fixed); the wires of earlier steps count.
"""

import math
from dataclasses import dataclass

from app.scenario.models import Draw, Group, Line
from app.scenario.report import Fix, Problem

TOUCH = 8.0  # px: a terminal this close to a wire end or another terminal is connected
ON_WIRE = 6.0  # px: a point this close to a wire is on it
ARROW_NEAR = 70.0  # px: a voltage arrow at most this far from its dipole
PARALLEL_DEG = 15.0
# symbols that are not dipoles (wires, nodes, arrows, meters' needles…)
NOT_DIPOLES = {
    "fil_elec",
    "noeud_elec",
    "croisement_fils",
    "borne_elec",
    "masse_elec",
    "terre_elec",
    "rail_vcc",
    "fleche_tension",
    "fleche_courant",
    "cable_blinde",
    "conducteurs_multiples",
}
TERMINALS = (("a", "b"), ("plus", "moins"))

Point = tuple[float, float]
Segment = tuple[Point, Point]


@dataclass
class _Wire:
    id: str
    seg: Segment
    line: Line | None  # a plain line (can be cut), None for a `fil_elec`
    step: int
    beat: int
    action: int


@dataclass
class _Part:
    id: str
    symbol: str
    anchors: dict[str, Point]
    step: int
    beat: int


def _dist(p: Point, q: Point) -> float:
    return math.hypot(p[0] - q[0], p[1] - q[1])


def _to_segment(p: Point, seg: Segment) -> tuple[float, float]:
    """(distance from p to the segment, position of its projection along it in [0, 1])."""
    (x1, y1), (x2, y2) = seg
    dx, dy = x2 - x1, y2 - y1
    n2 = dx * dx + dy * dy
    if n2 == 0:
        return _dist(p, seg[0]), 0.0
    t = max(0.0, min(1.0, ((p[0] - x1) * dx + (p[1] - y1) * dy) / n2))
    return _dist(p, (x1 + t * dx, y1 + t * dy)), t


def _angle(seg: Segment) -> float:
    (x1, y1), (x2, y2) = seg
    return math.degrees(math.atan2(y2 - y1, x2 - x1)) % 180


def _parallel(a: Segment, b: Segment) -> bool:
    d = abs(_angle(a) - _angle(b))
    return min(d, 180 - d) <= PARALLEL_DEG


def terminals(part: _Part) -> tuple[Point, Point] | None:
    for one, two in TERMINALS:
        if one in part.anchors and two in part.anchors:
            return part.anchors[one], part.anchors[two]
    return None


def _figures(scenario):
    """{figure (`in`, None for the board): (wires, parts)} of every drawn element (a
    line given by an expression, animated, is not a wire)."""
    out: dict[str | None, tuple[list[_Wire], list[_Part]]] = {}
    for si, step in enumerate(scenario.steps):
        beats = list(step.beats) + (list(step.question.solution) if step.question else [])
        for bi, beat in enumerate(beats):
            for ai, action in enumerate(beat.do):
                if not isinstance(action, Draw):
                    continue
                el = action.el
                fig = getattr(el, "in_", None)
                wires, parts = out.setdefault(fig, ([], []))
                if isinstance(el, Line):
                    ends = [_num(v) for v in (el.x1, el.y1, el.x2, el.y2)]
                    if None in ends:  # an animated line (an expression): not a wire
                        continue
                    seg = ((ends[0], ends[1]), (ends[2], ends[3]))
                    wires.append(_Wire(el.id, seg, el, si, bi, ai))
                elif isinstance(el, Group) and el.sym:
                    anchors = {}
                    for k, v in el.anchors.items():
                        x, y = _num(v[0]), _num(v[1])
                        if x is not None and y is not None:  # an animated anchor: left out
                            anchors[k] = (x, y)
                    if el.sym == "fil_elec" and "a" in anchors and "b" in anchors:
                        wires.append(_Wire(el.id, (anchors["a"], anchors["b"]), None, si, bi, ai))
                    else:
                        parts.append(_Part(el.id, el.sym, anchors, si, bi))
    return out


def _num(value) -> float | None:
    if isinstance(value, int | float):
        return float(value)
    try:
        return float(str(value))
    except ValueError:
        return None


def _beat_name(scenario, si: int, bi: int) -> str:
    n = len(scenario.steps[si].beats)
    return f"beats[{bi}]" if bi < n else f"solution[{bi - n}]"


def _new_id(base: str, taken: set[str]) -> str:
    k = 2
    while f"{base}_{k}" in taken:
        k += 1
    taken.add(f"{base}_{k}")
    return f"{base}_{k}"


def _all_ids(scenario) -> set[str]:
    ids: set[str] = set()
    for step in scenario.steps:
        beats = list(step.beats) + (list(step.question.solution) if step.question else [])
        for beat in beats:
            for action in beat.do:
                el = getattr(action, "el", None)
                if el is not None and getattr(el, "id", None):
                    ids.add(el.id)
    return ids


def _cut(scenario, wire: _Wire, ends: tuple[Point, Point], taken: set[str]) -> str:
    """The line `wire` stopped at the first terminal, a new line from the second one."""
    assert wire.line is not None
    start, stop = wire.seg
    first, second = sorted(ends, key=lambda p: _dist(p, start))
    line = wire.line
    rest = line.model_copy(
        update={"id": _new_id(line.id, taken), "x1": second[0], "y1": second[1]}, deep=True
    )
    rest.x2, rest.y2 = stop
    line.x2, line.y2 = first
    step = scenario.steps[wire.step]
    beats = list(step.beats) + (list(step.question.solution) if step.question else [])
    beat = beats[wire.beat]
    action = beat.do[wire.action]
    beat.do.insert(wire.action + 1, action.model_copy(update={"el": rest}, deep=True))
    return rest.id


def circuit_problems(scenario, scope: int, fix: bool) -> tuple[list[Fix], list[Problem]]:
    fixes: list[Fix] = []
    problems: list[Problem] = []
    taken: set[str] | None = None
    changed = True
    while changed:  # a cut changes the wires: checked again
        changed = False
        for wires, parts in _figures(scenario).values():
            dipoles = [
                (p, terminals(p)) for p in parts if p.symbol not in NOT_DIPOLES and terminals(p)
            ]
            if not dipoles or not wires:
                continue
            for part, ends in dipoles:
                if part.step < scope:
                    continue
                under = [
                    w
                    for w in wires
                    if all(_to_segment(e, w.seg)[0] <= ON_WIRE for e in ends)
                    and 0 < _to_segment(ends[0], w.seg)[1] < 1
                    and 0 < _to_segment(ends[1], w.seg)[1] < 1
                ]
                if under:
                    wire = under[0]
                    if fix and wire.line is not None and wire.step >= scope:
                        taken = taken if taken is not None else _all_ids(scenario)
                        new = _cut(scenario, wire, ends, taken)
                        step_id = scenario.steps[wire.step].id
                        msg = f"wire cut at the terminals of {part.id} (new line {new})"
                        fixes.append(Fix(step_id, wire.id, msg))
                        changed = True
                        break
                    problems.append(_floating(scenario, part, wire.id, "runs under"))
                    continue
                others = [
                    pt
                    for q in parts
                    if q.id != part.id and q.symbol not in ("fleche_tension", "fleche_courant")
                    for name, pt in q.anchors.items()
                    if name != "label"
                ]
                for end in ends:
                    near_end = any(_dist(end, w.seg[0]) <= TOUCH for w in wires) or any(
                        _dist(end, w.seg[1]) <= TOUCH for w in wires
                    )
                    on = any(_to_segment(end, w.seg)[0] <= ON_WIRE for w in wires)
                    if not (near_end or on or any(_dist(end, pt) <= TOUCH for pt in others)):
                        problems.append(_floating(scenario, part, "", "is not joined"))
                        break
            if changed:
                break
            problems += _arrows(scenario, scope, wires, parts, dipoles)
    return fixes, problems


def _floating(scenario, part: _Part, wire: str, how: str) -> Problem:
    msg = (
        f"dipole '{part.id}' ({part.symbol}) {how} the wire {wire}".strip()
        + ": a dipole cuts the wire, both its terminals joined to the circuit"
    )
    suggest = (
        f"place '{part.id}' on the wire and draw the wire up to '{part.id}.a' and from "
        f"'{part.id}.b' (lines with from/to on its anchors), never across it"
    )
    ids = (part.id,) + ((wire,) if wire else ())
    step = scenario.steps[part.step]
    return Problem(
        "circuit", step.id, _beat_name(scenario, part.step, part.beat), ids, msg, suggest
    )


def _arrows(scenario, scope: int, wires, parts, dipoles) -> list[Problem]:
    out: list[Problem] = []
    for part in parts:
        if part.step < scope:
            continue
        step = scenario.steps[part.step]
        beat = _beat_name(scenario, part.step, part.beat)
        if part.symbol == "fleche_tension" and {"queue", "pointe"} <= part.anchors.keys():
            arrow = (part.anchors["queue"], part.anchors["pointe"])
            mid = ((arrow[0][0] + arrow[1][0]) / 2, (arrow[0][1] + arrow[1][1]) / 2)
            ok = any(
                _parallel(arrow, ends) and _to_segment(mid, ends)[0] <= ARROW_NEAR
                for _, ends in dipoles
            )
            if not ok:
                out.append(
                    Problem(
                        "circuit",
                        step.id,
                        beat,
                        (part.id,),
                        f"voltage arrow '{part.id}' is not next to a dipole, parallel to it",
                        "put the voltage arrow beside its dipole (30 to 50 px away), same "
                        "direction as the dipole",
                    )
                )
        if part.symbol == "fleche_courant" and "c" in part.anchors:
            if not any(_to_segment(part.anchors["c"], w.seg)[0] <= ON_WIRE for w in wires):
                out.append(
                    Problem(
                        "circuit",
                        step.id,
                        beat,
                        (part.id,),
                        f"current arrow '{part.id}' is not on a wire",
                        "put the current arrow on a wire (its center on the line), rotated "
                        "along it",
                    )
                )
    return out
