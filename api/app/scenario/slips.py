"""Small slips of a raw step fixed before the structure is read (S08p), taken from the
messages of the control measure (comparaison-v5-fil3). Each fix is logged as a
`(step id, element id, message)` tuple and never sent back to the model.

- `overlaps` written in a beat (or on a drawn element) instead of the step: moved to the step;
- an element id with capitals (`appuiA`, `f_E`) or a doubled `__`: lower case, `__` -> `_`,
  and the references to it in the step follow (a reference with capitals is lower-cased);
- S11f: `near` / `side` / `gap` written on a text, a formula or a list instead of in its `at`
  (measure comparaison-voix-s11d: `el{lbl_l}.near: Extra inputs are not permitted`): put in
  `"at": {"near", "side", "gap"}`; dropped when the element already has its `at` or no `near`.
- Q11 (bench Haiku of 14/12, cuve s5: `t_intu` in a figure without `at`, left out with its
  sentence, the intuition lost): a text in a figure (`in`) without `at` is placed below the
  last drawing of that figure in the step when it is a short label, else taken out of the
  figure (the next block of the text column).
- R41 (test of 15/12: « on n'a même pas le temps de voir »; bench of 14/12: 4 `animate` of
  Haiku on 33 under 3 s, 1.5 to 2 s): an `animate` shorter than ANIM_MIN_S is played that long
  (the shortest of the cone made by hand; web vars.ANIM_MIN does the same for older lessons).
- R44 (Redouane, 15/12): a `clock` whose run to its bound lasts less than ANIM_MIN_S is slowed
  to last that long, when its start value reads in the step (a `set` of the variable before
  it, nothing moving it since) and its bound in the header's `vars`; else the player does it
  (web vars.holdMotions, which knows the value at the start).
"""

import math
import re
from typing import Any

_ID = r"[a-z][a-z0-9_]{0,31}"
_LOOSE_ID = r"[A-Za-z][A-Za-z0-9_]{0,31}"
_LOOSE_REF = r"[A-Za-z][A-Za-z0-9_]{0,31}(\.[A-Za-z][A-Za-z0-9_]{0,23})?"
# JSON keys whose string values (or lists of strings) name elements (models.py)
REF_KEYS = frozenset(
    {"id", "ids", "a", "b", "from", "to", "in", "links", "near", "on", "parent", "pieces", "with"}
)


def fix_slips(raw: Any, variables: Any = None) -> list[tuple[str, str, str]]:
    """Fix the slips of one raw step in place; the fixes made. `variables`: the header's
    `vars` (raw dicts or models), for the bounds of a clock (R44)."""
    if not isinstance(raw, dict):
        return []
    step_id = raw.get("id") if isinstance(raw.get("id"), str) else ""
    fixes = _lift_overlaps(raw, step_id)
    fixes += _anchor_fields(raw, step_id)
    fixes += _normalize_ids(raw, step_id)
    fixes += _annotations(raw, step_id)
    fixes += _figure_texts(raw, step_id)
    fixes += _short_animations(raw, step_id)
    fixes += _fast_clocks(raw, step_id, _bounds(variables))
    from .notation import fix_notation  # R4: notation and markdown written for the student

    fixes += fix_notation(raw, step_id)
    return fixes


# --- R41: an animation too short to be seen ------------------------------------------------

ANIM_MIN_S = 3.0  # s at 1x (web/src/lib/board/vars.ts, ANIM_MIN)


def _short_animations(step: dict, step_id: str) -> list[tuple[str, str, str]]:
    fixes = []
    for beat in _beats(step):
        for act in beat.get("do") or []:
            if not isinstance(act, dict) or act.get("do") != "animate":
                continue
            dur = act.get("dur")
            if isinstance(dur, int | float) and not isinstance(dur, bool) and 0 < dur < ANIM_MIN_S:
                act["dur"] = ANIM_MIN_S
                var = act.get("var") if isinstance(act.get("var"), str) else ""
                fixes.append(
                    (
                        step_id,
                        var,
                        f"animate dur {dur:g} s -> {ANIM_MIN_S:g} s (too short to be seen)",
                    )
                )
    return fixes


# --- R44: a clock reaching its bound too fast to be seen -----------------------------------


def _number(value: Any) -> float | None:
    if isinstance(value, bool) or not isinstance(value, int | float):
        return None
    return float(value) if math.isfinite(value) else None


def _bounds(variables: Any) -> dict[str, tuple[float, float]]:
    """`name -> (min, max)` of the header's variables (raw dicts or models), the sound ones."""
    out: dict[str, tuple[float, float]] = {}
    for var in variables if isinstance(variables, list | tuple) else []:
        get = var.get if isinstance(var, dict) else lambda key, _v=var: getattr(_v, key, None)
        name, low, high = get("name"), _number(get("min")), _number(get("max"))
        if isinstance(name, str) and low is not None and high is not None and low < high:
            out[name] = (low, high)
    return out


def _fast_clocks(
    step: dict, step_id: str, bounds: dict[str, tuple[float, float]]
) -> list[tuple[str, str, str]]:
    fixes = []
    known: dict[str, float] = {}  # value of a variable, read in the step (its last `set`)
    for beat in _beats(step) if bounds else []:
        for act in beat.get("do") or []:
            if not isinstance(act, dict) or not isinstance(act.get("var"), str):
                continue
            var, kind = act["var"], act.get("do")
            if kind == "set":
                value = _number(act.get("value"))
                if value is None:
                    known.pop(var, None)
                else:
                    known[var] = value
            elif kind == "animate":
                known.pop(var, None)  # moving: its value when a clock takes over is not read
            elif kind == "clock":
                start, rate = known.pop(var, None), _number(act.get("rate"))
                if start is None or not rate or var not in bounds:
                    continue
                low, high = bounds[var]
                span = (high - start) if rate > 0 else (start - low)  # <= 0: already there
                run = span / abs(rate)
                if 0 < run < ANIM_MIN_S:
                    act["rate"] = math.copysign(span / ANIM_MIN_S, rate)
                    fixes.append(
                        (
                            step_id,
                            var,
                            f"clock rate {rate:g} -> {act['rate']:g}: run of {run:g} s -> "
                            f"{ANIM_MIN_S:g} s (too short to be seen)",
                        )
                    )
    return fixes


# --- Q11: a text in a figure without `at` --------------------------------------------------

_TEXTS = ("text", "math", "list")
LABEL_MAX = 30  # characters: a label placed near a drawing; longer: a text of the column


def _written(el: dict) -> str:
    items = el.get("items")
    lines = [str(i) for i in items] if isinstance(items, list) else []
    return " ".join([str(el.get("text") or el.get("tex") or ""), *lines]).strip()


def _figure_texts(step: dict, step_id: str) -> list[tuple[str, str, str]]:
    """A text drawn in a figure (`in`) without `at`: near the last drawing of that figure in
    the step (`below`) if it is a short label, else out of the figure. Never left out."""
    fixes = []
    last: dict[str, str] = {}  # figure id -> its last drawing in this step
    for beat in _beats(step):
        for act in beat.get("do") or []:
            el = act.get("el") if isinstance(act, dict) and act.get("do") == "draw" else None
            if not isinstance(el, dict) or not isinstance(el.get("id"), str):
                continue
            if el.get("type") == "figure":
                drawn = [
                    i["id"]
                    for i in el.get("items") or []
                    if isinstance(i, dict) and isinstance(i.get("id"), str)
                    if i.get("type") not in _TEXTS
                ]
                if drawn:
                    last[el["id"]] = drawn[-1]
                continue
            fig = el.get("in")
            if not isinstance(fig, str):
                continue
            if el.get("type") not in _TEXTS:
                last[fig] = el["id"]
                continue
            if el.get("at") is not None or el.get("aside"):
                continue
            if fig in last and len(_written(el)) <= LABEL_MAX:
                el["at"] = {"near": last[fig], "side": "below"}
                why = f"text in figure without `at`: below {last[fig]!r}"
                fixes.append((step_id, el["id"], why))
            else:
                del el["in"]
                fixes.append(
                    (step_id, el["id"], f"text in figure {fig!r} without `at`: taken out of it")
                )
    return fixes


# --- annotations (SN3) ---------------------------------------------------------------------


def _annotations(step: dict, step_id: str) -> list[tuple[str, str, str]]:
    """Each `annotate` action becomes a small text placed near its target (the layout and the
    checks of a text apply); one that is not well formed is left out, never an error."""
    from pydantic import ValidationError

    from .models import ANNOTATE_GAP, Annotate

    fixes: list[tuple[str, str, str]] = []
    n = 0
    for beat in _beats(step):
        actions = beat.get("do")
        if not isinstance(actions, list):
            continue
        kept = []
        for act in actions:
            if not (isinstance(act, dict) and act.get("do") == "annotate"):
                kept.append(act)
                continue
            target = act.get("id") if isinstance(act.get("id"), str) else ""
            try:
                note = Annotate.model_validate(act)
            except ValidationError as err:
                why = err.errors()[0]
                where = ".".join(str(x) for x in why["loc"])
                fixes.append((step_id, target, f"annotate: left out ({where}: {why['msg']})"))
                continue
            n += 1
            el = {
                "type": "text",
                "id": f"{('an_' + (step_id or 'x'))[:27]}_{n}",
                "text": note.text,
                "size": "s",
                "at": {
                    "near": note.id,
                    "side": note.side,
                    "gap": ANNOTATE_GAP if note.arrow else 16,
                },
                "points_to": note.id,
            }
            kept.append({"do": "draw", "el": el})
        actions[:] = kept
    return fixes


# --- overlaps ------------------------------------------------------------------------------


def _beats(step: dict) -> list[dict]:
    out = [b for b in step.get("beats") or [] if isinstance(b, dict)]
    question = step.get("question")
    if isinstance(question, dict):
        out += [b for b in question.get("solution") or [] if isinstance(b, dict)]
    return out


def _as_overlaps(value: Any) -> list | None:
    """The misplaced value as a list of overlaps; None if it does not look like one."""
    if isinstance(value, dict):
        value = [value]
    if not isinstance(value, list):
        return None
    if len(value) == 2 and all(isinstance(v, str) for v in value):
        value = [value]  # one pair of ids
    out = []
    for v in value:
        if isinstance(v, dict) and "ids" in v:
            out.append(v)
        elif isinstance(v, list) and len(v) == 2 and all(isinstance(x, str) for x in v):
            out.append({"ids": v, "why": "superposition voulue"})
        else:
            return None
    return out


def _lift_overlaps(step: dict, step_id: str) -> list[tuple[str, str, str]]:
    fixes = []
    holders: list[tuple[dict, str]] = []
    for beat in _beats(step):
        holders.append((beat, ""))
        for act in beat.get("do") or []:
            el = act.get("el") if isinstance(act, dict) else None
            if isinstance(el, dict):
                holders.append((el, el.get("id") if isinstance(el.get("id"), str) else ""))
    for holder, el_id in holders:
        if "overlaps" not in holder:
            continue
        lifted = _as_overlaps(holder["overlaps"])
        if lifted is None:
            continue  # left in place: the structure check names it
        del holder["overlaps"]
        if not isinstance(step.get("overlaps"), list):
            step["overlaps"] = []
        step["overlaps"] += lifted
        where = f"element {el_id!r}" if el_id else "a beat"
        fixes.append((step_id, el_id, f"`overlaps` moved from {where} to the step"))
    return fixes


# --- anchor fields (S11f) ------------------------------------------------------------------

ANCHOR_KEYS = ("near", "side", "gap")
ANCHORED_TYPES = frozenset({"text", "math", "list"})  # the elements with an `at` (models.py)


def _anchor_fields(step: dict, step_id: str) -> list[tuple[str, str, str]]:
    fixes = []
    for beat in _beats(step):
        for act in beat.get("do") or []:
            el = act.get("el") if isinstance(act, dict) else None
            if not isinstance(el, dict) or el.get("type") not in ANCHORED_TYPES:
                continue
            stray = {k: el.pop(k) for k in ANCHOR_KEYS if k in el}
            if not stray:
                continue
            el_id = el.get("id") if isinstance(el.get("id"), str) else ""
            if "at" not in el and isinstance(stray.get("near"), str):
                el["at"] = stray
                fixes.append((step_id, el_id, "`near` / `side` / `gap` moved into `at`"))
            else:
                names = " / ".join(f"`{k}`" for k in stray)
                fixes.append((step_id, el_id, f"{names} removed (not in `at`)"))
    return fixes


# --- ids -----------------------------------------------------------------------------------


def normal_id(value: str) -> str | None:
    """The valid id for an id written with capitals or `__`; None if it cannot be made so."""
    if re.fullmatch(_ID, value) and "__" not in value:
        return None
    if not re.fullmatch(_LOOSE_ID, value):
        return None
    out = re.sub(r"_{2,}", "_", value.lower())
    return out if re.fullmatch(_ID, out) and out != value else None


def _definitions(node: Any, renames: dict[str, str]) -> None:
    """Collect the element ids written by the model (a drawn element and its items)."""
    if isinstance(node, dict):
        if isinstance(node.get("type"), str) and isinstance(node.get("id"), str):
            new = normal_id(node["id"])
            if new is not None and not re.fullmatch(_ID, node["id"]):  # a valid id is never renamed
                renames[node["id"]] = new
        for v in node.values():
            _definitions(v, renames)
    elif isinstance(node, list):
        for v in node:
            _definitions(v, renames)


def _ref(value: str, renames: dict[str, str]) -> str:
    if value in renames:
        return renames[value]
    if value == value.lower() or not re.fullmatch(_LOOSE_REF, value):
        return value
    head, dot, part = value.partition(".")
    return renames.get(head, head.lower()) + dot + part.lower()


def _rewrite(node: Any, renames: dict[str, str], seen: set[tuple[str, str]]) -> None:
    if isinstance(node, dict):
        for key, v in node.items():
            if key in REF_KEYS and isinstance(v, str):
                new = _ref(v, renames)
                if new != v:
                    node[key] = new
                    seen.add((v, new))
            elif key in REF_KEYS and isinstance(v, list):
                for i, x in enumerate(v):
                    if isinstance(x, str) and (new := _ref(x, renames)) != x:
                        v[i] = new
                        seen.add((x, new))
                    else:
                        _rewrite(x, renames, seen)
            else:
                _rewrite(v, renames, seen)
    elif isinstance(node, list):
        for v in node:
            _rewrite(v, renames, seen)


def _normalize_ids(step: dict, step_id: str) -> list[tuple[str, str, str]]:
    renames: dict[str, str] = {}
    for key in ("beats", "question", "board"):
        _definitions(step.get(key), renames)
    seen: set[tuple[str, str]] = set()
    for key in ("beats", "question", "overlaps", "board"):
        if key in step:
            _rewrite(step[key], renames, seen)
    return [(step_id, new, f"id {old!r} written {new!r}") for old, new in sorted(seen)]
