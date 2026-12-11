"""Content checks run before the geometry: colors, LaTeX, computed numbers, answers.

`content(scenario, scope, fix)` returns the fixes made (colors darkened in place), the
problems left and the table of dark versions of the colors (element id -> {"color": ...,
"fill": ...}, only where the dark version differs).
"""

import re

from app.scenario.circuit import circuit_problems

from . import colors as co
from .answers import answers_in
from .checks import check_problems
from .expr import PLACEHOLDER
from .layout import annex_root, is_annex
from .report import Fix, Problem
from .tex import inline_formulas, tex_errors
from .timeline import Timeline

_TEXT_LIKE = ("text", "math", "list", "note", "axes")  # labels are text: 4.5:1


def _items(el):
    """The element, and its nested drawings (group items, note sketch)."""
    yield el
    for sub in getattr(el, "items", None) or ():
        if not isinstance(sub, str):
            yield from _items(sub)
    for sub in getattr(el, "sketch", None) or ():
        yield from _items(sub)


# --- Colors ------------------------------------------------------------------------------------


def _color_uses(el):
    """(field, color, need, alpha) of an element: need None = decorative fill."""
    uses = []
    color = getattr(el, "color", None)
    if color is not None:
        uses.append(("color", color, co.TEXT_MIN if el.type in _TEXT_LIKE else co.STROKE_MIN, 1))
    fill = getattr(el, "fill", None)
    if fill is not None:
        alpha = getattr(el, "fill_opacity", 1.0)
        solid = color is not None and color.lower() == fill.lower()
        uses.append(("fill", fill, co.STROKE_MIN if solid else None, alpha))
    fill2 = getattr(el, "fill2", None)
    if fill2 is not None:
        uses.append(("fill2", fill2, None, getattr(el, "fill_opacity", 1.0)))
    return uses


def _colors(scenario, timeline: Timeline, scope: int, fix: bool):
    fixes, problems, dark = [], [], {}
    for d in timeline.drawn.values():
        if d.step < scope or d.id.startswith("ask:"):
            continue
        step = scenario.steps[d.step].id
        for el in _items(d.el):
            for name, color, need, alpha in _color_uses(el):
                if need is not None:
                    check = co.check_light(color, need, alpha)
                    if not check.ok:
                        what = "text" if need == co.TEXT_MIN else "stroke"
                        msg = (
                            f"{name} {color} of '{el.id}' has contrast {check.ratio:.1f}:1 on "
                            f"the light board, a {what} needs {need:g}:1"
                        )
                        if fix and check.fixable:
                            setattr(el, name, check.fixed)
                            fixes.append(
                                Fix(step, el.id, f"{name}: {color} -> {check.fixed} ({msg})")
                            )
                            color = check.fixed
                        else:
                            if check.fixed:
                                suggest = (
                                    f"darken `{el.id}` to {check.fixed} or choose a darker color"
                                )
                            else:
                                suggest = f"choose a darker color for `{el.id}`"
                            problems.append(
                                Problem("contrast", step, d.beat, (el.id,), msg, suggest)
                            )
                version = co.dark_version(color, need, alpha)
                if version.lower() != color.lower():
                    dark.setdefault(el.id, {})[name] = version
    return fixes, problems, dark


# --- LaTeX -------------------------------------------------------------------------------------


def _texts(el) -> list[tuple[str, str, bool]]:
    """(field, text, is a whole formula) of an element or a question."""
    if el.__class__.__name__ == "Question":
        out = [("ask", el.ask, False)]
        out += [(f"choices[{i}]", c, False) for i, c in enumerate(el.choices or ())]
        return out + [(f"hints[{i}]", h, False) for i, h in enumerate(el.hints)]
    t = getattr(el, "type", "")
    if t == "math":
        return [("tex", el.tex, True)]
    if t == "text":
        return [("text", el.text, False)]
    if t == "list":
        return [(f"items[{i}]", s, False) for i, s in enumerate(el.items)]
    if t == "note":
        out = [(f"lines[{i}]", s, False) for i, s in enumerate(el.lines)]
        return out + ([("title", el.title, False)] if el.title else [])
    if t == "axes":
        return [(k, getattr(el, k), False) for k in ("xlabel", "ylabel") if getattr(el, k)]
    return []


WORD_SUB = r"_\{([A-Za-z]{3,})\}"  # M_{max}: a word as a subscript, written in italics


def _word_subscripts(d, step: str, fix: bool, fixes: list, problems: list) -> None:
    """Subscripts that are words go upright: M_{max} -> M_{\\text{max}}."""
    el = d.el
    for field, text, _ in _texts(el):
        if not re.search(WORD_SUB, text):
            continue
        better = re.sub(WORD_SUB, lambda m: "_{\\text{" + m.group(1) + "}}", text)
        msg = f"'{d.id}'.{field}: a word as a subscript is written in italics"
        if fix and field in ("tex", "text"):
            setattr(el, field, better)
            fixes.append(Fix(step, d.id, f"{msg}: {text!r} -> {better!r}"))
        elif fix and field.startswith("items["):
            el.items[int(field[6:-1])] = better
            fixes.append(Fix(step, d.id, f"{msg}: {text!r} -> {better!r}"))
        else:
            problems.append(
                Problem("tex", step, d.beat, (d.id,), msg, "write the word in \\text{...}")
            )


def _tex(scenario, timeline: Timeline, scope: int, fix: bool = False):
    problems, fixes = [], []
    for d in timeline.drawn.values():
        if d.step < scope:
            continue
        step = scenario.steps[d.step].id
        _word_subscripts(d, step, fix, fixes, problems)
        for field, text, whole in _texts(d.el):
            text = re.sub(PLACEHOLDER, "0", text)  # live values are numbers
            if whole:
                formulas, errors = [text], []
            else:
                formulas, errors = inline_formulas(text)
            for formula in formulas:
                errors += [f"{e} in {formula!r}" for e in tex_errors(formula)]
            for e in dict.fromkeys(errors):
                problems.append(Problem("tex", step, d.beat, (d.id,), f"'{d.id}'.{field}: {e}"))
    return fixes, problems


def content(scenario, timeline: Timeline, scope: int, fix: bool):
    fixes, problems, dark = _colors(scenario, timeline, scope, fix)
    tex_fixes, tex_problems = _tex(scenario, timeline, scope, fix)
    fixes += tex_fixes
    problems += tex_problems
    problems += check_problems(scenario, timeline, scope)
    problems += answers_in(scenario, timeline, scope)
    problems += annex_problems(scenario, timeline, scope)
    circuit_fixes, circuit_errors = circuit_problems(scenario, scope, fix)  # D1
    fixes += circuit_fixes
    problems += circuit_errors
    return fixes, problems, dark


# --- S13k2: a mini-step stays on its annex page --------------------------------------------------

# fields of a drawn element that name another element (`at.near`, `in`, `on`, `from`, `to`…)
ANNEX_REF_KEYS = ("near", "in", "on", "from", "to", "with", "links")
ANNEX_SUGGEST = (
    "this mini-step is written on an annex page, apart from the notebook: draw again, small, "
    "what you need on this page (new ids) and aim at that; no `highlight`, `mark`, `circle`, "
    "`underline`, `point`, `erase`, `near`, `in` nor `on` on an element of the notebook"
)


def _refs(value, key: str = "") -> list[tuple[str, str]]:
    """(field, id) for every reference to another element inside a drawn element."""
    if isinstance(value, dict):
        return [r for k, v in value.items() for r in _refs(v, k)]
    if isinstance(value, list):
        return [r for v in value for r in _refs(v, key)]
    if isinstance(value, str) and key in ANNEX_REF_KEYS:
        return [(key, value)]
    return []


def _own_ids(value) -> set[str]:
    if isinstance(value, dict):
        found = {value["id"]} if isinstance(value.get("id"), str) else set()
        return found.union(*(_own_ids(v) for v in value.values()))
    if isinstance(value, list):
        return set().union(*(_own_ids(v) for v in value))
    return set()


def annex_problems(scenario, timeline: Timeline, scope: int) -> list[Problem]:
    """A mini-step of an intervention (`q1`…) is laid out on an annex page of its own
    (S13m): an action or an element that aims at an element of the notebook (`highlight`,
    a felt-pen mark, `point_at`, `erase`, `at.near`, `in`, `on`…) would send the camera off
    the page. Each such reference is an error naming the action and the element."""
    problems: list[Problem] = []
    for i, step in enumerate(scenario.steps):
        if i < scope or not is_annex(step.id):
            continue
        # R18: the mini-steps written on the same page see what is written there
        page = annex_root(step.id)
        mates = {
            j
            for j, other in enumerate(scenario.steps)
            if is_annex(other.id) and annex_root(other.id) == page
        }
        own = {d.id for d in timeline.drawn.values() if d.step == i or d.step in mates}
        beats = [(f"beats[{b}]", beat.do) for b, beat in enumerate(step.beats)]
        if step.question is not None:
            solution = step.question.solution
            beats += [(f"solution[{b}]", beat.do) for b, beat in enumerate(solution)]
        dumps = [
            (label, act.model_dump(mode="json", by_alias=True, exclude_none=True))
            for label, actions in beats
            for act in actions
        ]
        for _, act in dumps:
            if act.get("do") == "draw":
                own |= _own_ids(act.get("el"))
        elsewhere = {d.id for d in timeline.drawn.values() if d.step != i} - own
        seen: set[tuple[str, str]] = set()
        for label, act in dumps:
            name = str(act.get("do", ""))
            if name == "draw":
                el = act.get("el") or {}
                refs = [(f"{el.get('id', '')}.{key}", ref) for key, ref in _refs(el)]
            else:
                refs = [
                    (name, ref)
                    for key in ("id", "ids", "pieces")
                    for ref in ([act[key]] if isinstance(act.get(key), str) else act.get(key) or [])
                    if isinstance(ref, str)
                ]
            for where, ref in refs:
                base = ref.split(".", 1)[0]
                if base not in elsewhere or (where, base) in seen:
                    continue
                seen.add((where, base))
                problems.append(
                    Problem(
                        "annex",
                        step.id,
                        label,
                        (base,),
                        f"`{where}` aims at `{ref}`, an element of the notebook, from the "
                        f"annex page of the mini-step {step.id}",
                        ANNEX_SUGGEST,
                    )
                )
    return problems
