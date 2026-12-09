"""Medicine symbol library (bloc H): every parameter value expands to a valid group."""

import pytest

from app.scenario.library import MAX_ITEMS, expand_symbol_def, library
from app.scenario.models import Group

EMBLEM_REDS = ("#FF0000", "#E30613", "#ED1C24")
MED = {n: s for n, s in library().items() if s["domain"] == "medecine"}


def _variants(sym):
    out = [{}]
    for k, p in sym.get("params", {}).items():
        out += [{k: c} for c in p.get("choices", [])]
        out += [{k: p[m]} for m in ("min", "max") if m in p]
    return out


def test_medicine_library_is_loaded():
    assert len(MED) >= 50


@pytest.mark.parametrize("name", sorted(MED))
def test_every_variant_expands(name):
    sym = MED[name]
    assert len(sym["anchors"]) <= 12
    for params in _variants(sym):
        group = expand_symbol_def(sym, params)
        assert 0 < len(group["items"]) <= MAX_ITEMS
        Group.model_validate(group)


def test_no_protected_emblem_colors_on_white_cross():
    # no red-cross shape: a red fill is never drawn as two crossing bars
    for name, sym in MED.items():
        reds = [
            i
            for i in sym["items"]
            if i.get("type") == "rect" and str(i.get("fill", "")).upper() in EMBLEM_REDS
        ]
        assert len(reds) < 2, name
