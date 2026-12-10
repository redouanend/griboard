"""Bold and felt-pen marks (S08g): circle, underline, mark, box, tick."""

import json
from pathlib import Path

import pytest

from app.scenario import ScenarioInvalid
from app.scenario import validate_scenario as check_scenario
from app.scenario.clock import action_weight
from app.scenario.layout import TEXT_COL, TEXT_PAD
from app.scenario.marks import extent, piece_error
from app.scenario.metrics import (
    BOLD_FAKE,
    CAHIER_SIZES_PX,
    SIZES_PX,
    bold_words,
    measure_text,
    plain_text,
    plain_width,
)
from app.scenario.resolve import resolve_layout, wrap
from app.scenario.validate import validate_scenario

from .test_cahier import circle, figure, lesson, placed, text

EXAMPLES = Path(__file__).parents[1] / "app" / "scenario" / "exemples"

TABLE = {
    "type": "table",
    "id": "tab",
    "kind": "grid",
    "x": 10,
    "y": 10,
    "head": ["", "A", "B"],
    "rows": [{"label": "x", "cells": ["1", "2"]}],
}


def mark(kind: str, el_id: str, **kw) -> dict:
    return {"do": kind, "id": el_id, **kw}


def marks_of(raw: dict) -> dict:
    report = validate_scenario(raw)
    assert report.ok, report.errors
    return resolve_layout(report.scenario)["marks"]


# --- Bold ------------------------------------------------------------------------------------


def test_bold_is_measured_wider_than_regular():
    px = SIZES_PX["m"]
    regular = plain_width("butane", px)
    bold = plain_width("butane", px, True)
    assert regular < bold <= regular * 1.12
    assert measure_text("le butane", px, bold=True).w > measure_text("le butane", px).w


def test_a_font_without_bold_is_measured_4_percent_wider():
    # "€" only exists in fonts without a weight axis here? use a fallback character instead:
    # a character missing from every font gets the simulated bold factor
    px = 32
    assert plain_width("一", px, True) == pytest.approx(plain_width("一", px) * BOLD_FAKE)


def test_double_stars_write_a_few_words_in_bold():
    px = SIZES_PX["m"]
    plain = measure_text("le volume du cône", px).w
    starred = measure_text("le **volume** du cône", px).w
    assert starred == pytest.approx(
        plain - plain_width("volume", px) + plain_width("volume", px, True)
    )
    assert plain_text("le **volume** du $a**b$") == "le volume du $a**b$"


def test_a_bold_run_is_closed_and_reopened_word_by_word():
    assert bold_words(["**le", "volume**", "du"]) == ["**le**", "**volume**", "du"]
    lines = wrap("Un **grand réservoir** plein", 32, None, lambda s: s)
    assert lines[0]["text"] == "Un **grand** **réservoir** plein"


def test_sections_are_bold_by_default_and_a_text_can_be():
    raw = lesson([{"do": "section", "title": "1. Le titre"}, text("a", bold=True), text("b")])
    lay = resolve_layout(validate_scenario(raw).scenario)
    els = lay["els"]
    sec = next(e for e in els.values() if e.get("block") == "section")
    assert sec.get("bold") is True and els["a"].get("bold") is True and "bold" not in els["b"]
    off = lesson([{"do": "section", "title": "1. Le titre", "bold": False}])
    sec = next(e for e in resolve_layout(check_scenario(off))["els"].values())
    assert "bold" not in sec


def test_a_bold_text_wraps_earlier():
    words = "mot " * 40
    p = placed(lesson([text("a", words.strip()), text("b", words.strip(), bold=True)]))
    assert p.boxes["b"].h >= p.boxes["a"].h


# --- Targets and refusals --------------------------------------------------------------------


def test_each_mark_on_a_text_gives_one_piece_per_line():
    long = "Une phrase assez longue pour passer à la ligne dans la colonne de texte. " * 2
    for kind in ("circle", "underline", "mark", "box", "tick"):
        got = marks_of(lesson([text("a", long.strip()), mark(kind, "a")]))
        m = got[f"{kind}|a||1"]
        assert m["kind"] == kind and len(m["pieces"]) == len(m["spans"]) >= 2


def test_a_piece_of_text_is_found_where_it_is_written():
    raw = lesson(
        [text("a", "Le **butane** et le butane."), mark("circle", "a", text="butane", nth=2)]
    )
    m = marks_of(raw)["circle|a|butane|2"]
    ((x, _, w, _),), (span,) = m["pieces"], m["spans"]
    assert span == {"item": 0, "line": 0, "from": 16, "to": 22}
    px = CAHIER_SIZES_PX["m"]  # S08n: a block of the notebook
    before = plain_width("Le ", px) + plain_width("butane", px, True) + plain_width(" et le ", px)
    assert x == pytest.approx(TEXT_COL[0] + TEXT_PAD + before, abs=1)
    assert w == pytest.approx(plain_width("butane", px), abs=1)


def test_a_piece_of_a_list_item():
    lst = {"do": "draw", "el": {"type": "list", "id": "l", "items": ["Plan", "Calcul du volume"]}}
    m = marks_of(lesson([lst, mark("tick", "l", text="volume")]))["tick|l|volume|1"]
    assert m["spans"] == [{"item": 1, "line": 0, "from": 10, "to": 16}]


def test_a_mark_on_a_drawing_is_in_the_local_frame_of_its_figure():
    raw = lesson(
        [text("a"), figure("f", [circle("c1", cx=100, cy=100, r=40)]), mark("circle", "c1")]
    )
    m = marks_of(raw)["circle|c1||1"]
    assert m["in"] == "f"
    x, y, w, h = m["pieces"][0]
    assert (x, y) == pytest.approx((60, 60), abs=4) and w == pytest.approx(80, abs=8)


def test_a_mark_on_an_engine_part_surrounds_all_its_pieces():
    raw = lesson([text("a"), figure("f", [TABLE], w=500, h=200), mark("circle", "tab.r1c1")])
    one = marks_of(raw)["circle|tab.r1c1||1"]
    raw = lesson([text("a"), figure("f", [TABLE], w=500, h=200), mark("underline", "tab.r1")])
    row = marks_of(raw)["underline|tab.r1||1"]
    assert one["in"] == row["in"] == "f"
    assert row["pieces"][0][2] > one["pieces"][0][2]  # the row is wider than one cell


@pytest.mark.parametrize(
    ("act", "match"),
    [
        (mark("circle", "nope"), "unknown element 'nope'"),
        (mark("circle", "a", text="absent"), "'absent' is not in the text"),
        (mark("circle", "a", text="ligne", nth=3), "nth=3 but 'ligne' appears 1 time"),
        # SN2: a late frame or underline that is wrong is left out (tests/test_sn2.py)
        (
            mark("mark", "c1", text="x"),
            "`text` picks a piece of a text or a list, not of a circle",
        ),
    ],
)
def test_clear_refusals(act, match):
    fx = {"do": "draw", "el": {"type": "math", "id": "f_x", "tex": "x^2"}}
    raw = lesson([text("a"), figure("f", [circle("c1")]), fx], [act])
    with pytest.raises(ScenarioInvalid, match=match):
        check_scenario(raw)


def test_a_piece_may_not_cut_a_formula_or_a_live_value():
    assert "cuts a formula" in piece_error(["Cherché : $\\frac{dh}{dt}$ ici"], "dh", 1)
    assert piece_error(["Cherché : $\\frac{dh}{dt}$ ici"], "$\\frac{dh}{dt}$", 1) is None
    assert "cuts a formula" in piece_error(["h = {{h:1}} ft"], "{{h", 1)


def test_an_erased_target_is_refused():
    raw = lesson([text("a")], [{"do": "erase", "ids": ["a"]}], [mark("circle", "a")])
    with pytest.raises(ScenarioInvalid, match="element 'a' was erased"):
        check_scenario(raw)


def test_a_mark_may_go_a_little_beyond_its_target_but_not_out_of_its_figure():
    # a circle at the very edge of its figure: the ellipse goes out by its padding (10 px)
    edge = lesson(
        [text("a"), figure("f", [circle("c1", cx=45, cy=100, r=38)]), mark("circle", "c1")]
    )
    assert validate_scenario(edge).ok
    # a tick after a drawing at the right edge: 46 px out
    out = lesson([text("a"), figure("f", [circle("c1", cx=360, cy=100, r=38)]), mark("tick", "c1")])
    report = validate_scenario(out, fix=False)
    errors = [e for e in report.errors if e.type == "mark"]
    assert errors and errors[0].ids == ("c1",) and "outside figure 'f'" in errors[0].msg
    # G1: with the fixes, the mark (emphasis only) is left out instead of a refusal
    report = validate_scenario(out)
    assert report.ok and any("tick: left out" in f.msg for f in report.fixes)


def test_a_mark_never_counts_as_an_overlap():
    raw = lesson([text("a"), text("b"), mark("box", "a"), mark("circle", "b")])
    assert validate_scenario(raw).ok


def test_extent_of_each_kind():
    from app.scenario.layout import Rect

    r = [Rect(100, 100, 200, 50)]
    # S13f: a loop contains the corners (marks.ts gives the same numbers, test_s13f.py)
    c = extent("circle", r)
    assert c.x < 100 and c.right > 300 and c.y < 100 and c.bottom > 150
    assert c.w - 200 < 70 and c.h - 50 < 70
    t = extent("tick", r)
    assert t.x > 300 and t.w == t.h == 40


# --- Rhythm, the reference example -------------------------------------------------------------


def test_marks_take_time_like_the_player_says():
    from app.scenario.models import Mark

    weights = {
        k: action_weight(Mark(do=k, id="a")) for k in ("circle", "underline", "mark", "box", "tick")
    }
    assert weights == {"circle": 0.6, "underline": 0.5, "mark": 0.6, "box": 0.7, "tick": 0.3}


def test_cone_cahier_uses_every_mark_and_stays_valid_without_fixes():
    raw = json.loads((EXAMPLES / "cone-cahier.json").read_text(encoding="utf-8"))
    report = validate_scenario(raw)
    assert report.ok and not report.fixes, report.errors
    lay = resolve_layout(report.scenario)
    assert {m["kind"] for m in lay["marks"].values()} == {
        "circle",
        "underline",
        "mark",
        "box",
        "tick",
    }
    assert any("**" in line["text"] for line in lay["els"]["t_cone"]["lines"])


# --- Camera: room above the written block (S08f follow-up) ------------------------------------


def test_the_view_keeps_room_above_the_written_block():
    from app.scenario.layout import VIEW_TOP_ROOM, Rect, camera_view, overview_view

    for h in (300, 700, 760, 780):
        focus = Rect(24, 2000, 1200, h)
        v = overview_view(focus, focus)
        s = 1600 / v.w
        assert focus.y - v.y >= VIEW_TOP_ROOM - 0.5  # the line before is not cut
        assert focus.bottom <= v.bottom - 72 / s + 0.5  # still whole above the subtitle band
    short = Rect(24, 2000, 600, 100)
    assert short.y - camera_view(short).y > VIEW_TOP_ROOM  # a short block sits low in the view


def test_prefix_width_keeps_a_formula_with_spaces_whole():
    """S08n: "$\\tau = 0{,}1$" was measured piece by piece (cut at its spaces)."""
    from app.scenario.marks import prefix_width

    line = "Ici : $\\tau = 0{,}1\\ \\text{s}$. Au bout de $5\\tau$, le"
    plain = plain_text(line)
    upto = plain.index("$5")
    w = prefix_width(line, upto, 32, lambda t: t, False)
    whole = wrap(line, 32, None, lambda t: t)[0]["w"]
    assert w < whole
