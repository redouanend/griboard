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
    beat_ops: list[tuple[list, int, str]] = []  # C5: beats joined or split, done last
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
        elif kind == "missing" and key == "say" and len(loc) >= 3 and loc[-3] in _BEAT_LISTS:
            beats_spot = _walk(raw, loc[:-1])  # C5: a beat without `say` joins its neighbour
            if beats_spot is not None and isinstance(beats_spot[0], list):
                beat_ops.append((beats_spot[0], beats_spot[1], "join"))
        elif kind == "string_too_long" and key == "say" and len(loc) >= 3:
            beats_spot = _walk(raw, loc[:-1])  # C5: a `say` too long becomes two beats
            if beats_spot is not None and isinstance(beats_spot[0], list):
                limit = int(ctx.get("max_length") or 400)
                beat_ops.append((beats_spot[0], beats_spot[1], f"split:{limit}"))
        elif (
            kind == "string_too_short"
            and key == "unit"
            and isinstance(container, dict)
            and isinstance(container.get(key), str)
            and not container[key].strip()
        ):  # R28: an empty unit says nothing (a step's answer, as F2 did for the header)
            container.pop(key)
            fixes.append((step_id, _el_id(container), f"{where}: empty unit left out"))
        elif kind == "missing" and key == "id" and isinstance(container, dict):
            if isinstance(container.get("type"), str):  # C5: an element drawn without its id
                new = _new_id(f"{container['type'][:1]}_auto", _all_ids(raw))
                container["id"] = new
                fixes.append((step_id, new, f"{where}: missing id, named {new!r}"))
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
    for beats, index, op in sorted(beat_ops, key=lambda r: (id(r[0]), -r[1])):
        fixes += _beat_op(beats, index, op, step_id)
    return fixes


_BEAT_LISTS = ("beats", "solution")
_rx = re.compile  # patterns only (no Python evaluation anywhere)
_SENTENCE = _rx(r"(?<=[.!?…;:])\s+")


def _all_ids(raw: Any) -> set[str]:
    out: set[str] = set()

    def walk(node: Any) -> None:
        if isinstance(node, dict):
            if isinstance(node.get("id"), str):
                out.add(node["id"])
            for v in node.values():
                walk(v)
        elif isinstance(node, list):
            for v in node:
                walk(v)

    walk(raw)
    return out


def _cut(text: str, limit: int) -> list[str]:
    """`text` in pieces of at most `limit` characters, cut between sentences, else between
    words (C5: a `say` too long for one beat)."""
    pieces: list[str] = []
    current = ""
    for sentence in _SENTENCE.split(text.strip()):
        while len(sentence) > limit:  # one sentence too long alone: cut between words
            cut = sentence.rfind(" ", 0, limit)
            cut = cut if cut > 0 else limit
            if current:
                pieces.append(current)
                current = ""
            pieces.append(sentence[:cut].strip())
            sentence = sentence[cut:].strip()
        joined = f"{current} {sentence}".strip()
        if len(joined) <= limit:
            current = joined
        else:
            pieces.append(current)
            current = sentence
    if current:
        pieces.append(current)
    return [p for p in pieces if p]


def _beat_op(beats: list, index: int, op: str, step_id: str) -> list[Fix]:
    """C5: a beat with no `say` gives its actions to the beat before it (the one after it when
    it is the first); a `say` too long is cut between sentences into beats of its own (the
    actions stay with the first piece). Nothing is said nor drawn less."""
    if index >= len(beats) or not isinstance(beats[index], dict):
        return []
    beat = beats[index]
    if op == "join":
        other = index - 1 if index > 0 else index + 1
        if other >= len(beats) or not isinstance(beats[other], dict):
            return []
        actions = beat.get("do") if isinstance(beat.get("do"), list) else []
        target = beats[other].setdefault("do", [])
        if not isinstance(target, list):
            return []
        if other < index:
            target.extend(actions)
        else:
            target[:0] = actions
        del beats[index]
        return [(step_id, "", f"beats[{index}] without `say`: its actions joined beats[{other}]")]
    limit = int(op.split(":", 1)[1])
    say = beat.get("say")
    if not isinstance(say, str):
        return []
    pieces = _cut(say, limit)
    if len(pieces) < 2 or any(len(p) > limit for p in pieces):
        return []
    beat["say"] = pieces[0]
    beats[index + 1 : index + 1] = [{"say": p} for p in pieces[1:]]
    return [(step_id, "", f"beats[{index}]: `say` of {len(say)} characters cut in {len(pieces)}")]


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


# --- C5: the header of the start --------------------------------------------------------------

HEADER_DEFAULTS = {"version": 1, "lang": "fr"}
PLAN_DEFAULTS = {"kind": "explain", "dur": 60}
_DUR_MAX = 600


def _slug(value: Any, taken: set[str]) -> str:
    """A plan id that passes the pattern (`^[a-z][a-z0-9_]{0,31}$`), unused."""
    text = unicodedata.normalize("NFKD", str(value)).encode("ascii", "ignore").decode()
    base = re.sub(r"[^a-z0-9_]+", "_", text.lower()).strip("_")
    if not base or not base[0].isalpha():
        base = f"s{base}" if base else "s"
    base = base[:28]
    return base if base not in taken else _new_id(base, taken)


def _shorter(text: str, limit: int) -> str:
    """A title cut between words to `limit` characters at most."""
    if len(text) <= limit:
        return text
    cut = text.rfind(" ", 0, limit + 1)
    return text[: cut if cut > limit // 2 else limit].rstrip(" ,;:-–(")


def mend_header(raw: dict, errors: list[dict], mode: str = "") -> list[Fix]:
    """C5 (feedback 69): the header of the start, refused for its structure, repaired by the
    code where it changes nothing of the lesson: what `mend` repairs (unknown field, value
    close to an allowed one, number written as text), plus a missing `version` / `lang` /
    `mode` (the lesson's), a plan step without `kind` / `dur` / `id`, a title or an objective
    too long (cut between words), a list too long (cut), a plan id or a `lang` that does not
    fit its pattern, a duration out of range. Everything else stays an error."""
    fixes = mend(raw, errors, "header")
    defaults = {**HEADER_DEFAULTS, **({"mode": mode} if mode else {})}
    for e in errors:
        kind, loc, ctx = e.get("type", ""), tuple(e.get("loc", ())), e.get("ctx") or {}
        spot = _walk(raw, loc)
        if spot is None:
            continue
        container, key = spot
        where = ".".join(str(s) for s in loc)
        value = container[key] if _has(container, key) else None
        new: Any = None
        if kind == "missing" and len(loc) == 1 and key in defaults:
            new = defaults[key]
        elif kind == "missing" and len(loc) == 3 and loc[0] == "plan" and key in PLAN_DEFAULTS:
            new = PLAN_DEFAULTS[key]
        elif kind == "missing" and len(loc) == 3 and loc[0] == "plan" and key == "id":
            new = _slug(f"s{loc[1] + 1}", _plan_ids(raw))
        elif kind == "string_too_long" and isinstance(value, str):
            new = _shorter(value, int(ctx.get("max_length") or len(value)))
        elif kind == "too_long" and isinstance(value, list):
            limit = int(ctx.get("max_length") or len(value))
            new = [*value[: limit - 1], value[-1]] if key == "plan" else value[:limit]
        elif kind == "string_pattern_mismatch" and key == "lang" and isinstance(value, str):
            letters = re.sub(r"[^a-z]", "", value.lower())[:2]
            new = letters if len(letters) == 2 else "fr"
        elif kind == "string_pattern_mismatch" and len(loc) == 3 and loc[0] == "plan":
            new = _slug(value, _plan_ids(raw) - {value})
        elif kind in ("greater_than", "less_than_equal") and key == "dur":
            new = _DUR_MAX if kind == "less_than_equal" else PLAN_DEFAULTS["dur"]
        elif (
            kind == "string_too_short"
            and key == "unit"
            and isinstance(container, dict)
            and isinstance(value, str)
            and not value.strip()
        ):  # F2: an empty unit says nothing: left out
            container.pop(key)
            fixes.append(("header", "", f"{where}: empty unit left out"))
            continue
        elif kind == "value_error" and len(loc) == 2 and loc[0] == "vars":
            fixes += _var_bounds(raw, loc[1])  # F2
            continue
        if new is not None and new != value and isinstance(container, (dict, list)):
            container[key] = new
            shown = repr(value)[:40] if value is not None else "missing"
            fixes.append(("header", "", f"{where}: {shown} read {repr(new)[:40]}"))
    return fixes


def _var_bounds(raw: dict, index: Any) -> list[Fix]:
    """F2: a variable with `min` above `max` (swapped), or an `init` outside them (the range
    widened to it: the value the lesson starts from is kept)."""
    items = raw.get("vars") if isinstance(raw, dict) else None
    if not isinstance(items, list) or not isinstance(index, int) or index >= len(items):
        return []
    var = items[index]
    if not isinstance(var, dict):
        return []
    lo, hi, init = var.get("min"), var.get("max"), var.get("init")
    nums = (int, float)
    if not all(isinstance(v, nums) and not isinstance(v, bool) for v in (lo, hi, init)):
        return []
    fixes: list[Fix] = []
    name = str(var.get("name", ""))
    if lo > hi:
        var["min"], var["max"] = lo, hi = hi, lo
        fixes.append(("header", name, f"vars.{index}: min and max swapped"))
    if not lo <= init <= hi:
        var["min"], var["max"] = min(lo, init), max(hi, init)
        fixes.append(("header", name, f"vars.{index}: range widened to init {init!r}"))
    return fixes


def _plan_ids(raw: dict) -> set[str]:
    plan = raw.get("plan") if isinstance(raw, dict) else None
    return {p["id"] for p in plan or [] if isinstance(p, dict) and isinstance(p.get("id"), str)}
