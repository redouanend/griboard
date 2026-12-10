"""Geometry validation: placement, reserved areas, overlaps over time, automatic fixes."""

import copy
import json
from pathlib import Path

import pytest

from app.scenario import validate_header
from app.scenario import validate_step as check_step
from app.scenario.layout import NOTE_CORNER, default_zones, reserved_areas
from app.scenario.metrics import SIZES_PX, _fonts, measure_text, plain_width, tex_box
from app.scenario.shapes import Ink, intersects, path_points, polyline
from app.scenario.timeline import replay
from app.scenario.validate import validate_scenario, validate_step

EXAMPLES = Path(__file__).parents[1] / "app" / "scenario" / "exemples"
NAMES = ("cone", "pont", "gradient")
_CACHE = {n: json.loads((EXAMPLES / f"{n}.json").read_text("utf-8")) for n in NAMES}


def ex(name: str = "cone") -> dict:
    return copy.deepcopy(_CACHE[name])


def beat(raw: dict, step: int, beat_i: int = 0) -> dict:
    return raw["steps"][step]["beats"][beat_i]


def draw(raw: dict, step: int, el: dict, beat_i: int = 0) -> None:
    beat(raw, step, beat_i)["do"].append({"do": "draw", "el": el})


def errors(report, kind: str | None = None) -> list:
    return [e for e in report.errors if kind is None or e.type == kind]


def only(report, kind: str, ids: set[str]):
    hits = [e for e in errors(report, kind) if set(e.ids) == ids]
    assert hits, "\n".join(str(e) for e in report.errors) or "no error"
    return hits[0]


# --- Examples -------------------------------------------------------------------------------


@pytest.mark.parametrize("name", NAMES)
def test_examples_pass_without_error_or_fix(name):
    report = validate_scenario(ex(name))
    assert report.ok, "\n".join(map(str, report.errors))
    assert report.fixes == []


@pytest.mark.parametrize("name", NAMES)
def test_examples_pass_step_by_step(name):
    raw = ex(name)
    header = validate_header(raw["header"])
    previous = []
    for step_raw in raw["steps"]:
        report = validate_step(step_raw, header, previous)
        assert report.ok, "\n".join(map(str, report.errors))
        previous.append(report.step)


# --- Layout constants -----------------------------------------------------------------------


def test_note_corner_is_reserved_on_every_board_and_zones_avoid_it():
    for index in (0, 1, 3):
        assert ("note corner", NOTE_CORNER) in reserved_areas(index)
        for zid, zone in default_zones(index).items():
            for name, area in reserved_areas(index):
                assert not zone.intersects(area), (index, zid, name)


def test_note_has_no_side_any_more():
    raw = ex()
    beat(raw, 0, 2)["do"][0]["el"]["side"] = "left"
    report = validate_scenario(raw)  # G1: the unknown field is removed by the code
    assert report.ok and any("unknown field `side`" in f.msg for f in report.fixes)


def test_header_zone_in_the_note_corner_is_refused():
    raw = ex()
    raw["header"]["zones"].append({"id": "corner", "x": 1400, "y": 40, "w": 100, "h": 60})
    report = validate_scenario(raw)
    assert any("note corner" in e.msg for e in errors(report, "schema"))


# --- Measurement ------------------------------------------------------------------------------


def test_text_is_measured_with_the_widest_font():
    widths = _fonts().widths
    assert plain_width("W", 100) == pytest.approx(widths[ord("W")] * 100)
    assert widths[ord("W")] >= 0.9  # Lexend's W is the widest
    assert SIZES_PX == {"s": 24, "m": 32, "l": 44, "xl": 60}


def test_digits_are_measured_with_the_digit_fonts_too():
    """The board draws digits with Handlee (90 %) or Patrick Hand where the font's 1 looks
    like l: their glyphs must never be wider than what the validator measured."""
    from fontTools.ttLib import TTFont

    from app.scenario.metrics import DIGIT_FONT_FILES, FONTS_DIR

    widths = _fonts().widths
    for name, scale in DIGIT_FONT_FILES:
        font = TTFont(FONTS_DIR / name, lazy=True)
        cmap, hmtx, upem = font.getBestCmap(), font["hmtx"], font["head"].unitsPerEm
        for ch in "0123456789":
            assert widths[ord(ch)] >= hmtx[cmap[ord(ch)]][0] / upem * scale - 1e-9
        font.close()
    assert widths[ord("0")] >= 0.644 * 0.9  # Handlee's 0, the widest of its digits


def test_long_text_wraps_inside_its_width():
    one = measure_text("une phrase assez longue pour passer à la ligne", 32)
    wrapped = measure_text("une phrase assez longue pour passer à la ligne", 32, 300)
    assert one.lines == 1 and wrapped.lines >= 3
    assert wrapped.w <= 300 and wrapped.h > 2 * one.h


def test_latex_estimate_is_prudent():
    w_frac, h_frac = tex_box(r"\frac{dV}{dt}", 32)
    w_line, h_line = tex_box("dV", 32)
    assert h_frac > 1.3 * h_line  # taller than one line of text
    assert w_frac >= w_line
    # Inline formulas are part of the text width.
    assert measure_text(r"si $\frac{dh}{dt} = 3$", 32).w > plain_width("si ", 32)


# --- Ink and shapes -----------------------------------------------------------------------------


def test_ink_collision_follows_the_stroke_not_the_box():
    diagonal = Ink(polyline([(0, 0), (100, 100)], 1.5))
    near_corner = Ink([], [[(70, 0), (100, 0), (100, 30), (70, 30)]])  # in the box, off the line
    on_line = Ink([], [[(40, 40), (60, 40), (60, 60), (40, 60)]])
    assert not intersects(diagonal, near_corner)
    assert intersects(diagonal, on_line)


def test_path_with_arc_is_sampled():
    (sub,) = path_points("M 0 0 A 50 50 0 0 1 100 0")
    assert sub[-1] == pytest.approx((100, 0))
    assert min(y for _, y in sub) == pytest.approx(-50, abs=1)


# --- Timeline -------------------------------------------------------------------------------------


def test_clock_sweeps_its_range_and_later_beats_see_every_value():
    timeline = replay(validate_scenario(ex()).scenario)
    s2 = [f for f in timeline.frames if f.step == 1]
    ts = {dict(env)["t"] for f in s2 if f.beat == "beats[3]" for env in f.envs}
    assert min(ts) == 0 and max(ts) == 50  # after the clock: any value up to the bound
    s3 = [f for f in timeline.frames if f.step == 2]
    assert {dict(env)["t"] for f in s3 for env in f.envs} == {10.5}  # set fixes the value
    assert any("ask:s3" in f.visible for f in s3)
    assert not any("ask:s3" in f.visible for f in timeline.frames if f.step == 3)


@pytest.mark.parametrize("name", NAMES)
def test_highlight_band_ends_with_its_step(name):
    scenario = validate_scenario(ex(name)).scenario
    timeline = replay(scenario)
    seen = 0
    for f in timeline.frames:
        step = scenario.steps[f.step]
        beats = list(step.beats) + (list(step.question.solution) if step.question else [])
        own = {a.id for b in beats for a in b.do if a.do == "highlight"}
        assert set(f.highlights) <= own, (f.step, f.beat, f.highlights)  # none left from before
        seen += bool(f.highlights)
    assert seen  # the examples do highlight
    # erasing the element (or its engine) removes its band at once
    raw = ex(name)
    beats = [
        (i, b)
        for i, s in enumerate(raw["steps"])
        for b in s["beats"] + s.get("question", {}).get("solution", [])
    ]
    step, hl_beat, hl = next(
        (i, b, a["id"]) for i, b in beats for a in b.get("do", []) if a["do"] == "highlight"
    )
    hl_beat["do"].append({"do": "erase", "ids": [hl.split(".")[0]]})
    frames = [f for f in replay(validate_scenario(raw).scenario).frames if f.step == step]
    assert any(hl in f.highlights for f in frames) and hl not in frames[-1].highlights


# --- Broken cases ---------------------------------------------------------------------------------


def test_formula_wider_than_every_zone_is_reported():
    raw = ex()
    tex = " + ".join([r"\frac{x}{y}"] * 26)
    draw(raw, 3, {"type": "math", "id": "huge", "tex": tex, "at": {"zone": "calc"}}, 1)
    e = only(validate_scenario(raw), "zone_overflow", {"huge"})
    assert "too wide" in e.msg and e.step == "s4" and e.suggest


def test_text_that_leaves_its_zone_moves_to_a_free_zone():
    raw = ex("pont")
    raw["steps"][4]["board"]["zones"].append({"id": "tiny", "x": 1120, "y": 740, "w": 200, "h": 30})
    draw(raw, 7, {"type": "text", "id": "remark", "text": "Fin du pont", "at": {"zone": "tiny"}})
    raw_report = validate_scenario(copy.deepcopy(raw), fix=False)
    only(raw_report, "zone_overflow", {"remark"})
    report = validate_scenario(raw)
    assert report.ok, "\n".join(map(str, report.errors))
    (fix,) = [f for f in report.fixes if f.id == "remark"]
    assert fix.msg.startswith("at.zone: tiny -> ") and fix.step == "s8"
    assert "now at (x=" in fix.msg and "(was: " in fix.msg


def test_label_on_a_curve():
    raw = ex("gradient")
    label = {
        "type": "text",
        "id": "on_curve",
        "text": "la vallée",
        "at": {"near": "min_dot", "side": "above", "gap": 0},
    }
    draw(raw, 0, label, 1)
    report = validate_scenario(raw, fix=False)
    only(report, "overlap", {"cost", "on_curve"})


def test_center_text_over_a_drawing_is_reported_not_a_crash():
    # recette r4: a `center` text (no zone) as the element to move crashed the suggestion
    raw = ex("gradient")
    box = {"type": "rect", "id": "blk", "x": 1000, "y": 600, "w": 200, "h": 120}
    draw(raw, 0, box, 1)
    label = {"type": "text", "id": "mid_lbl", "text": "ici", "at": {"center": [1100, 600]}}
    draw(raw, 0, label, 1)
    report = validate_scenario(raw, fix=False)
    e = only(report, "overlap", {"blk", "mid_lbl"})
    assert "zone" not in e.suggest


def test_truck_passing_over_a_value_is_seen_on_its_whole_path():
    raw = ex("pont")
    raw["steps"][0]["board"]["zones"].append({"id": "mid", "x": 700, "y": 300, "w": 200, "h": 60})
    draw(
        raw, 1, {"type": "text", "id": "val", "text": "P/2", "at": {"zone": "mid"}, "size": "s"}, 1
    )
    e = only(validate_scenario(raw, fix=False), "overlap", {"truck", "val"})
    assert (e.step, e.beat) == ("s3", "beats[3]")  # not before: the truck starts at a = 4


def test_drawing_in_the_subtitle_band():
    raw = ex()
    el = {"type": "circle", "id": "blob", "cx": 1300, "cy": "812 + 0 * t", "r": 20}
    draw(raw, 1, el)
    e = only(validate_scenario(raw), "reserved", {"blob"})
    assert (
        "subtitle band" in e.msg and e.suggest == "move `blob` 16 px up"
    )  # 2 px hand-drawn margin


def test_text_pushed_into_the_subtitle_band_is_fixed():
    raw = ex()
    beat(raw, 6, 1)["do"][2]["el"]["at"]["side"] = "below"  # rate_val below h_val
    only(validate_scenario(copy.deepcopy(raw), fix=False), "reserved", {"rate_val"})
    report = validate_scenario(raw)
    assert report.ok and [f.id for f in report.fixes] == ["rate_val"]


def test_thumbnail_corner_from_the_second_board():
    raw = ex("pont")
    el = {"type": "circle", "id": "spot", "cx": "200 + 0 * a", "cy": 100, "r": 20}
    first = copy.deepcopy(raw)
    draw(first, 0, el)
    assert not errors(validate_scenario(first), "reserved")  # free on the first board
    draw(raw, 4, el)
    e = only(validate_scenario(raw), "reserved", {"spot"})
    assert "thumbnail corner" in e.msg and e.step == "s5"


def test_note_corner_on_every_board():
    raw = ex("pont")
    draw(raw, 0, {"type": "circle", "id": "spot", "cx": "1500 + 0 * a", "cy": 60, "r": 20})
    e = only(validate_scenario(raw), "reserved", {"spot"})
    assert "note corner" in e.msg


def test_declared_overlap_is_accepted():
    raw = ex()
    raw["steps"][1]["overlaps"] = [
        o for o in raw["steps"][1]["overlaps"] if set(o["ids"]) != {"water", "cone_l"}
    ]
    e = only(validate_scenario(raw), "overlap", {"cone_l", "water"})
    assert e.step == "s2" and "declare the overlap" in e.suggest


def _declared(raw: dict, drawing: dict, text: str, center: list[float]) -> list:
    """Draw `drawing` and a text centred on it in step 1, the overlap declared."""
    draw(raw, 0, drawing)
    draw(raw, 0, {"type": "text", "id": "t_on", "text": text, "at": {"center": center}})
    raw["steps"][0].setdefault("overlaps", []).append(
        {"ids": [drawing["id"], "t_on"], "why": "wanted"}
    )
    report = validate_scenario(raw, fix=False)
    return [e for e in errors(report, "overlap") if set(e.ids) == {drawing["id"], "t_on"}]


def test_declared_overlap_never_lets_a_line_cross_a_text():
    """S07c: "J(w)" was declared on its curve, which crossed it; only a fill may lie under it."""
    line = {"type": "line", "id": "l_on", "x1": 700, "y1": 820, "x2": 1000, "y2": 820, "width": 3}
    (e,) = _declared(ex(), line, "J(w)", [850, 820])
    assert "a line crosses the text" in e.msg and "move the center of `t_on`" in e.suggest
    assert "engine" not in e.suggest


def test_declared_overlap_lets_a_text_sit_in_a_shape():
    circle = {"type": "circle", "id": "c_on", "cx": 850, "cy": 800, "r": 34, "width": 2}
    assert _declared(ex(), circle, "x1", [850, 800]) == []
    filled = {"type": "rect", "id": "r_on", "x": 700, "y": 780, "w": 300, "h": 60,
              "fill": "#AED6F1", "color": "#1A77B2"}  # fmt: skip
    assert _declared(ex(), filled, "Royaume", [850, 810]) == []


def test_small_collision_is_fixed_and_reported():
    raw = ex()
    beat(raw, 0, 1)["do"][1]["el"]["text"] = "10 ft de haut"  # now runs into the calc column
    report = validate_scenario(raw)
    assert report.ok, "\n".join(map(str, report.errors))
    (fix,) = report.fixes
    assert fix.id == "lbl_h" and fix.step == "s1" and "at.side: right -> " in fix.msg
    assert report.scenario.steps[0].beats[1].do[1].el.at.side != "right"


def test_big_collision_is_returned_with_a_suggestion():
    raw = ex()
    draw(raw, 0, {"type": "rect", "id": "crate", "x": 200, "y": 560, "w": 120, "h": 80}, 1)
    report = validate_scenario(raw)
    assert not report.ok
    e = only(report, "overlap", {"cone_l", "crate"})
    assert e.suggest.startswith("move `crate` ") and " px " in e.suggest
    assert e.to_dict()["type"] == "overlap" and str(e).startswith("overlap s1.beats[1]")


def test_expression_failing_at_runtime():
    raw = ex()
    el = {"type": "circle", "id": "bubble", "cx": 1300, "cy": "300 + sqrt(t - 50)", "r": 10}
    draw(raw, 6, el, 2)
    e = only(validate_scenario(raw), "expr", {"bubble"})
    assert "math error" in e.msg


def test_unknown_name_and_forbidden_call_stay_schema_errors():
    raw = ex()
    beat(raw, 1)["do"][1]["el"]["cy"] = "eval(h)"
    beat(raw, 1)["do"][0]["el"]["points"][1][1] = "700 - depth"
    msgs = [e.msg for e in errors(validate_scenario(raw), "schema")]
    assert any("unknown function 'eval'" in m for m in msgs)
    assert any("unknown name 'depth'" in m for m in msgs)


def test_new_step_alone_reports_only_its_own_problems():
    raw = ex()
    header = validate_header(raw["header"])
    previous = [check_step(raw["steps"][0], header)]
    step = raw["steps"][1]
    step["overlaps"] = [o for o in step["overlaps"] if set(o["ids"]) != {"water", "cone_l"}]
    report = validate_step(step, header, previous)
    assert [(e.type, e.step, e.ids) for e in report.errors] == [
        ("overlap", "s2", ("cone_l", "water"))
    ]
    assert report.to_dict()["errors"][0]["ids"] == ["cone_l", "water"]


def test_short_example_of_the_doc_passes_the_geometry():
    doc = (Path(__file__).parents[2] / "docs" / "SCENARIO.md").read_text(encoding="utf-8")
    block = doc.split("## Exemple court commenté")[1].split("```json")[1].split("```")[0]
    report = validate_scenario(json.loads(block))
    assert report.ok and report.fixes == []


# --- S07b: reading order of the automatic fixes, suggestions, boxes in the messages ----------


def _one_step(actions: list, zones: list) -> dict:
    return {
        "header": {
            "version": 1,
            "lang": "fr",
            "title": "Test",
            "mode": "notion",
            "plan": [{"id": "s1", "title": "t", "kind": "explain", "dur": 10}],
        },
        "steps": [
            {
                "id": "s1",
                "kind": "explain",
                "board": {"id": "b1", "zones": zones},
                "beats": [{"say": "Voici.", "do": actions}],
            }
        ],
    }


def _line(i: int, zone: str = "calc") -> dict:
    return {
        "do": "draw",
        "el": {"type": "text", "id": f"l{i}", "text": f"Ligne {i}", "at": {"zone": zone}},
    }


def test_a_fix_never_moves_a_text_above_the_lines_written_before_it():
    zones = [
        {"id": "calc", "x": 40, "y": 140, "w": 500, "h": 200},
        {"id": "high", "x": 600, "y": 140, "w": 500, "h": 640},  # nearest, but starts too high
        {"id": "low", "x": 600, "y": 420, "w": 500, "h": 360},
    ]
    raw = _one_step([_line(i) for i in range(1, 6)], zones)
    report = validate_scenario(raw)
    assert report.ok, "\n".join(map(str, report.errors))
    moved = {f.id: f.msg for f in report.fixes}
    assert moved and all("-> low" in m for m in moved.values()), moved
    # without a zone below the previous lines, the error goes back with a suggestion
    raw = _one_step([_line(i) for i in range(1, 6)], zones[:2])
    report = validate_scenario(raw)
    e = errors(report, "zone_overflow")[0]
    assert "erase items of zone `calc` first" in e.suggest and "new board" in e.suggest


def test_zone_suggestion_skips_a_zone_taken_by_the_scene():
    zones = [
        {"id": "calc", "x": 40, "y": 140, "w": 500, "h": 120},
        {"id": "busy", "x": 600, "y": 300, "w": 500, "h": 200},
        {"id": "free", "x": 600, "y": 560, "w": 500, "h": 200},
    ]
    scene = {"do": "draw", "el": {"type": "circle", "id": "sun", "cx": 700, "cy": 330, "r": 60}}
    raw = _one_step([scene, *[_line(i) for i in range(1, 5)]], zones)
    e = errors(validate_scenario(raw, fix=False), "zone_overflow")[0]
    assert e.suggest.startswith("use zone `free`"), e.suggest


def test_overlap_with_a_use_gives_its_box():
    raw = _one_step(
        [
            {
                "do": "draw",
                "el": {"type": "use", "id": "u", "symbol": "lib:soleil", "x": 300, "y": 330},
            },
            {
                "do": "draw",
                "el": {"type": "line", "id": "ln", "x1": 100, "y1": 330, "x2": 500, "y2": 330},
            },
        ],
        [],
    )
    report = validate_scenario(raw, fix=False)
    msgs = [e.msg for e in errors(report, "overlap")]
    assert any("`u` box (x=" in m for m in msgs), [str(e) for e in report.errors]
