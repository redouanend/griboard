"""G1: safe repairs of a raw step that fails the structure check, instead of a refusal sent
back to the model (and, after the repairs, an escalation to a bigger model).

Only repairs that keep the meaning of the step are made; each is logged as a fix
`(step id, element id, message)`, never sent back to the model:

- an unknown field (`extra_forbidden`) is removed (`"aside": ...` on a step, `x1` on a text);
- a value close to an allowed one (`literal_error`, `enum`) takes it: same letters once case,
  accents, spaces and dashes are ignored, or a near spelling (difflib, ratio >= 0.8);
- a number written as a string (`"460,5"`, `"12"`) is read as a number, an integer written as
  a float (`3.0`) as an integer;
- an unknown action or element type close to a known one takes it (`"txt"` -> `"text"`);
  an unknown action that only adds emphasis (not `draw`, not `reveal`) is removed;
- an element id already used (before or earlier in the step) is renamed, and the references
  that follow it in the step use the new name (`duplicate element id`).

Everything else stays an error: a missing field, a value far from any allowed one, an
unknown element type with no close name (removing a drawing would change the lesson).
"""

import difflib
import re
import unicodedata
from typing import Any

from .slips import _ID, REF_KEYS

Fix = tuple[str, str, str]
_KEEP_ACTIONS = ("draw", "reveal")  # never removed: they put content on the board
_NUMBER = r"[+-]?\d+(?:[.,]\d+)?"


def _norm(value: str) -> str:
    s = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode()
    return re.sub(r"[\s\-]+", "_", s.strip().lower())


def _allowed(expected: str) -> list[str]:
    """The allowed values of a pydantic `expected` string: "'a', 'b' or 'c'"."""
    return re.findall(r"'([^']*)'", expected or "")


def closest(value: Any, allowed: list[str], cutoff: float = 0.8) -> str | None:
    """The allowed value meant by `value`; None when none is close enough."""
    if not isinstance(value, str) or not allowed:
        return None
    norm = _norm(value)
    same = [a for a in allowed if _norm(a) == norm]
    if same:
        return same[0]
    near = difflib.get_close_matches(norm, [_norm(a) for a in allowed], n=2, cutoff=cutoff)
    if len(near) == 1 or (len(near) == 2 and near[0] != near[1]):
        return next(a for a in allowed if _norm(a) == near[0])
    return None


def _walk(raw: Any, loc: tuple) -> tuple[Any, Any] | None:
    """(container, key) of the value at a pydantic `loc` in the raw input; union tags in the
    loc (`"draw"`, `"text"`) are skipped, as in `check._format_loc`."""
    node = raw
    parent: tuple[Any, Any] | None = None
    for i, seg in enumerate(loc):
        last = i == len(loc) - 1
        if isinstance(node, dict) and seg in (node.get("type"), node.get("do")) and not last:
            continue  # discriminated union tag (may equal a field name: text.text)
        if isinstance(node, list) and isinstance(seg, int) and seg < len(node):
            parent, node = (node, seg), node[seg]
        elif isinstance(node, dict) and isinstance(seg, str) and (seg in node or last):
            parent, node = (node, seg), node.get(seg)
        else:
            return None
    return parent


def _number(value: Any, integer: bool) -> int | float | None:
    if isinstance(value, float) and integer and value.is_integer():
        return int(value)
    if isinstance(value, str) and re.fullmatch(_NUMBER, value.strip()):
        n = float(value.strip().replace(",", "."))
        if integer:
            return int(n) if n.is_integer() else None
        return n
    return None


def _el_id(container: Any) -> str:
    if isinstance(container, dict):
        el = container.get("el")
        for d in (container, el if isinstance(el, dict) else {}):
            if isinstance(d.get("id"), str):
                return d["id"]
    return ""


def mend(raw: dict, errors: list[dict], step_id: str) -> list[Fix]:
    """Repair `raw` in place from the pydantic errors of its validation; the fixes made (empty
    when nothing could be repaired safely: the errors then stand)."""
    fixes: list[Fix] = []
    removals: list[tuple[list, int, str]] = []
    for e in errors:
        kind, loc, ctx = e.get("type", ""), tuple(e.get("loc", ())), e.get("ctx") or {}
        spot = _walk(raw, loc)
        if spot is None:
            continue
        container, key = spot
        where = ".".join(str(s) for s in loc)
        if kind == "extra_forbidden" and isinstance(container, dict) and key in container:
            value = container.pop(key)
            shown = repr(value)[:40]
            fixes.append((step_id, _el_id(container), f"unknown field `{key}` ({shown}) removed"))
        elif kind in ("literal_error", "enum"):
            value = container[key] if _has(container, key) else None
            new = closest(value, _allowed(ctx.get("expected", "")))
            if new is not None and new != value:
                container[key] = new
                fixes.append((step_id, "", f"{where}: {value!r} read {new!r}"))
        elif kind in ("float_parsing", "float_type", "int_parsing", "int_type", "int_from_float"):
            value = container[key] if _has(container, key) else None
            new = _number(value, integer=kind.startswith("int"))
            if new is not None:
                container[key] = new
                fixes.append((step_id, "", f"{where}: {value!r} read {new!r}"))
        elif kind == "union_tag_invalid" and _has(container, key):
            item = container[key]
            field = str(ctx.get("discriminator", "")).strip("'")
            tag = ctx.get("tag")
            if not isinstance(item, dict) or field not in ("do", "type"):
                continue
            new = closest(tag, _allowed(ctx.get("expected_tags", "")), cutoff=0.75)
            if new is not None:
                item[field] = new
                fixes.append((step_id, _el_id(item), f"{field} {tag!r} read {new!r}"))
            elif field == "do" and tag not in _KEEP_ACTIONS and isinstance(container, list):
                removals.append((container, key, str(tag)))
    # remove unknown gestures last, from the end (indexes stay right)
    for container, index, tag in sorted(removals, key=lambda r: (id(r[0]), -r[1])):
        item = container.pop(index)
        fixes.append((step_id, _el_id(item), f"unknown action {tag!r} left out"))
    return fixes


def _has(container: Any, key: Any) -> bool:
    if isinstance(container, dict):
        return key in container
    return isinstance(container, list) and isinstance(key, int) and key < len(container)


# --- duplicate ids --------------------------------------------------------------------------


def _new_id(old: str, taken: set[str]) -> str:
    base = old[:28].rstrip("_") or "el"
    n = 2
    while f"{base}_{n}" in taken:
        n += 1
    return f"{base}_{n}"


def _defs(node: Any, out: list[dict]) -> None:
    """The element definitions of an action, in order (an element and its items)."""
    if isinstance(node, dict):
        if isinstance(node.get("type"), str) and isinstance(node.get("id"), str):
            out.append(node)
        for v in node.values():
            _defs(v, out)
    elif isinstance(node, list):
        for v in node:
            _defs(v, out)


def _rename_refs(node: Any, old: str, new: str) -> None:
    """References to `old` become `new` (an engine part `old.x` too); definitions stay."""
    if isinstance(node, dict):
        for key, v in node.items():
            if key == "id" and isinstance(node.get("type"), str):
                continue  # the id of a definition
            if key in REF_KEYS and isinstance(v, str):
                node[key] = _swap(v, old, new)
            elif key in REF_KEYS and isinstance(v, list):
                for i, x in enumerate(v):
                    if isinstance(x, str):
                        v[i] = _swap(x, old, new)
                    else:
                        _rename_refs(x, old, new)
            else:
                _rename_refs(v, old, new)
    elif isinstance(node, list):
        for v in node:
            _rename_refs(v, old, new)


def _swap(value: str, old: str, new: str) -> str:
    if value == old:
        return new
    if value.startswith(old + "."):
        return new + value[len(old) :]
    return value


def rename_duplicates(raw: dict, used: set[str], step_id: str) -> list[Fix]:
    """An element id already used before the step, or twice in it, is renamed; the references
    that come after its definition in the step follow (those before still name the old one)."""
    if not isinstance(raw, dict):
        return []
    acts: list[Any] = []
    for beat in raw.get("beats") or []:
        if isinstance(beat, dict) and isinstance(beat.get("do"), list):
            acts.extend(beat["do"])
    question = raw.get("question")
    taken = set(used)
    fixes: list[Fix] = []
    renamed: list[tuple[str, str]] = []
    tail: list[Any] = [*acts, question, raw.get("overlaps")]
    for i, act in enumerate(acts + [question]):
        defs: list[dict] = []
        _defs(act, defs)
        for d in defs:
            old = d["id"]
            if old not in taken or not re.fullmatch(_ID, old):
                taken.add(old)
                continue
            new = _new_id(old, taken)
            taken.add(new)
            d["id"] = new
            renamed.append((old, new))
            fixes.append((step_id, new, f"id {old!r} already used: renamed {new!r}"))
            _rename_refs(act, old, new)  # its own items (`in`, `at.near`...)
            for later in tail[i + 1 :]:
                _rename_refs(later, old, new)
    return fixes
