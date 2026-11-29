"""Symbols, new primitives, dark fills, minus sign, word subscripts (S05b)."""

import copy
import json
from pathlib import Path

import pytest

from app.scenario import colors as co
from app.scenario.library import catalogue, library
from app.scenario.models import Group, typography
from app.scenario.shapes import ROUGH, drawing_ink
from app.scenario.validate import validate_scenario

EX = Path(__file__).parents[1] / "app" / "scenario" / "exemples"


def ex(name="cone"):
    return json.loads((EX / f"{name}.json").read_text(encoding="utf-8"))


def first_beat(raw):
    return raw["steps"][0]["beats"][0]["do"]


def test_library_symbols_have_metadata_and_expand():
    lib = library()
    assert len(lib) >= 30
    for name, sym in lib.items():
        for key in ("alias", "source", "licence", "priority", "items"):
            assert key in sym, (name, key)
        assert sym["priority"] in ("P1", "P2", "P3")
        assert sym["alias"]["fr"] and sym["alias"]["en"]
    for entry in catalogue():
        for v in entry["variants"]:
            Group.model_validate(v["group"])  # same format as the scenario


def test_no_duplicate_keys_in_library_files():
    def hook(pairs):
        keys = [k for k, _ in pairs]
        assert len(keys) == len(set(keys)), keys
        return dict(pairs)

    for f in (EX.parent / "symbols").glob("*.json"):
        json.loads(f.read_text(encoding="utf-8"), object_pairs_hook=hook)


def test_use_is_expanded_with_anchors_and_params():
    raw = ex()
    first_beat(raw).append(
        {
            "do": "draw",
            "el": {
                "type": "use",
                "id": "truss",
                "symbol": "lib:poutre_treillis",
                "x": 700,
                "y": 760,
                "params": {"L": 200, "n": 4},
            },
        }
    )
    first_beat(raw).append(
        {
            "do": "draw",
            "el": {
                "type": "dimension",
                "id": "span",
                "from": "truss.left_top",
                "to": "truss.right_top",
                "offset": 20,
            },
        }
    )
    raw["steps"][0]["overlaps"].append({"ids": ["span", "truss"], "why": "cote de la poutre"})
    report = validate_scenario(raw)
    assert not [e for e in report.errors if "truss" in e.ids or "span" in e.ids], report.errors
    els = {a.el.id: a.el for a in report.scenario.steps[0].beats[0].do if hasattr(a, "el")}
    assert els["truss"].type == "group" and len(els["truss"].items) == 5  # frame + 4 panels
    assert els["truss"].anchors["right_top"] == (900, 760)
    assert (els["span"].x1, els["span"].x2) == (700, 900)


def test_unknown_symbol_param_or_anchor_is_a_schema_error():
    for el, msg in (
        ({"type": "use", "id": "u", "symbol": "lib:nope", "x": 1, "y": 1}, "unknown library"),
        (
            {"type": "use", "id": "u", "symbol": "lib:poutre", "x": 1, "y": 1, "params": {"z": 1}},
            "unknown parameter",
        ),
        (
            {
                "type": "use",
                "id": "u",
                "symbol": "lib:personnage",
                "x": 1,
                "y": 1,
                "params": {"age": "centenaire"},
            },
            "choose one of",
        ),
        ({"type": "guide", "id": "g", "from": "u.top", "x2": 1, "y2": 1}, "unknown anchor"),
    ):
        raw = ex()
        first_beat(raw).append({"do": "draw", "el": el})
        report = validate_scenario(raw)
        assert not report.ok and msg in str(report.errors[0]), report.errors


def test_scenario_symbol_is_drawn_once_and_reused():
    raw = ex()
    raw["header"]["symbols"] = [
        {
            "name": "flag",
            "items": [
                {"type": "line", "id": "pole", "x1": 0, "y1": 0, "x2": 0, "y2": -40},
                {"type": "polygon", "id": "cloth", "points": [[0, -40], [24, -32], [0, -24]]},
            ],
            "anchors": {"top": [0, -40]},
        }
    ]
    for i, x in enumerate((640, 720)):
        first_beat(raw).append(
            {
                "do": "draw",
                "el": {
                    "type": "use",
                    "id": f"f{i}",
                    "symbol": "flag",
                    "x": x,
                    "y": 790,
                    "flip": i == 1,
                },
            }
        )
    report = validate_scenario(raw)
    assert report.ok, report.errors
    groups = [
        a.el
        for a in report.scenario.steps[0].beats[0].do
        if getattr(a, "el", None) and a.el.id in ("f0", "f1")
    ]
    assert groups[1].items[1].points[1][0] == -24  # mirrored


def test_hand_drawn_margin_is_added_to_strokes():
    from app.scenario.models import Line

    line = Line.model_validate(
        {"type": "line", "id": "l", "x1": 0, "y1": 0, "x2": 10, "y2": 0, "width": 4}
    )
    ink = drawing_ink(line, lambda v: v, lambda a: None)
    assert ink.segs[0][4] == 2 + ROUGH


def test_guide_may_touch_what_it_links():
    raw = ex()
    beat = raw["steps"][1]["beats"][1]["do"]
    guide = next(a["el"] for a in beat if a.get("el", {}).get("id") == "level")
    guide["links"] = []
    report = validate_scenario(copy.deepcopy(raw))
    assert any("level" in e.ids for e in report.errors)


@pytest.mark.parametrize("color", ["#FFD24D", "#FFF4C2", "#F5B041", "#1D3557", "#AED6F1"])
def test_dark_fill_keeps_hue_and_saturation_at_medium_lightness(color):
    lab_l, c, h = co.to_oklch(co.parse_hex(color))
    dl, dc, dh = co.to_oklch(co.parse_hex(co.dark_fill(color)))
    lo, hi = co.FILL_DARK_L
    assert lo - 0.01 <= dl <= hi + 0.01
    if c > 0.03:
        assert abs(dh - h) < 0.05
        assert dc / dl == pytest.approx(c / lab_l, rel=0.2)  # saturation kept


def test_true_minus_sign():
    assert typography("pente = -4,0 (-3)") == "pente = \u22124,0 (\u22123)"
    assert typography("{{-x}} et $-1$ et a-3") == "{{-x}} et $-1$ et a-3"
    from app.scenario.expr import format_value

    assert format_value(-1.5, 1) == "\u22121,5"


def test_word_subscript_is_fixed_and_reported():
    raw = ex("pont")
    for s in raw["steps"]:
        for b in s["beats"]:
            for a in b.get("do", []):
                if a.get("el", {}).get("id") == "f_max":
                    a["el"]["tex"] = a["el"]["tex"].replace(r"M_{\text{max}}", "M_{max}")
    report = validate_scenario(copy.deepcopy(raw))
    assert [f.id for f in report.fixes] == ["f_max"] and "subscript" in report.fixes[0].msg
    report = validate_scenario(raw, fix=False)
    assert any(e.type == "tex" and "subscript" in e.msg for e in report.errors)
