"""Content checks run before the geometry: colors, LaTeX, computed numbers, answers.

`content(scenario, scope, fix)` returns the fixes made (colors darkened in place), the
problems left and the table of dark versions of the colors (element id -> {"color": ...,
"fill": ...}, only where the dark version differs).
"""

import re

from . import colors as co
from .answers import answers_in
from .checks import check_problems
from .expr import PLACEHOLDER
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
                                Fix(step, el.id, f"{name} {color} -> {check.fixed} ({msg})")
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
    return []


def _tex(scenario, timeline: Timeline, scope: int) -> list[Problem]:
    problems = []
    for d in timeline.drawn.values():
        if d.step < scope:
            continue
        step = scenario.steps[d.step].id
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
    return problems


def content(scenario, timeline: Timeline, scope: int, fix: bool):
    fixes, problems, dark = _colors(scenario, timeline, scope, fix)
    problems += _tex(scenario, timeline, scope)
    problems += check_problems(scenario, timeline, scope)
    problems += answers_in(scenario, timeline, scope)
    return fixes, problems, dark
