"""Forced format (S08k): the JSON schema of one answer of the lesson « au fil », for the
structured outputs of the Anthropic API (`output_config.format`, json_schema).

The schema is exported from the Pydantic models (`Step`, `PlanItem`) and simplified to what the
API accepts (docs: platform.claude.com, « Structured outputs », JSON Schema limitations and
complexity limits):

- removed (the validator keeps checking them): numeric bounds (`minimum`, `maximum`…), string
  lengths, `pattern`, array lengths (`maxItems`, `minItems` above 1), `default`, `discriminator`;
- `oneOf` becomes `anyOf`; `Optional[X]` (`anyOf [X, null]`) becomes `X`, the field stays
  optional (left out = null);
- every object gets `additionalProperties: false`;
- complexity limits of the API: at most 24 optional parameters and 16 unions in the whole
  schema, no recursion. Above them, whole definitions are **collapsed**: the field holds the
  definition's JSON as a string (`"description": "JSON …"`), decoded by `decode()` before
  validation. The biggest definitions go first (the actions of a beat, the question…).

`answer_schema()` gives the schema; `collapsed()` the definitions that had to be collapsed
(documented in docs/ETAT.md, « À décider »).
"""

import copy
import json
from functools import lru_cache
from typing import Any, Literal

from pydantic import BaseModel, Field

from app.scenario.models import PlanItem, Step

MAX_OPTIONAL = 24
MAX_UNIONS = 16
JSON_MARK = "JSON "  # description of a collapsed field
_DROP = {
    "minimum",
    "maximum",
    "exclusiveMinimum",
    "exclusiveMaximum",
    "multipleOf",
    "minLength",
    "maxLength",
    "maxItems",
    "pattern",
    "default",
    "discriminator",
    "examples",
    "title",
    "uniqueItems",
}


# R7: fields optional for the scenario (old lessons) but always written in a forced answer: the
# genre of a question (the limit of 24 optional parameters is reached)
_REQUIRED = {"Question": ("genre",)}


class FilAnswer(BaseModel):
    """One answer of the lesson « au fil »: the next step, and the plan when it changes."""

    step: Step
    plan: list[PlanItem] | None = Field(None, description="the whole plan, only when it changes")
    # S13c: « Explique-moi autrement »: the approach taken (a second request avoids it)
    approche: Literal["analogie", "schema", "exemple_chiffre", "petites_etapes"] | None = Field(
        None, description="only for a mini-step « Autrement »: the approach taken"
    )


def _clean(node: Any) -> Any:
    if isinstance(node, list):
        return [_clean(x) for x in node]
    if not isinstance(node, dict):
        return node
    out: dict[str, Any] = {}
    for key, value in node.items():
        if key in _DROP:
            continue
        if key == "minItems":
            if value in (0, 1):
                out[key] = value
            elif value:
                out[key] = 1
            continue
        if key == "oneOf":
            key = "anyOf"
        if key in ("properties", "$defs") and isinstance(value, dict):
            out[key] = {name: _clean(v) for name, v in value.items()}  # names kept as is
            continue
        out[key] = _clean(value)
    # Optional[X]: anyOf [X, null] -> X (the field is simply left out)
    alts = out.get("anyOf")
    if isinstance(alts, list):
        alts = [a for a in alts if a != {"type": "null"}]
        if len(alts) == 1:
            out.pop("anyOf")
            out.update(alts[0])
        else:
            out["anyOf"] = alts
    if out.get("type") == "object" or "properties" in out:
        out["type"] = "object"
        out.setdefault("properties", {})
        out["additionalProperties"] = False
    return out


def _refs(node: Any) -> set[str]:
    found: set[str] = set()
    if isinstance(node, dict):
        ref = node.get("$ref")
        if isinstance(ref, str):
            found.add(ref.rsplit("/", 1)[-1])
        for v in node.values():
            found |= _refs(v)
    elif isinstance(node, list):
        for v in node:
            found |= _refs(v)
    return found


def _own_cost(node: Any) -> tuple[int, int]:
    """(optional parameters, unions) written in this node, refs not followed."""
    opt = uni = 0
    if isinstance(node, dict):
        if isinstance(node.get("anyOf"), list):
            uni += 1
        props = node.get("properties")
        if isinstance(props, dict):
            opt += len(set(props) - set(node.get("required", [])))
        for v in node.values():
            o, u = _own_cost(v)
            opt, uni = opt + o, uni + u
    elif isinstance(node, list):
        for v in node:
            o, u = _own_cost(v)
            opt, uni = opt + o, uni + u
    return opt, uni


def _reachable(root: dict, defs: dict) -> set[str]:
    seen: set[str] = set()
    todo = list(_refs(root))
    while todo:
        name = todo.pop()
        if name in seen or name not in defs:
            continue
        seen.add(name)
        todo += _refs(defs[name])
    return seen


def _cost(root: dict, defs: dict) -> tuple[int, int]:
    opt, uni = _own_cost(root)
    for name in _reachable(root, defs):
        o, u = _own_cost(defs[name])
        opt, uni = opt + o, uni + u
    return opt, uni


def _recursive(defs: dict) -> set[str]:
    return {n for n in defs if n in _reachable(defs[n], defs)}


def _collapse(node: Any, name: str) -> Any:
    """Every reference to `name` becomes a string holding its JSON."""
    if isinstance(node, list):
        return [_collapse(x, name) for x in node]
    if not isinstance(node, dict):
        return node
    if node.get("$ref", "").rsplit("/", 1)[-1] == name:
        return {"type": "string", "description": f"{JSON_MARK}{name} (section 2 du prompt)"}
    return {k: _collapse(v, name) for k, v in node.items()}


def _order(root: dict, defs: dict) -> list[str]:
    """Definitions in breadth-first order from the root (the envelope first)."""
    order: list[str] = []
    todo = sorted(_refs(root))
    while todo:
        name = todo.pop(0)
        if name in order or name not in defs:
            continue
        order.append(name)
        todo += sorted(_refs(defs[name]))
    return order


def _merge(node: Any) -> Any:
    """Collapsed alternatives of one `anyOf` become a single JSON string."""
    if isinstance(node, list):
        return [_merge(x) for x in node]
    if not isinstance(node, dict):
        return node
    node = {k: _merge(v) for k, v in node.items()}
    alts = node.get("anyOf")
    if isinstance(alts, list):
        mark = [a for a in alts if str(a.get("description", "")).startswith(JSON_MARK)]
        if len(mark) > 1:
            names = " | ".join(a["description"][len(JSON_MARK) :].split(" (")[0] for a in mark)
            merged = {"type": "string", "description": f"{JSON_MARK}{names} (section 2 du prompt)"}
            rest = [a for a in alts if a not in mark] + [merged]
            node.pop("anyOf")
            if len(rest) == 1:
                node.update(rest[0])
            else:
                node["anyOf"] = rest
    return node


def _with(root: dict, defs: dict, kept: set[str]) -> tuple[dict, dict]:
    """The schema where every definition outside `kept` is collapsed."""
    for name in defs:
        if name not in kept:
            root = _collapse(root, name)
    out = {}
    for name in kept:
        node = defs[name]
        for other in defs:
            if other not in kept:
                node = _collapse(node, other)
        out[name] = _merge(node)
    return _merge(root), out


def _build() -> tuple[dict, tuple[str, ...]]:
    """Top-down: the definitions are expanded in breadth-first order while the schema stays
    within the API limits; the others are collapsed (JSON strings)."""
    raw = _clean(FilAnswer.model_json_schema(ref_template="#/$defs/{model}"))
    defs: dict[str, Any] = raw.pop("$defs", {})
    for name, fields in _REQUIRED.items():  # R7: always written, never an optional parameter
        if name in defs:
            defs[name]["required"] = sorted({*defs[name].get("required", []), *fields})
    recursive = _recursive(defs)
    kept: set[str] = set()
    for name in _order(raw, defs):
        if name in recursive:
            continue
        root, part = _with(raw, defs, kept | {name})
        if name not in _reachable(root, part):
            continue  # only under a collapsed definition
        opt, uni = _cost(root, part)
        if opt <= MAX_OPTIONAL and uni <= MAX_UNIONS:
            kept.add(name)
    root, part = _with(raw, defs, kept)
    live = _reachable(root, part)
    if live:
        root["$defs"] = {k: part[k] for k in sorted(live)}
    gone = tuple(n for n in _order(raw, defs) if n not in kept)
    return root, gone


@lru_cache
def _built() -> tuple[str, tuple[str, ...]]:
    schema, gone = _build()
    return json.dumps(schema, ensure_ascii=False, sort_keys=True), gone


def answer_schema() -> dict[str, Any]:
    """The schema sent with `output_config.format` (same bytes each call: cached by the API)."""
    return json.loads(_built()[0])


def collapsed() -> tuple[str, ...]:
    """Definitions sent as JSON strings (too complex for the API)."""
    return _built()[1]


def schema_cost(schema: dict[str, Any]) -> tuple[int, int]:
    """(optional parameters, unions) of a schema, each definition counted once."""
    schema = copy.deepcopy(schema)
    defs = schema.pop("$defs", {})
    return _cost(schema, defs)


def decode(value: Any, schema: dict[str, Any] | None = None, defs: dict | None = None) -> Any:
    """The answer with every collapsed field (a JSON string) parsed back into JSON; a string
    that is not valid JSON is left as is (the validator will refuse it)."""
    if schema is None:
        schema = answer_schema()
    if defs is None:
        defs = schema.get("$defs", {})
    ref = schema.get("$ref")
    if isinstance(ref, str):
        schema = defs.get(ref.rsplit("/", 1)[-1], {})
    if isinstance(value, str) and str(schema.get("description", "")).startswith(JSON_MARK):
        try:
            return json.loads(value)
        except ValueError:
            return value
    if isinstance(value, dict) and "properties" in schema:
        props = schema["properties"]
        return {k: decode(v, props[k], defs) if k in props else v for k, v in value.items()}
    if isinstance(value, list) and isinstance(schema.get("items"), dict):
        return [decode(v, schema["items"], defs) for v in value]
    if "anyOf" in schema and isinstance(value, dict | list | str):
        for alt in schema["anyOf"]:
            out = decode(value, alt, defs)
            if out is not value:
                return out
    return value
