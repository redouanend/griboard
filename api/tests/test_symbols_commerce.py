"""Commerce and management symbol library (lib-commerce): every symbol expands for every choice
of its parameters, stays within the format limits and keeps its metadata."""

import itertools
import json
from pathlib import Path

import pytest

from app.scenario.library import MAX_ITEMS, expand_symbol_def, library
from app.scenario.models import Group

FILE = Path(__file__).parents[1] / "app" / "scenario" / "symbols" / "commerce.json"
NAMES = [s["name"] for s in json.loads(FILE.read_text(encoding="utf-8"))["symbols"]]


def _variants(sym):
    """Default parameters, plus every combination of the choice parameters and the bounds of the
    numeric ones (one at a time)."""
    spec = sym.get("params", {})
    choices = {k: p["choices"] for k, p in spec.items() if "choices" in p}
    out = [dict(zip(choices, combo, strict=True)) for combo in itertools.product(*choices.values())]
    for k, p in spec.items():
        if "min" in p:
            out += [{k: p["min"]}, {k: p["max"]}]
    return out or [{}]


def test_commerce_file_is_loaded_with_its_domain():
    lib = library()
    assert len(NAMES) >= 60
    assert all(lib[n]["domain"] == "commerce-gestion" for n in NAMES)


@pytest.mark.parametrize("name", NAMES)
def test_commerce_symbol_expands_for_every_parameter(name):
    sym = library()[name]
    assert sym["source"] == "Griboard" and sym["priority"] in ("P1", "P2", "P3")
    assert sym["alias"]["fr"] and sym["alias"]["en"] and sym["doc"]
    assert 1 <= len(sym["anchors"]) <= 12
    for params in _variants(sym):
        group = expand_symbol_def(sym, params)
        assert 1 <= len(group["items"]) <= MAX_ITEMS
        Group.model_validate(group)
        for x, y in group["anchors"].values():
            assert abs(x) < 2000 and abs(y) < 2000, (name, params)
