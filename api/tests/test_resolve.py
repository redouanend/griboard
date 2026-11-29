"""Resolved layout for the player (S04), its endpoint, and the expression fixtures."""

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.scenario import expr as ex
from app.scenario import fixtures
from app.scenario.layout import TEXT_PAD, content_size
from app.scenario.resolve import _words, resolve_layout, wrap
from app.scenario.validate import _Pass, _Shared, validate_scenario

EXAMPLES = Path(__file__).parents[1] / "app" / "scenario" / "exemples"
NAMES = ("cone", "pont", "gradient")


def load(name: str) -> dict:
    return json.loads((EXAMPLES / f"{name}.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def prepared() -> dict:
    out = {}
    for name in NAMES:
        report = validate_scenario(load(name))
        assert report.ok, report.to_dict()
        out[name] = (report.scenario, resolve_layout(report.scenario))
    return out


@pytest.mark.parametrize("name", NAMES)
def test_zone_boxes_are_the_validator_boxes(prepared, name):
    scenario, layout = prepared[name]
    p = _Pass(scenario, len(scenario.steps), _Shared())
    for el_id, box in p.boxes.items():
        got = layout["els"][el_id]["box"]
        assert got == pytest.approx([box.x, box.y, box.w, box.h], abs=0.01), el_id


@pytest.mark.parametrize("name", NAMES)
def test_lines_fill_the_measured_box(prepared, name):
    _, layout = prepared[name]
    for el in layout["els"].values():
        if el.get("kind") != "text":
            continue
        x, y, w, h = el["box"]
        lines = el["lines"]
        assert lines[-1]["y"] + lines[-1]["h"] == pytest.approx(h - 2 * TEXT_PAD, abs=0.02)
        assert max(line["w"] for line in lines) == pytest.approx(w - 2 * TEXT_PAD, abs=0.02)


def test_every_text_like_element_and_board_is_resolved(prepared):
    scenario, layout = prepared["pont"]
    assert [b["id"] for b in layout["boards"]] == ["b1", "b2"]
    assert layout["boards"][1]["zones"]["left"][1] == 196
    kinds = {el["kind"] for el in layout["els"].values()}
    assert {"text", "note", "axes"} <= kinds or {"text", "note"} <= kinds
    asks = [k for k in layout["els"] if k.startswith("ask:")]
    assert asks, "the 'À toi' boxes are resolved"


def test_ask_chips_stay_inside_their_box(prepared):
    for _, layout in prepared.values():
        for el_id, el in layout["els"].items():
            if el["kind"] != "ask":
                continue
            _, _, w, h = el["box"]
            for chip in el["chips"]:
                assert chip["x"] + chip["w"] <= w + 0.01, el_id
                assert chip["y"] + chip["h"] <= h + 0.01, el_id


def test_anchored_text_is_next_to_its_anchor(prepared):
    _, layout = prepared["cone"]
    el = layout["els"]["lbl_h"]
    assert el["near"] == {"id": "dim_h", "side": "right", "gap": 16, "vars": {"t": 0}}
    assert el["box"][0] > 400


def test_wrap_keeps_placeholders_and_matches_the_validator():
    from app.scenario.models import Text

    text = "La hauteur vaut {{h:1}} ft quand le temps vaut {{t}} min, $\\frac{dh}{dt}$ ensuite"
    el = Text(type="text", id="a", text=text, at={"zone": "left"})
    widest = {"{{h:1}}": "10,5", "{{t}}": "83,33"}

    def live(s: str) -> str:
        for k, v in widest.items():
            s = s.replace(k, v)
        return s

    lines = wrap(text, 32, 300 - 2 * TEXT_PAD, live)
    w, h = content_size(el, 300, live)
    assert len(lines) > 1
    assert " ".join(line["text"] for line in lines) == text
    assert max(line["w"] for line in lines) + 2 * TEXT_PAD == pytest.approx(w, abs=0.01)
    assert lines[-1]["y"] + lines[-1]["h"] + 2 * TEXT_PAD == pytest.approx(h, abs=0.01)
    assert _words("a {{ 2 * h }} $x + 1$ b") == ["a", "{{ 2 * h }}", "$x + 1$", "b"]


def test_prepare_endpoint_and_examples():
    client = TestClient(app)
    res = client.get("/scenario/exemples/cone")
    assert res.status_code == 200
    raw = res.json()
    assert client.get("/scenario/exemples/nope").status_code == 404
    out = client.post("/scenario/preparer", json=raw).json()
    assert out["ok"] is True
    assert "title" in out["layout"]["els"]
    assert out["metrics"]["line"] > 1.5
    assert set(out["metrics"]["fonts"]) == {"ShadowsIntoLightTwo", "Kalam", "Caveat", "Lexend"}
    bad = client.post("/scenario/preparer", json={"header": {}}).json()
    assert bad["ok"] is False and bad["layout"] is None


def test_expression_fixtures_are_up_to_date():
    assert fixtures.OUT.read_text(encoding="utf-8") == fixtures.dump(), (
        "run `uv run python -m app.scenario.fixtures`"
    )


def test_variable_fixtures_are_up_to_date():
    assert fixtures.OUT_VARS.read_text(encoding="utf-8") == fixtures.dump_vars(), (
        "run `uv run python -m app.scenario.fixtures`"
    )


def test_min_and_max_take_a_single_argument():
    assert ex.evaluate("min(x)", {"x": 2.0}) == 2.0
    assert ex.evaluate("max(3)", {}) == 3.0
