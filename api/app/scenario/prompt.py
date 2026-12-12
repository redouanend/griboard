"""Generated parts of the scenario system prompt (docs/PROMPT_SCENARIO.md).

Two blocks are written by the code between markers, so that the prompt follows the format
and the library without hand copying (the CI checks they are up to date):

- `index`: a compact signature of every element (from the Pydantic models: field names,
  `?` = optional, choices), then the built-in symbols (`lib:` names, French aliases,
  parameters with their choices or bounds, anchor points, where the origin is, and the
  extent of the drawing around the origin at scale 1 with the default parameters, measured
  by the validator, so the model can leave room around a symbol). No other geometry.
- `exemples`: the annexed example scenarios, one header line then one line per beat.

`uv run python -m app.scenario.cli index [--write | --check]`.
"""

import json
import math
import re
import types
import typing
from functools import lru_cache
from pathlib import Path
from typing import Any

from pydantic import BaseModel

from . import models
from .library import PICTO_DOMAIN, library, library_files

REPO = Path(__file__).resolve().parents[3]
PROMPT_FILE = REPO / "docs" / "PROMPT_SCENARIO.md"
EXAMPLES_DIR = Path(__file__).parent / "exemples"
# the annexed examples (v5, cahier): an animated exercise and an engines + QCM notion
PROMPT_EXAMPLES = ("reservoir", "probas-cahier")

# fields filled by the code (never written), and the common fields given once in the prompt
# `in` (cahier only) is left to the cahier prompt (v5): the pages prompt does not list it
# fit (S08l), shift (S08o): set by the code
# points_to (SN3): set by the code (the text of an `annotate`)
_HIDDEN = {"type", "of", "anchors", "box", "in_", "fit", "shift", "points_to", "sym"}  # D1: sym
_HIDDEN_ACTION = {"pieces", "blank"}  # set by the code (engine pieces; X1: a blank zone)
_COMMON = {"color", "role", "width", "dash", "fill", "fill_opacity", "fill2", "hatch"}
# models shown by a short name defined in the prompt
_SHORT = {"Check": "check", "InZone": "place", "Anchor": "place", "Center": "place"}
# L1: the symbol files listed in the fixed index of the prompt (with the `pictos` line); the
# other files (one per domain: electricite, medecine...) are listed only in the lessons of
# their domain (`domain_index()`, sent after the cached base)
BASE_FILES = ("general", "genie-civil")
# chars per token, for the estimates (French text and JSON on the Claude tokenizer: 3 to 3.5)
CHARS_PER_TOKEN = 3.2


def estimate_tokens(text: str) -> int:
    return math.ceil(len(text) / CHARS_PER_TOKEN)


# --- Signatures of the elements ---------------------------------------------------------


def _strip(tp: Any) -> Any:
    while typing.get_origin(tp) is typing.Annotated:
        tp = typing.get_args(tp)[0]
    return tp


def _is_model(tp: Any) -> bool:
    tp = _strip(tp)
    return isinstance(tp, type) and issubclass(tp, BaseModel)


def _type(tp: Any, depth: int) -> str:
    tp = _strip(tp)
    origin = typing.get_origin(tp)
    if origin is typing.Literal:
        vals = [str(a) if a != "" else '""' for a in typing.get_args(tp)]
        return (" / " if any("|" in v for v in vals) else "|").join(vals)
    if origin in (typing.Union, types.UnionType):
        args = [a for a in typing.get_args(tp) if a is not type(None)]
        if len(args) > 3 and all(_is_model(a) for a in args):
            return "dessin"
        names = [_type(a, depth) for a in args]
        if set(names) == {"n", "str"}:
            return "n|expr"
        if "PartRef" in names or set(names) == {"str"}:
            return "str"
        return "|".join(dict.fromkeys(names))
    if origin in (list, tuple):
        args = [a for a in typing.get_args(tp) if a is not Ellipsis]
        inner = (
            ", ".join(_type(a, depth) for a in args) if origin is tuple else _type(args[0], depth)
        )
        return f"[{inner}]" if origin is tuple else f"[{inner}…]"
    if origin is dict:
        return "{nom: valeur}"
    if _is_model(tp):
        if tp.__name__ in _SHORT:
            return _SHORT[tp.__name__]
        return _fields(tp, depth + 1) if depth < 2 else tp.__name__
    if tp in (float, int):
        return "n" if tp is float else "int"
    if tp is bool:
        return "bool"
    if tp is str:
        return "str"
    if isinstance(tp, typing.ForwardRef) or isinstance(tp, str):
        return "dessin"
    return getattr(tp, "__name__", str(tp))


def _code_only(field) -> bool:
    """A field kept out of the JSON Schema (`SkipJsonSchema`): never shown to the model."""
    return any(type(m).__name__ == "SkipJsonSchema" for m in field.metadata)


def _fields(model: type[BaseModel], depth: int = 0) -> str:
    out = []
    for name, field in model.model_fields.items():
        if name in _HIDDEN or (depth == 0 and (name in _COMMON or name == "id")):
            continue
        if _code_only(field):  # R9: written by the code only (a list's `start`)
            continue
        opt = "" if field.is_required() else "?"
        out.append(f"{field.alias or name}{opt}: {_type(field.annotation, depth)}")
    return "{" + ", ".join(out) + "}"


def _element_models() -> list[type[BaseModel]]:
    union = _strip(models.Element)
    return [m for m in typing.get_args(union) if m.__name__ not in ("Group",)] + [models.Group]


def element_index() -> list[str]:
    lines = []
    for model in _element_models():
        kind = typing.get_args(model.model_fields["type"].annotation)[0]
        tag = " (forme pleine)" if issubclass(model, models._Filled) else ""
        lines.append(f"- `{kind}`{tag} {_fields(model)}")
    return lines


# --- Built-in symbols -------------------------------------------------------------------


def _param(name: str, p: dict) -> str:
    if "choices" in p:
        return f"{name}: {'|'.join(map(str, p['choices']))} ({p['default']})"
    return f"{name}: {p['min']}–{p['max']} ({p['default']})"


def _origin(doc: str) -> str:
    m = re.search(r"origine\s*(?:=|au|à)\s*([^;.]+)", doc or "")
    if not m:
        return ""
    text = m.group(0).split(" ", 1)[1].strip()
    # "(origine = haut)" in a doc: the closing parenthesis is not part of the origin
    while text.endswith(")") and text.count(")") > text.count("("):
        text = text[:-1].rstrip()
    return f" ; origine {text}"


def symbol_extents(names: list[str] | None = None) -> dict[str, tuple[int, int, int, int]]:
    """Ink box (x0, x1, y0, y1) of every built-in symbol (or of `names`) around its origin,
    scale 1, default parameters, as the validator measures it (rounded to the pixel)."""
    from .check import validate_scenario as check_scenario
    from .validate import _Pass, _Shared

    names = sorted(library() if names is None else names)
    out: dict[str, tuple[int, int, int, int]] = {}
    ox, oy = 800, 450
    for start in range(0, len(names), 18):  # at most 20 steps per scenario
        chunk = names[start : start + 18]
        plan, steps = [], []
        for i, name in enumerate(chunk):
            do: list[dict] = [
                {
                    "do": "draw",
                    "el": {"type": "use", "id": f"u{i}", "symbol": f"lib:{name}", "x": ox, "y": oy},
                }
            ]
            if i:
                do.insert(0, {"do": "erase", "ids": [f"u{i - 1}"]})
            plan.append({"id": f"s{i + 1}", "title": name, "kind": "explain", "dur": 10})
            step = {"id": f"s{i + 1}", "kind": "explain", "beats": [{"say": "Voici.", "do": do}]}
            if i == 0:
                step["board"] = {"id": "b1"}
            steps.append(step)
        raw = {
            "header": {
                "version": 1,
                "lang": "fr",
                "title": "Emprises",
                "mode": "notion",
                "plan": plan,
            },
            "steps": steps,
        }
        p = _Pass(check_scenario(raw, complete=True), 0, _Shared())
        for i, name in enumerate(chunk):
            d = p.drawn[f"u{i}"]
            ink = p.ink(f"u{i}", dict(d.values or {}), d.step, d.beat)
            b = ink.bbox if ink else None
            if b is not None:
                out[name] = (
                    round(b.x - ox),
                    round(b.x + b.w - ox),
                    round(b.y - oy),
                    round(b.y + b.h - oy),
                )
    return out


def _symbol_lines(names: list[str]) -> list[str]:
    """The detailed lines of these symbols, grouped under their domain."""
    lib = library()
    extents = symbol_extents(names)
    lines, domain = [], None
    for name in sorted(names, key=lambda n: (lib[n]["domain"], n)):
        sym = lib[name]
        if sym["domain"] != domain:
            domain = sym["domain"]
            lines.append(f"**{domain}**")
        alias = ", ".join(a for a in sym.get("alias", {}).get("fr", []) if a != name)
        params = "; ".join(_param(k, v) for k, v in sym.get("params", {}).items())
        anchors = ", ".join(sym.get("anchors", {}))
        parts = [f"- `lib:{name}`"]
        if alias:
            parts.append(f"({alias})")
        if params:
            parts.append(f"— {params}")
        if anchors:
            parts.append(f"— accroches : {anchors}")
        extent = ""
        if name in extents:
            x0, x1, y0, y1 = extents[name]
            extent = f" ; emprise x {x0}..{x1}, y {y0}..{y1}"
        lines.append(" ".join(parts) + _origin(sym.get("doc", "")) + extent)
    return lines


def symbol_index() -> list[str]:
    """The fixed index of the prompt: the base files (BASE_FILES), then the pictogram rule.
    The other files are left out, however many there are (L1: see `domain_index()`)."""
    files = library_files()
    names = [n for stem in BASE_FILES for n in files.get(stem, [])]
    names = [n for n in names if library()[n]["domain"] != PICTO_DOMAIN]
    return _symbol_lines(names) + picto_index()


def domain_files() -> list[str]:
    """The symbol files a lesson may add to its prompt (neither base nor pictograms)."""
    lib = library()
    return [
        stem
        for stem, names in library_files().items()
        if stem not in BASE_FILES and not any(lib[n]["domain"] == PICTO_DOMAIN for n in names)
    ]


@lru_cache(maxsize=32)
def _domain_block(stem: str) -> str:
    names = library_files().get(stem, [])
    if not names:
        return ""
    return "\n".join([f"### Symboles `lib:` du domaine {stem}", *_symbol_lines(names)])


def domain_index(domains: tuple[str, ...] | list[str]) -> str:
    """L1: the detailed list (same format as the base index) of the symbols of `domains`
    (file stems); base, pictogram and absent files are skipped. Empty when none is left."""
    allowed = set(domain_files())
    blocks = []
    for stem in dict.fromkeys(domains):
        if stem in allowed and (block := _domain_block(stem)):
            blocks.append(block)
    if not blocks:
        return ""
    head = (
        "## Symboles du domaine de cette leçon\n\nEn plus de l'index ci-dessus, ces symboles "
        "`lib:` (même format) conviennent à la matière de cette leçon, **seulement pour "
        "l'objet qu'ils représentent** (un routeur pour un routeur) : jamais par image (pas de "
        "clé USB pour un arbre de décision, ni de pile pour une fleur) ; sinon des formes "
        "simples dessinées (un petit arbre, des points et leurs voisins) ou rien."
    )
    return "\n\n".join([head, *blocks]) + "\n"


def picto_index() -> list[str]:
    """The pictograms in two lines: the naming rule and the parameters (no list of names, no
    defaults: an unknown word or parameter is refused with the close names)."""
    pictos = {n: s for n, s in library().items() if s["domain"] == PICTO_DOMAIN}
    if not pictos:
        return []

    def short(name: str, p: dict) -> str:
        return f"{name}: {'|'.join(map(str, p['choices']))}" if "choices" in p else name

    params = [
        f"{name}({', '.join(short(k, v) for k, v in sym['params'].items())})"
        for name, sym in sorted(pictos.items())
        if sym.get("params")
    ]
    return [
        f"**{PICTO_DOMAIN}** (pictogrammes, absents de cette liste) : `lib:<mot>`, mot français "
        "sans accent, `_` entre les mots (`lib:chien`, `lib:goutte_d_eau`) ; mot inconnu refusé "
        "avec les noms proches. ≈ 100 px ; accroches `center`, `top`, `ground` ou `bottom`. "
        "Paramètres : " + " ; ".join(params) + ".",
    ]


def action_index() -> list[str]:
    lines = []
    for model in typing.get_args(_strip(models.Action)):
        kind = "|".join(typing.get_args(model.model_fields["do"].annotation))
        fields = {
            n: f for n, f in model.model_fields.items() if n != "do" and n not in _HIDDEN_ACTION
        }
        out = []
        for name, field in fields.items():
            opt = "" if field.is_required() else "?"
            out.append(f"{field.alias or name}{opt}: {_type(field.annotation, 1)}")
        lines.append(f"- `{kind}` {{{', '.join(out)}}}")
    return lines


def index_block() -> str:
    return "\n".join(
        [
            "### Éléments (`?` = facultatif, `n|expr` = nombre ou expression liée)",
            *element_index(),
            "",
            "### Actions (`do`)",
            *action_index(),
            "",
            "### Symboles `lib:` (paramètres : choix ou bornes (défaut))",
            *symbol_index(),
        ]
    )


# --- Annexed examples -------------------------------------------------------------------


def _one(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"))


def compact_scenario(raw: dict) -> str:
    """Header on one line, then each step with one line per beat (and per solution beat)."""
    out = ['{"header":' + _one(raw["header"]) + ',"steps":[']
    for i, step in enumerate(raw["steps"]):
        head = {k: v for k, v in step.items() if k not in ("beats", "question", "overlaps")}
        out.append(_one(head)[:-1] + ',"beats":[')
        out.extend(
            _one(b) + ("," if j < len(step["beats"]) - 1 else "")
            for j, b in enumerate(step["beats"])
        )
        tail = "]"
        if "question" in step:
            q = {k: v for k, v in step["question"].items() if k != "solution"}
            sol = step["question"].get("solution", [])
            out.append(tail + ',"question":' + _one(q)[:-1] + ',"solution":[')
            out.extend(_one(b) + ("," if j < len(sol) - 1 else "") for j, b in enumerate(sol))
            tail = "]}"
        if "overlaps" in step:
            tail += ',"overlaps":' + _one(step["overlaps"])
        out.append(tail + "}" + ("," if i < len(raw["steps"]) - 1 else ""))
    out.append("]}")
    return "\n".join(out)


def examples_block() -> str:
    parts = []
    for name in PROMPT_EXAMPLES:
        raw = json.loads((EXAMPLES_DIR / f"{name}.json").read_text(encoding="utf-8"))
        parts += [
            f"### Exemple « {raw['header']['title']} »",
            "```json",
            compact_scenario(raw),
            "```",
            "",
        ]
    return "\n".join(parts).rstrip()


# --- Markers in the prompt --------------------------------------------------------------

BLOCKS = {"index": index_block, "exemples": examples_block}


def _marker(name: str) -> tuple[str, str]:
    return (
        f"<!-- {name}:debut (généré : python -m app.scenario.cli index --write) -->",
        f"<!-- {name}:fin -->",
    )


def render(text: str) -> str:
    """The prompt with every generated block rewritten between its markers."""
    for name, build in BLOCKS.items():
        start, end = _marker(name)
        i, j = text.find(start), text.find(end)
        if i < 0 or j < i:
            raise ValueError(f"markers of block {name!r} not found in the prompt")
        text = text[: i + len(start)] + "\n" + build() + "\n" + text[j:]
    return text


def prompt_sizes(text: str) -> dict[str, int]:
    """Estimated tokens: whole prompt, and without the annexed examples."""
    start, end = _marker("exemples")
    i, j = text.find(start), text.find(end)
    without = text[:i] + text[j + len(end) :] if 0 <= i < j else text
    return {
        "chars": len(text),
        "tokens": estimate_tokens(text),
        "tokens_without_examples": estimate_tokens(without),
    }
