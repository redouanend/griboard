"""R5 (essai du 10/12, point 46): a step refused only for its layout is kept without the
elements at fault, never a failed lesson.

The code repairs what it can first (`validate.py`: labels moved, figures grown, overlaps of
drawings declared). When a step is still refused only for placement errors (`overlap`,
`out_of_figure`...) or for a structure error (`schema`) that touches one element of a figure,
those elements are left out of the step: a drawing, a label of a drawing, a figure item, or
the whole figure when leaving its elements out is not enough. What is said and the texts of
the text column stay (never left out: a text block, a formula, the question). Each element
left out is told (`dropped`): journal of the lesson and `/cout`.
"""

import copy
import re
from dataclasses import dataclass, field
from typing import Any

from .models import Header, Step
from .report import Problem
from .slips import REF_KEYS
from .validate import Report, validate_step

# placement errors: the step is right, its drawings do not find their place
PLACEMENT = frozenset(
    {"overlap", "out_of_figure", "out_of_board", "reserved", "zone_overflow", "column", "mark"}
)
TEXT_TYPES = ("text", "math", "list")
ROUNDS = 6
ELEMENTS_MAX = 6  # more elements of a figure at fault: the figure goes
_PATH_ID = r"\{([a-z][a-z0-9_]{0,31})\}"


@dataclass
class Kept:
    """A step kept without some of its elements."""

    report: Report
    dropped: list[str] = field(default_factory=list)  # ids left out, in order
    figures: list[str] = field(default_factory=list)  # whole figures left out
    reasons: list[Problem] = field(default_factory=list)  # the errors that made them go

    def lines(self) -> list[str]:
        """One line per element left out, for the journal."""
        out = [f"figure {f!r} left out" for f in self.figures]
        out += [f"{i!r} left out" for i in self.dropped if i not in self.figures]
        return out


# --- the elements of a raw step ---------------------------------------------------------


@dataclass
class _Def:
    el: dict
    parent: str | None  # the figure or group holding it (items), else None
    container: list
    action: dict | None  # the `draw` action that writes it (None for an item)


def _actions(step: dict) -> list[list]:
    """The lists of actions of a step (its beats and the beats of its solution)."""
    beats = list(step.get("beats") or [])
    question = step.get("question")
    if isinstance(question, dict):
        beats += list(question.get("solution") or [])
    return [b["do"] for b in beats if isinstance(b, dict) and isinstance(b.get("do"), list)]


def _items(el: dict, parent: str, out: dict[str, _Def]) -> None:
    items = el.get("items")
    if el.get("type") not in ("figure", "group") or not isinstance(items, list):
        return
    for item in items:
        if isinstance(item, dict) and isinstance(item.get("id"), str):
            out.setdefault(item["id"], _Def(item, parent, items, None))
            _items(item, item["id"], out)


def definitions(step: dict) -> dict[str, _Def]:
    """Element id -> its definition in the raw step."""
    out: dict[str, _Def] = {}
    for acts in _actions(step):
        for act in acts:
            el = act.get("el") if isinstance(act, dict) else None
            if act.get("do") == "draw" and isinstance(el, dict) and isinstance(el.get("id"), str):
                out.setdefault(el["id"], _Def(el, None, acts, act))
                _items(el, el["id"], out)
    return out


def _base(ref: Any) -> str:
    return ref.split(".", 1)[0] if isinstance(ref, str) else ""


def figure_of(defs: dict[str, _Def], el_id: str, seen: frozenset = frozenset()) -> str | None:
    """The figure an element is drawn in (an item, `in`, or a label near a drawing of it)."""
    d = defs.get(el_id)
    if d is None or el_id in seen:
        return None
    seen = seen | {el_id}
    if d.el.get("type") == "figure":
        return el_id
    if d.parent is not None:
        return figure_of(defs, d.parent, seen)
    if isinstance(d.el.get("in"), str):
        return figure_of(defs, d.el["in"], seen) or None
    at = d.el.get("at")
    if isinstance(at, dict) and isinstance(at.get("near"), str):
        return figure_of(defs, _base(at["near"]), seen)
    return None


def droppable(defs: dict[str, _Def], el_id: str) -> bool:
    """An element the code may leave out: a drawing, a figure, or a label (a text placed near
    an element or on a point); never a text of the text column or of a zone."""
    d = defs.get(el_id)
    if d is None:
        return False
    el = d.el
    if el.get("type") in TEXT_TYPES:
        at = el.get("at")
        return isinstance(at, dict) and ("near" in at or "center" in at)
    return el.get("type") != "note"


# --- which elements are at fault --------------------------------------------------------


def _schema_target(defs: dict[str, _Def], problem: Problem, step_id: str) -> str | None:
    """The element of a figure a structure error is about (the last one named in its path)."""
    path = problem.msg.split(": ", 1)[0]
    for el_id in reversed(re.findall(_PATH_ID, path)):
        if el_id == step_id:
            continue
        if el_id in defs and droppable(defs, el_id) and figure_of(defs, el_id) is not None:
            return el_id
        return None  # the innermost element named is not a figure element
    return None


def targets(step: dict, errors: list[Problem]) -> list[str] | None:
    """The elements to leave out for `errors`; None when one error is not of that kind (an
    error of content, or a placement error of a text of the column)."""
    defs = definitions(step)
    sid = step.get("id") if isinstance(step.get("id"), str) else ""
    out: list[str] = []
    for problem in errors:
        if problem.type == "schema":
            got = _schema_target(defs, problem, sid)
            if got is None:
                return None
            out.append(got)
            continue
        if problem.type not in PLACEMENT:
            return None
        ids = [i for i in problem.ids if droppable(defs, i)]
        if not ids:
            return None
        # the label rather than the drawing, else the one drawn last
        order = list(defs)
        labels = [i for i in ids if defs[i].el.get("type") in TEXT_TYPES]
        pick = labels or ids
        out.append(max(pick, key=order.index))
    return list(dict.fromkeys(out))


# --- leaving elements out ---------------------------------------------------------------


def _refs(node: Any) -> list[str]:
    """The element ids an action or an element refers to (not its own id)."""
    out: list[str] = []
    if isinstance(node, dict):
        for key, v in node.items():
            if key == "id" and isinstance(node.get("type"), str):
                continue
            if key in REF_KEYS and isinstance(v, str):
                out.append(_base(v))
            elif key in REF_KEYS and isinstance(v, list):
                out += [_base(x) for x in v if isinstance(x, str)]
            elif key == "at" and isinstance(v, dict) and isinstance(v.get("near"), str):
                out.append(_base(v["near"]))
            elif key in ("points_to",) and isinstance(v, str):
                out.append(v)
            elif key not in ("items", "el"):
                out += _refs(v)
    elif isinstance(node, list):
        for v in node:
            out += _refs(v)
    return out


def _closure(defs: dict[str, _Def], ids: set[str]) -> set[str]:
    """`ids` and every element that hangs on them (items, labels near them, lines from them)."""
    gone = set(ids)
    changed = True
    while changed:
        changed = False
        for el_id, d in defs.items():
            if el_id in gone:
                continue
            hangs = d.parent in gone or any(r in gone for r in _refs(d.el))
            if d.el.get("type") == "figure":  # a figure only refers to its text (`with`)
                hangs = False
            if hangs:
                gone.add(el_id)
                changed = True
    return gone


def leave_out(step: dict, ids: set[str]) -> list[str]:
    """Leave `ids` out of the raw step (in place) with what hangs on them; the ids left out.
    Gestures towards them go too (or lose them, for a list of ids)."""
    defs = definitions(step)
    gone = _closure(defs, {i for i in ids if i in defs})
    for el_id in gone:
        d = defs[el_id]
        if d.action is not None:
            d.container[:] = [a for a in d.container if a is not d.action]
        else:
            d.container[:] = [x for x in d.container if x is not d.el]
    for acts in _actions(step):
        keep = []
        for act in acts:
            if not isinstance(act, dict) or act.get("do") == "draw":
                if isinstance(act, dict) and isinstance(act.get("el"), dict):
                    el = act["el"]
                    if el.get("type") == "figure" and _base(el.get("with")) in gone:
                        el.pop("with", None)
                keep.append(act)
                continue
            if isinstance(act.get("ids"), list):
                act["ids"] = [x for x in act["ids"] if _base(x) not in gone]
                if not act["ids"]:
                    continue
            if any(r in gone for r in _refs(act)):
                continue
            keep.append(act)
        acts[:] = keep
    overlaps = step.get("overlaps")
    if isinstance(overlaps, list):
        step["overlaps"] = [
            o
            for o in overlaps
            if not (isinstance(o, dict) and any(_base(x) in gone for x in o.get("ids") or []))
        ]
    question = step.get("question")
    if isinstance(question, dict):
        at = question.get("at")
        if isinstance(at, dict) and _base(at.get("near")) in gone:
            question.pop("at", None)
    # a group or a figure emptied by the removal goes too (a group needs one item)
    empty = [
        i
        for i, d in definitions(step).items()
        if d.el.get("type") == "group" and not d.el.get("items")
    ]
    order = [i for i in defs if i in gone]
    if empty:
        order += leave_out(step, set(empty))
    return order


# --- the last resort --------------------------------------------------------------------


def _dump(step: Step) -> dict:
    return step.model_dump(mode="json", by_alias=True, exclude_none=True)


def keep_without(
    raw: Any,
    header: Header,
    previous: list[Step],
    report: Report,
    *,
    figures: bool = True,
    max_elements: int | None = None,
) -> Kept | None:
    """The step of `report` (refused) kept without the elements at fault, validated again;
    None when an error is not a placement error (or a structure error of a figure element),
    or when the step is still refused. `figures`: a whole figure may go when its elements
    are not enough; `max_elements`: at most so many elements left out (figures excepted)."""
    if report.ok or not isinstance(raw, dict):
        return None
    # geometry: the step as the code fixed it (the ids of the errors are its ids)
    step = _dump(report.step) if report.step is not None else copy.deepcopy(raw)
    dropped: list[str] = []
    whole: list[str] = []
    reasons: list[Problem] = []
    errors = list(report.errors)
    for _ in range(ROUNDS):
        aim = targets(step, errors)
        if not aim:
            return None
        reasons += [e for e in errors if e not in reasons]
        defs = definitions(step)
        tried = copy.deepcopy(step)
        gone = leave_out(tried, set(aim))
        again = validate_step(tried, header, previous)
        stuck = not again.ok and (
            targets(tried, again.errors) is None or len(dropped) + len(gone) > ELEMENTS_MAX
        )
        if stuck:  # leaving the elements out is not enough: their whole figures
            figs = {f for i in aim if (f := figure_of(defs, i)) is not None}
            if not figs or not figures:
                return None
            tried = copy.deepcopy(step)
            gone = leave_out(tried, figs)
            again = validate_step(tried, header, previous)
        whole += [i for i in gone if defs[i].el.get("type") == "figure" and i not in whole]
        if not figures and whole:
            return None
        dropped += [i for i in gone if i not in dropped]
        if max_elements is not None and len(dropped) > max_elements:
            return None
        if again.ok:
            return Kept(again, dropped, whole, reasons)
        step = _dump(again.step) if again.step is not None else tried
        errors = list(again.errors)
    return None


# --- C5: a gesture toward an element that is not on the board ------------------------------------

_rx = re.compile  # patterns only (no Python evaluation anywhere)
_GHOST = _rx(
    r"^steps\[\d+\](?:\{[^}]*\})?\.(?:beats\[(\d+)\]|question\.solution\[(\d+)\])\.do\[(\d+)\]"
    r"\.id: unknown element '([^']+)'"
)
_CONTENT = ("draw", "reveal")  # an action that puts content on the board: never left out


def without_ghosts(raw: Any, errors: list[Problem]) -> tuple[dict, list[str]] | None:
    """C5: the raw step without its gestures (`highlight`, `circle`, `erase`…) toward an
    element never drawn (an action in excess: nothing said nor written goes); (step, lines
    for the journal), or None when no error is such a gesture."""
    if not isinstance(raw, dict):
        return None
    found: list[tuple[list, int, str]] = []
    for e in errors:
        m = _GHOST.match(e.msg) if e.type == "schema" else None
        if m is None:
            continue
        beat, sol, act, ref = m.group(1), m.group(2), int(m.group(3)), m.group(4)
        if beat is not None:
            beats = raw.get("beats")
            index = int(beat)
        else:
            question = raw.get("question")
            beats = question.get("solution") if isinstance(question, dict) else None
            index = int(sol)
        if not isinstance(beats, list) or index >= len(beats) or not isinstance(beats[index], dict):
            continue
        actions = beats[index].get("do")
        if not isinstance(actions, list) or act >= len(actions):
            continue
        action = actions[act]
        if not isinstance(action, dict) or action.get("do") in _CONTENT:
            continue
        found.append((actions, act, f"gesture {action.get('do')!r} toward absent {ref!r}"))
    if not found:
        return None
    step = copy.deepcopy(raw)
    lines: list[str] = []
    # the same paths in the copy, from the end (indexes stay right)
    for actions, act, line in sorted(found, key=lambda f: (id(f[0]), -f[1])):
        path = _path_of(raw, actions)
        if path is None:
            continue
        target = _at(step, path)
        if isinstance(target, list) and act < len(target):
            del target[act]
            lines.append(line)
    return (step, lines) if lines else None


def _path_of(raw: dict, actions: list) -> list | None:
    for i, beat in enumerate(raw.get("beats") or []):
        if isinstance(beat, dict) and beat.get("do") is actions:
            return ["beats", i, "do"]
    question = raw.get("question")
    if isinstance(question, dict):
        for i, beat in enumerate(question.get("solution") or []):
            if isinstance(beat, dict) and beat.get("do") is actions:
                return ["question", "solution", i, "do"]
    return None


def _at(node: Any, path: list) -> Any:
    for key in path:
        node = node[key]
    return node
