"""Symbols: the built-in library (`lib:<name>`, one JSON file per domain in symbols/) and the
symbols of a scenario (`header.symbols`), and the expansion of `use` elements.

Expansion runs on the raw scenario, before validation: each `use` becomes a `group` with the
same id (the symbol's drawings, moved, scaled, rotated, mirrored), its anchors in board
coordinates are kept on the group (`anchors`), and every `from` / `to` ("use_id.anchor") of a
line, arrow, guide or dimension is replaced by coordinates. The player only sees groups.

Library symbols may have parameters (`params`: default, and `choices` or `min` / `max`).
Their drawings may use them in expressions (evaluated by the restricted parser of expr.py),
be kept only for some values (`"if": {"posture": ["sit"]}`), or be repeated
(`"repeat": {"var": "i", "count": "n"}`). `"main": true` marks the drawings whose fill the
`use` may replace.
"""

import copy
import difflib
import json
import math
import re
import unicodedata
from functools import lru_cache
from pathlib import Path
from typing import Any

from .expr import ExprError, evaluate, names_of

LIB_DIR = Path(__file__).parent / "symbols"
MAX_ITEMS = 32
# fields holding a coordinate along x (mirrored by `flip`)
_X = ("x", "x1", "x2", "cx")
_NUM = ("x", "y", "x1", "y1", "x2", "y2", "cx", "cy", "r", "rx", "ry", "w", "h", "dx", "dy")
_LIB_KEYS = ("if", "repeat", "main")
_META = ("alias", "source", "licence", "priority", "params", "name", "items", "anchors", "doc")


class SymbolError(ValueError):
    def __init__(self, path: str, msg: str):
        self.path, self.msg = path, msg
        super().__init__(f"{path}: {msg}")


@lru_cache(maxsize=1)
def library() -> dict[str, dict[str, Any]]:
    """name -> symbol (with its domain), from every symbols/*.json file."""
    out: dict[str, dict[str, Any]] = {}
    for file in sorted(LIB_DIR.glob("*.json")):
        data = json.loads(file.read_text(encoding="utf-8"))
        for sym in data["symbols"]:
            if sym["name"] in out:
                raise ValueError(f"duplicate library symbol {sym['name']!r}")
            out[sym["name"]] = {**sym, "domain": data["domain"]}
    return out


@lru_cache(maxsize=1)
def library_files() -> dict[str, list[str]]:
    """L1: file stem (`electricite`, `medecine`...: the domain of the lesson prompt) -> names
    of its symbols, in file order."""
    out: dict[str, list[str]] = {}
    for file in sorted(LIB_DIR.glob("*.json")):
        data = json.loads(file.read_text(encoding="utf-8"))
        out[file.stem] = [sym["name"] for sym in data["symbols"]]
    return out


# --- French aliases (pictograms "imager les mots") -------------------------------------------

PICTO_DOMAIN = "pictos"  # left out of the prompt index: reached by `lib:<French word>`
_NO_ALIAS = frozenset({"personnage"})  # its aliases need parameters (crown, coat...)
_NAME = r"[a-z][a-z0-9_]{0,31}"  # the pattern of `Use.symbol`


def slug(word: str) -> str:
    """A French word or phrase as a `lib:` name: lower case, no accent, `_` between words."""
    word = word.lower().replace("œ", "oe").replace("æ", "ae")
    ascii_ = unicodedata.normalize("NFKD", word).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "_", ascii_).strip("_")


@lru_cache(maxsize=1)
def aliases() -> dict[str, str]:
    """slug of a French alias -> library symbol name (`lib:chien`, `lib:goutte_d_eau`).

    Symbol names win over aliases; an alias shared by several symbols goes to the one that
    lists it earliest (then by name). L3: `compat.noms` (the names of the symbols merged into
    this one, and their words) rank before every alias."""
    lib = library()
    best: dict[str, tuple[int, str]] = {}
    for name, sym in lib.items():
        if name in _NO_ALIAS:
            continue
        # L3: the names (and words) of the symbols merged into this one come first
        old = sym.get("compat", {}).get("noms", [])
        for rank, word in enumerate([*old, *sym.get("alias", {}).get("fr", [])], start=-len(old)):
            key = slug(word)
            if key in lib or not re.fullmatch(_NAME, key):
                continue
            if key not in best or (rank, name) < best[key]:
                best[key] = (rank, name)
    return {key: name for key, (_, name) in best.items()}


def resolve(name: str) -> str | None:
    """The library symbol a `lib:` name stands for: its own name or one of its French aliases."""
    if name in library():
        return name
    return aliases().get(name)


def suggestions(name: str, n: int = 4) -> list[str]:
    """Close `lib:` names (symbol names and French aliases) for an unknown one."""
    pool = sorted(set(library()) | set(aliases()))
    return difflib.get_close_matches(name, pool, n=n, cutoff=0.6)


# --- Parameters and drawings in local coordinates --------------------------------------------


def _params(sym: dict, given: dict[str, Any], path: str) -> dict[str, Any]:
    spec = sym.get("params", {})
    out = {}
    for name in given:
        if name not in spec:
            known = ", ".join(spec) or "none"
            raise SymbolError(f"{path}.params", f"unknown parameter {name!r} (known: {known})")
    for name, p in spec.items():
        value = given.get(name, p["default"])
        if "choices" in p and value not in p["choices"]:
            raise SymbolError(f"{path}.params.{name}", f"choose one of {p['choices']}")
        if "min" in p:
            if not isinstance(value, int | float) or not p["min"] <= value <= p["max"]:
                raise SymbolError(f"{path}.params.{name}", f"a number in [{p['min']}, {p['max']}]")
        out[name] = value
    return out


def _num(value: Any, env: dict[str, float]) -> Any:
    if isinstance(value, str):
        try:
            if names_of(value) <= env.keys():
                return round(evaluate(value, env), 3)
        except ExprError:
            return value
    return value


def _subst(item: Any, env: dict[str, float]) -> Any:
    if isinstance(item, dict):
        out = {}
        for k, v in item.items():
            if k in _NUM or k in ("points", "start", "end", "domain"):
                out[k] = _subst_num(v, env)
            elif k == "items":
                out[k] = _items(v, env, {})
            else:
                out[k] = v
        return out
    return item


def _subst_num(v: Any, env: dict[str, float]) -> Any:
    if isinstance(v, list):
        return [_subst_num(x, env) for x in v]
    return _num(v, env)


def _items(items: list[dict], env: dict[str, float], params: dict[str, Any]) -> list[dict]:
    out = []
    for item in items:
        cond = item.get("if")
        if cond and any(params.get(k) not in vals for k, vals in cond.items()):
            continue
        rep = item.get("repeat")
        if rep:
            count = rep["count"]
            try:  # M3: a count that does not evaluate is a refused symbol, never a crash
                n = int(evaluate(count, env)) if isinstance(count, str) else int(count)
            except (ExprError, TypeError, ValueError, OverflowError) as err:
                raise SymbolError("repeat", f"count {count!r}: {err}") from None
            for i in range(n):
                local = {**env, rep["var"]: float(i)}
                out.append(_subst(item, local))
        else:
            out.append(_subst(item, env))
    return out


def _mirror(item: dict) -> dict:
    """Mirror a local drawing left-right (x -> -x)."""
    t = item["type"]
    out = dict(item)
    if t == "path":
        raise ValueError("a path cannot be mirrored")
    for k in _X:
        if k in out and isinstance(out[k], int | float):
            out[k] = -out[k]
    if t == "rect":
        out["x"] = item["x"] * -1 - item["w"]
    if t == "waves":
        out["x"] = -item["x"] - item["w"]
    if "points" in out:
        out["points"] = [[-p[0], p[1]] for p in out["points"]]
    if t == "arc":
        out["start"], out["end"] = 180 - item["end"], 180 - item["start"]
        out["head"] = {"end": "start", "both": "both", "none": "none"}.get(item.get("head", "end"))
        if out["head"] == "start":  # mirrored: the head moves to the other end
            out["start"], out["end"] = out["end"], out["start"]
            out["head"] = "end"
    if t == "group":
        out["items"] = [_mirror(c) for c in item["items"]]
    return out


def _clean(item: dict, uid: str, k: list[int], color: str | None, fill: str | None) -> dict:
    out = {key: v for key, v in item.items() if key not in _LIB_KEYS and key != "id"}
    k[0] += 1
    out["id"] = f"{uid[:24]}__{k[0]}"
    if color and out["type"] not in ("group",):
        out["color"] = color
    if fill and item.get("main"):
        out["fill"] = fill
    if out["type"] == "group":
        out["items"] = [_clean(c, uid, k, color, fill) for c in item["items"]]
    return out


def _transform(x: Any, y: Any, scale: float, rotate: float):
    rot = math.radians(rotate)
    cos, sin = math.cos(rot), math.sin(rot)

    def tr(ax: float, ay: float):
        lx, ly = ax * scale, ay * scale
        px, py = lx * cos - ly * sin, lx * sin + ly * cos
        return _add(x, px), _add(y, py)

    return tr


def _add(base: Any, delta: float) -> Any:
    delta = round(delta, 2)
    if isinstance(base, int | float):
        return round(base + delta, 2)
    if delta == 0:
        return base
    return f"({base}) + {delta}" if delta > 0 else f"({base}) - {-delta}"


# --- Expansion -------------------------------------------------------------------------------


def _symbol(ref: str, local: dict[str, dict], path: str) -> dict:
    if ref.startswith("lib:"):
        name = resolve(ref[4:])
        if name is None:
            near = ", ".join(f"lib:{s}" for s in suggestions(ref[4:]))
            hint = f" (close: {near})" if near else " (draw it freely or use header.symbols)"
            raise SymbolError(f"{path}.symbol", f"unknown library symbol {ref!r}{hint}")
        return library()[name]
    if ref not in local:
        raise SymbolError(f"{path}.symbol", f"unknown symbol {ref!r} (not in header.symbols)")
    return local[ref]


def _legacy_params(sym: dict, given: dict[str, Any]) -> dict[str, Any]:
    """L3: the parameters of a symbol merged into this one (`compat.params`: old parameter ->
    old value -> new parameters), so that a scenario written for the old name still expands.
    An old value without a mapping is dropped (the default drawing)."""
    legacy = sym.get("compat", {}).get("params", {})
    out = {k: v for k, v in given.items() if k not in legacy or k in sym.get("params", {})}
    for name, value in given.items():
        if name in legacy and name not in sym.get("params", {}):
            for k, v in legacy[name].get(str(value), {}).items():
                out.setdefault(k, v)
    return out


def expand_use(use: dict, local: dict[str, dict], path: str) -> dict:
    """The group a `use` element stands for (anchors in board coordinates)."""
    sym = _symbol(use.get("symbol", ""), local, path)
    params = _params(sym, _legacy_params(sym, use.get("params") or {}), path)
    env = {}
    for k, v in params.items():
        mapped = sym.get("params", {}).get(k, {}).get("values", {})
        if v in mapped:
            env[k] = float(mapped[v])
        elif isinstance(v, int | float):
            env[k] = float(v)
    items = _items(copy.deepcopy(sym["items"]), env, params)
    flip = bool(use.get("flip"))
    anchors = {}
    for name, (ax, ay) in sym.get("anchors", {}).items():
        anchors[name] = (_num(ax, env), _num(ay, env))
    # L3: a symbol merged into this one, used by its old name, keeps its old anchors (placed on
    # this drawing; not listed in the prompt)
    ref = str(use.get("symbol", ""))
    old = sym.get("compat", {}).get("anchors", {}).get(ref[4:]) if ref.startswith("lib:") else None
    if old:
        anchors = {name: (_num(ax, env), _num(ay, env)) for name, (ax, ay) in old.items()}
    if flip:
        try:
            items = [_mirror(i) for i in items]
        except ValueError as err:
            raise SymbolError(f"{path}.flip", str(err)) from None
        anchors = {k: (-a[0], a[1]) for k, a in anchors.items()}
    if len(items) > MAX_ITEMS:
        raise SymbolError(path, f"the symbol has {len(items)} drawings (at most {MAX_ITEMS})")
    k = [0]
    items = [_clean(i, use["id"], k, use.get("color"), use.get("fill")) for i in items]
    scale, rotate = float(use.get("scale", 1)), float(use.get("rotate", 0))
    tr = _transform(use.get("x", 0), use.get("y", 0), scale, rotate)
    group = {
        "type": "group",
        "id": use["id"],
        "items": items,
        "dx": use.get("x", 0),
        "dy": use.get("y", 0),
        "rotate": rotate,
        "scale": scale,
        "anchors": {n: list(tr(float(a[0]), float(a[1]))) for n, a in anchors.items()},
    }
    if "in" in use:  # cahier: the figure it is drawn in
        group["in"] = use["in"]
    if isinstance(sym.get("name"), str):  # D1: which symbol it is (the circuit check)
        group["sym"] = sym["name"]
    if isinstance(use.get("of"), str):  # S13o: a piece of an engine (a crowd's person)
        group["of"] = use["of"]
    return group


def _walk_els(raw: Any, path: str):
    """(path, container, key) of every drawn element dict of a list of steps."""
    if not isinstance(raw, list):
        return
    for si, step in enumerate(raw):
        if not isinstance(step, dict):
            continue
        sp = f"steps[{si}]"
        beats = list(enumerate(step.get("beats") or []))
        groups = [(f"{sp}.beats", beats)]
        q = step.get("question")
        if isinstance(q, dict):
            groups.append((f"{sp}.question.solution", list(enumerate(q.get("solution") or []))))
        for prefix, bs in groups:
            for bi, beat in bs:
                if not isinstance(beat, dict):
                    continue
                for ai, action in enumerate(beat.get("do") or []):
                    if isinstance(action, dict) and isinstance(action.get("el"), dict):
                        yield f"{prefix}[{bi}].do[{ai}].el", action


def _anchor_table(els: list[dict]) -> dict[str, list]:
    table = {}
    for el in els:
        for name, pt in (el.get("anchors") or {}).items():
            table[f"{el['id']}.{name}"] = pt
    return table


def expand(raw_steps: Any, symbols: list[dict] | None, known: dict[str, list] | None = None):
    """Expand the `use` elements of raw steps in place; returns the new anchor table.

    `known`: anchors of earlier accepted steps (progressive generation).
    """
    local = {s["name"]: s for s in (symbols or []) if isinstance(s, dict) and "name" in s}
    table = dict(known or {})
    found = list(_walk_els(raw_steps, ""))
    for path, action in found:
        el = action["el"]
        if el.get("type") == "use" and "id" in el:
            action["el"] = expand_use(el, local, path)
            table.update(_anchor_table([action["el"]]))
    for path, action in found:
        _resolve_ends(action["el"], table, path)
    return table


def _resolve_ends(el: dict, table: dict[str, list], path: str) -> None:
    at = el.get("at")
    if isinstance(at, dict) and isinstance(at.get("near"), str) and at["near"] in table:
        x, y = table[at["near"]]  # an anchor point: placed next to that point
        at["near"] = at["near"].partition(".")[0]
        at["box"] = [x, y, 0, 0]
    for key, (kx, ky) in (("from", ("x1", "y1")), ("to", ("x2", "y2"))):
        ref = el.get(key)
        if isinstance(ref, str):
            if ref not in table:
                raise SymbolError(f"{path}.{key}", f"unknown anchor {ref!r}")
            el[kx], el[ky] = table[ref]
            del el[key]
    for i, child in enumerate(el.get("items") or []):
        if isinstance(child, dict):
            _resolve_ends(child, table, f"{path}.items[{i}]")


def anchors_of(steps) -> dict[str, list]:
    """Anchor table of accepted (validated) steps."""
    table = {}
    for step in steps:
        for beats in (step.beats, step.question.solution if step.question else []):
            for beat in beats:
                for action in beat.do:
                    el = getattr(action, "el", None)
                    if el is not None and getattr(el, "anchors", None):
                        for name, pt in el.anchors.items():
                            table[f"{el.id}.{name}"] = list(pt)
    return table


def expand_symbol_def(sym: dict, params: dict[str, Any] | None = None) -> dict:
    """A library symbol drawn at the origin (preview page, tests)."""
    use = {"type": "use", "id": "s", "symbol": "lib:" + sym["name"], "x": 0, "y": 0}
    if params:
        use["params"] = params
    return expand_use(use, {}, "symbol")


# --- Catalogue (dev page /dev/symboles) --------------------------------------------------------

PERSON_VARIANTS = [
    {"age": a, "posture": p, "expression": e, "accessoire": c}
    for a, p, e, c in [
        ("enfant", "debout", "content", "casquette"),
        ("jeune", "marche", "neutre", "sac"),
        ("adulte", "montre", "surpris", "aucun"),
        ("adulte", "assis", "triste", "livre"),
        ("age", "debout", "content", "canne"),
    ]
]


def catalogue() -> list[dict[str, Any]]:
    """Every library symbol drawn at the origin with its default parameters (and a few
    variants for the parametrized character), its anchors and its metadata."""
    from . import colors as co

    out = []
    for name, sym in library().items():
        variants = PERSON_VARIANTS if name == "personnage" else [{}]
        drawn = []
        for params in variants:
            group = expand_symbol_def(sym, params)
            dark: dict[str, dict[str, str]] = {}
            for item in group["items"]:
                for field in ("color", "fill"):
                    if field in item:
                        need = co.STROKE_MIN if field == "color" else None
                        version = co.dark_version(item[field], need)
                        if version.lower() != item[field].lower():
                            dark.setdefault(item["id"], {})[field] = version
            label = ", ".join(str(v) for v in params.values())
            drawn.append({"label": label, "group": group, "dark": dark})
        meta = {k: sym[k] for k in _META if k in sym and k not in ("items", "anchors")}
        out.append({**meta, "domain": sym["domain"], "variants": drawn})
    return out
