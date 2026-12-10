"""Cahier layout (S08d): blocks laid out by the code, figures with a local frame."""

import copy
import json
from pathlib import Path

import pytest

from app.scenario import ScenarioInvalid
from app.scenario import validate_scenario as check_scenario
from app.scenario.layout import (
    BLOCK_GAP,
    FIGURE_COL,
    FULL_COL,
    MARGE_COL,
    MARGIN,
    SECTION_GAP,
    TEXT_COL,
    WIDE_COL,
    Rect,
    shows,
)
from app.scenario.metrics import tex_box
from app.scenario.recette import SCENARIOS_DIR
from app.scenario.resolve import resolve_layout
from app.scenario.validate import _Pass, _Shared, validate_scenario, validate_step

EXAMPLES = Path(__file__).parents[1] / "app" / "scenario" / "exemples"


def lesson(*beats: list[dict], layout: str = "cahier", vars_: list | None = None) -> dict:
    """One explain step whose beats do the given actions."""
    header = {
        "version": 1,
        "lang": "fr",
        "layout": layout,
        "title": "Test",
        "mode": "notion",
        "plan": [{"id": "s1", "title": "Test", "kind": "explain", "dur": 30}],
    }
    if vars_:
        header["vars"] = vars_
    step = {"id": "s1", "kind": "explain", "beats": [{"say": "Et voilà.", "do": b} for b in beats]}
    if layout == "pages":
        step["board"] = {"id": "b1"}
    return {"header": header, "steps": [step]}


def text(el_id: str, words: str = "Une ligne de texte.", **kw) -> dict:
    return {"do": "draw", "el": {"type": "text", "id": el_id, "text": words, **kw}}


def figure(el_id: str, items: list[dict], w: float = 400, h: float = 300, **kw) -> dict:
    el = {"type": "figure", "id": el_id, "w": w, "h": h, "items": items, **kw}
    return {"do": "draw", "el": el}


def circle(el_id: str, cx: float = 100, cy: float = 100, r: float = 40, **kw) -> dict:
    return {"type": "circle", "id": el_id, "cx": cx, "cy": cy, "r": r, **kw}


# S13z: a figure never holds an empty rectangle alone
DOT = {"type": "circle", "id": "c0", "cx": 60, "cy": 60, "r": 10}


def placed(raw: dict) -> _Pass:
    return _Pass(check_scenario(raw), 0, _Shared())


# --- Layout ----------------------------------------------------------------------------------


def test_texts_stack_in_the_text_column():
    p = placed(lesson([text("a"), text("b")], [text("c")]))
    a, b, c = p.boxes["a"], p.boxes["b"], p.boxes["c"]
    assert (a.x, a.y) == (TEXT_COL[0], MARGIN)
    assert b.y == pytest.approx(a.bottom + BLOCK_GAP)
    assert c.y == pytest.approx(b.bottom + BLOCK_GAP)
    assert all(r.x == TEXT_COL[0] and r.w <= TEXT_COL[1] for r in (a, b, c))


def test_figure_is_aligned_with_its_text():
    p = placed(
        lesson(
            [text("a"), text("b"), figure("f", [circle("c1")], **{"with": "b"})],
            [text("c")],
        )
    )
    f, b = p.figures["f"], p.boxes["b"]
    assert (f.x, f.y) == (FIGURE_COL[0], b.y)
    # the next text goes under the text column only, beside the figure
    assert p.boxes["c"].y == pytest.approx(b.bottom + BLOCK_GAP)
    # its drawings are moved into the figure
    ink = p.ink("c1", {}, 0, "beats[0]")
    assert ink.bbox.x == pytest.approx(f.x + 60 - 3 / 2 - 2, abs=2)
    assert f.y < ink.bbox.y < f.bottom


def test_figure_without_with_goes_under_the_previous_one_not_above_the_last_text():
    p = placed(
        lesson(
            [text("a"), figure("f1", [circle("c1")], h=200)],
            [figure("f2", [circle("c2")], h=200)],
            [text("b"), text("c"), text("d"), figure("f3", [circle("c3")], h=150)],
        )
    )
    f1, f2, f3 = p.figures["f1"], p.figures["f2"], p.figures["f3"]
    assert f1.y == p.boxes["a"].y  # aligned with the last text block
    assert f2.y == pytest.approx(f1.bottom + BLOCK_GAP)  # under the previous figure
    assert f3.y == pytest.approx(max(f2.bottom + BLOCK_GAP, p.boxes["d"].y))


def test_large_figure_takes_the_whole_width_under_everything():
    p = placed(
        lesson(
            [text("a"), figure("f1", [circle("c1")], h=300, **{"with": "a"})],
            [figure("big", [circle("c2", cx=1200)], w=1400, h=200, large=True)],
            [text("b")],
        )
    )
    f1, big = p.figures["f1"], p.figures["big"]
    assert (big.x, big.y) == (FULL_COL[0], pytest.approx(f1.bottom + BLOCK_GAP))
    assert p.boxes["b"].y == pytest.approx(big.bottom + BLOCK_GAP)


def test_section_without_figure_goes_under_the_last_block_of_calculs():
    """S08n: no big gap on the left; the figure of the previous section stays beside."""
    p = placed(
        lesson(
            [{"do": "section", "title": "1. Début"}, text("a")],
            [figure("f", [circle("c1")], h=400, **{"with": "a"})],
            [{"do": "section", "title": "2. Suite"}, text("b")],
        )
    )
    s1, s2 = p.boxes["section:s1:0"], p.boxes["section:s1:1"]
    assert (s1.x, s1.y) == (FULL_COL[0], MARGIN)
    assert p.boxes["a"].y == pytest.approx(s1.bottom + BLOCK_GAP)
    assert s2.y == pytest.approx(p.boxes["a"].bottom + SECTION_GAP)
    assert s2.right < FIGURE_COL[0]  # a short title: it stays in `calculs`
    assert p.figures["f"].bottom > s2.bottom  # the figure goes on beside it
    assert p.boxes["b"].y == pytest.approx(s2.bottom + BLOCK_GAP)
    assert p.tl.sections == {"section:s1:0": "s1", "section:s1:1": "s1"}


def test_section_whose_first_figure_would_not_fit_goes_under_the_lowest_zone():
    p = placed(
        lesson(
            [{"do": "section", "title": "1. Début"}, text("a")],
            [figure("f", [circle("c1")], h=400, **{"with": "a"})],
            [{"do": "section", "title": "2. Suite"}, text("b")],
            [figure("g", [circle("c2")], h=200, **{"with": "b"})],
        )
    )
    s2 = p.boxes["section:s1:1"]
    assert s2.y == pytest.approx(p.figures["f"].bottom + SECTION_GAP)
    assert p.figures["g"].y == pytest.approx(p.boxes["b"].y)  # level with its text


def test_section_whose_first_figure_fits_beside_stays_under_calculs():
    p = placed(
        lesson(
            [{"do": "section", "title": "1. Début"}, text("a")],
            [figure("f", [circle("c1")], h=120, **{"with": "a"})],
            [text("a2"), text("a3"), text("a4"), text("a5")],
            [{"do": "section", "title": "2. Suite"}, text("b")],
            [figure("g", [circle("c2")], h=200, **{"with": "b"})],
        )
    )
    s2 = p.boxes["section:s1:1"]
    assert s2.y == pytest.approx(p.boxes["a5"].bottom + SECTION_GAP)
    assert p.figures["g"].y == pytest.approx(p.boxes["b"].y)


def test_three_zones_side_by_side():
    """S08n: `calculs`, `figures`, `marge` across the width, at the same height."""
    assert TEXT_COL[0] == MARGIN and MARGE_COL[0] + MARGE_COL[1] == 1600 - MARGIN
    assert TEXT_COL[0] + TEXT_COL[1] < FIGURE_COL[0] < FIGURE_COL[0] + FIGURE_COL[1] < MARGE_COL[0]
    p = placed(
        lesson(
            [
                text("a"),
                figure("f", [circle("c1")], h=200, **{"with": "a"}),
                {
                    "do": "draw",
                    "el": {
                        "type": "list",
                        "id": "prog",
                        "aside": True,
                        "items": ["Le cours", "Un exemple"],
                    },
                },
            ],
        )
    )
    a, f, card = p.boxes["a"], p.figures["f"], p.aside_cards["prog"]
    assert a.y == f.y == card.y
    assert a.right <= TEXT_COL[0] + TEXT_COL[1] and f.x == FIGURE_COL[0]
    assert card.x == MARGE_COL[0] and card.right <= MARGE_COL[0] + MARGE_COL[1]


def test_large_figure_goes_on_figures_and_marge_or_the_whole_width():
    p = placed(
        lesson(
            [text("a"), figure("w", [circle("c1", cx=800)], w=900, h=200, large=True)],
            [text("b"), figure("pl", [circle("c2")], w=600, h=200, large="plein")],
            [text("c"), figure("big", [circle("c3", cx=1200)], w=1400, h=200, large=True)],
        )
    )
    w, pl, big = p.figures["w"], p.figures["pl"], p.figures["big"]
    assert (w.x, w.y) == (WIDE_COL[0], p.boxes["a"].y)  # next to the text
    assert p.boxes["b"].y < w.bottom  # `calculs` goes on beside it
    assert pl.x == FULL_COL[0] and pl.y >= max(w.bottom, p.boxes["b"].bottom)
    assert big.x == FULL_COL[0] and big.y >= max(pl.bottom, p.boxes["c"].bottom)
    assert p.boxes["c"].y >= pl.bottom


def test_a_column_figure_wider_than_its_zone_is_shown_reduced():
    """An older lesson's 600-wide figure stays valid, shown at the width of `figures`."""
    p = placed(lesson([text("a"), figure("f", [circle("c1", cx=500)], w=600, h=300)]))
    assert p.shown["f"] == pytest.approx(FIGURE_COL[1] / 600)
    assert p.glides["f"][0][2] == pytest.approx(FIGURE_COL[1] / 600)


def test_erasing_never_moves_the_next_blocks_up():
    kept = placed(lesson([text("a"), text("b")], [text("c")]))
    erased = placed(lesson([text("a"), text("b")], [{"do": "erase", "ids": ["a"]}, text("c")]))
    assert erased.boxes["c"] == kept.boxes["c"]


def test_erasing_a_figure_erases_its_drawings():
    p = placed(lesson([text("a"), figure("f", [circle("c1")])], [{"do": "erase", "ids": ["f"]}]))
    assert "c1" not in p.tl.frames[-1].visible


def test_notebook_height_follows_the_lowest_block():
    p = placed(lesson([text("a"), figure("f", [circle("c1")], h=500, **{"with": "a"})]))
    assert p.height == pytest.approx(p.figures["f"].bottom + MARGIN)


# --- Validation inside figures -----------------------------------------------------------------


def test_items_get_their_figure_and_engines_pieces_too():
    raw = lesson(
        [
            text("a"),
            figure(
                "f",
                [
                    {
                        "type": "table",
                        "id": "tab",
                        "kind": "grid",
                        "x": 10,
                        "y": 10,
                        "head": ["", "A", "B"],
                        "rows": [{"label": "x", "cells": ["1", "2"]}],
                    }
                ],
                w=500,
                h=200,
            ),
        ]
    )
    s = check_scenario(raw)
    draws = [a.el for a in s.steps[0].beats[0].do if a.do == "draw"]
    assert all(el.in_ == "f" for el in draws if el.id not in ("a", "f"))
    assert validate_scenario(raw).ok


def test_plain_point_outside_its_figure_is_refused():
    raw = lesson([text("a"), figure("f", [circle("c1", cx=880)], w=400)])
    # S08l: up to 600 / 0.7 wide, the figure is shown reduced (FIGURE_FIT_MIN)
    with pytest.raises(ScenarioInvalid, match="outside figure 'f' .local frame 0..857.1"):
        check_scenario(raw)


def test_drawing_overflowing_its_figure_makes_it_grow():
    raw = lesson([text("a"), figure("f", [{**circle("c1", cx=380, cy=100, r=40)}], w=400)])
    report = validate_scenario(raw)
    assert report.ok, report.errors
    assert any(f.id == "f" and "figure grown" in f.msg for f in report.fixes)
    fig = report.scenario.steps[0].beats[0].do[1].el
    assert 400 < fig.w <= FIGURE_COL[1]


def test_drawing_too_large_for_any_figure_is_an_error():
    raw = lesson(
        [
            text("a"),
            figure("f", [{"type": "rect", "id": "r1", "x": 10, "y": 10, "w": "x", "h": 50}, DOT]),
        ],
        [{"do": "animate", "var": "x", "to": 990, "dur": 2}],
        vars_=[{"name": "x", "init": 100, "min": 0, "max": 1000}],
    )
    report = validate_scenario(raw)
    errors = [e for e in report.errors if e.type == "out_of_figure"]
    assert errors and errors[0].ids == ("r1",) and errors[0].beat == "beats[1]"
    assert "local frame 0..400 x 0..300" in errors[0].msg


def test_overlap_inside_a_figure_is_reported_in_local_coordinates():
    raw = lesson([text("a"), figure("f", [circle("c1"), circle("c2", cx=130)])])
    report = validate_scenario(raw, fix=False)
    assert [e.type for e in report.errors] == ["overlap"]
    assert report.errors[0].ids == ("c1", "c2")
    # G1: two drawings of one figure that touch: the overlap is declared by the code
    report = validate_scenario(raw)
    assert report.ok and [f.msg for f in report.fixes] == ["overlap of 'c1' and 'c2' declared"]


def test_drawings_of_two_figures_never_collide():
    raw = lesson(
        [text("a"), figure("f1", [circle("c1")]), figure("f2", [circle("c2")])],
        [text("b")],
    )
    assert validate_scenario(raw).ok


def test_label_near_a_drawing_of_a_figure_follows_the_figure():
    raw = lesson(
        [
            text("a"),
            figure("f", [circle("c1", cx=200, cy=150)], **{"with": "a"}),
            {
                "do": "draw",
                "el": {"type": "text", "id": "lbl", "text": "cercle", "at": {"near": "c1"}},
            },
        ]
    )
    report = validate_scenario(raw)
    assert report.ok, report.errors
    layout = resolve_layout(report.scenario)
    box = Rect(*layout["els"]["lbl"]["box"])
    fig = Rect(*layout["els"]["f"]["box"])
    assert fig.x < box.x and box.right < fig.right and fig.y < box.y < fig.bottom
    assert layout["els"]["lbl"]["in"] == "f"


def test_block_too_wide_for_the_text_column_is_written_smaller():
    terms = 4
    while tex_box(" + ".join(f"x_{{{i}}}" for i in range(terms)), 35, True)[0] < 640:
        terms += 1
    tex = " + ".join(f"x_{{{i}}}" for i in range(terms))
    assert tex_box(tex, 26, True)[0] < TEXT_COL[1] - 8  # S08n: the zone's sizes, +10 %
    raw = lesson([{"do": "draw", "el": {"type": "math", "id": "m", "tex": tex}}])
    report = validate_scenario(raw)
    assert report.ok, report.errors
    assert [f.msg.split(", now")[0] for f in report.fixes] == ["size: m -> s"]


# --- Clear refusals ------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (lambda r: r["steps"][0]["beats"][0]["do"][1]["el"].update(w=700), "at most 560 wide"),
        (lambda r: r["steps"][0]["beats"][0]["do"][1]["el"].update(h=900), "at most 560 tall"),
        (
            lambda r: r["steps"][0]["beats"][0]["do"][1]["el"].update(large=True, **{"with": "a"}),
            "no `with`",
        ),
        (lambda r: r["steps"][0].update(board={"id": "b1"}), "no boards in cahier"),
        (
            lambda r: r["header"].update(zones=[{"id": "z", "x": 0, "y": 0, "w": 9, "h": 9}]),
            "no zones in cahier",
        ),
        (
            lambda r: r["steps"][0]["beats"][0]["do"][0]["el"].update(at={"zone": "left"}),
            "no zones in cahier",
        ),
        (
            lambda r: r["steps"][0]["beats"][0]["do"].append(
                {"do": "draw", "el": {**circle("c9"), "in": "nope"}}
            ),
            "unknown element 'nope'",
        ),
        (
            lambda r: r["steps"][0]["beats"][0]["do"].append({"do": "draw", "el": circle("c9")}),
            "a drawing goes in a figure",
        ),
        (
            lambda r: r["steps"][0]["beats"][0]["do"].append(
                {"do": "draw", "el": {**circle("c9"), "in": "a"}}
            ),
            "expected 'figure'",
        ),
        (
            lambda r: r["steps"][0]["beats"][0]["do"].append({"do": "strike", "ids": ["c1"]}),
            "strike crosses out texts",
        ),
        (
            lambda r: r["steps"][0]["beats"][0]["do"][1]["el"].update(**{"with": "c0"}),
            "unknown element 'c0'",
        ),
    ],
)
def test_clear_refusals(change, message):
    raw = lesson([text("a"), figure("f", [circle("c1")])])
    change(raw)
    with pytest.raises(ScenarioInvalid, match=message):
        check_scenario(raw)


@pytest.mark.parametrize(
    ("action", "message"),
    [
        (figure("f", [circle("c1")]), "a figure needs header.layout"),
        ({"do": "section", "title": "Titre"}, "a section needs header.layout"),
        ({"do": "strike", "ids": ["a"]}, "strike needs header.layout"),
        ({"do": "draw", "el": {"type": "text", "id": "b", "text": "x"}}, "`at` is required"),
    ],
)
def test_cahier_only_features_are_refused_in_pages(action, message):
    first = text("a", at={"zone": "left"})
    raw = lesson([first, action], layout="pages")
    with pytest.raises(ScenarioInvalid, match=message):
        check_scenario(raw)


# --- Example and acceptance scenarios ------------------------------------------------------------


def load(name: str) -> dict:
    return json.loads((EXAMPLES / f"{name}.json").read_text(encoding="utf-8"))


def test_cone_cahier_is_valid_without_fixes():
    report = validate_scenario(load("cone-cahier"))
    assert report.ok and not report.fixes, report.to_dict()
    assert report.scenario.header.layout == "cahier"


def test_cone_cahier_validates_step_by_step():
    from app.scenario import validate_header

    raw = load("cone-cahier")
    header = validate_header(raw["header"])
    previous = []
    for step in raw["steps"]:
        report = validate_step(copy.deepcopy(step), header, previous)
        assert report.ok and not report.fixes, report.to_dict()
        previous.append(report.step)


def test_cone_cahier_layout_for_the_player():
    report = validate_scenario(load("cone-cahier"))
    out = resolve_layout(report.scenario)
    cahier = out["cahier"]
    assert out["boards"] == []
    assert cahier["columns"]["text"] == list(TEXT_COL)
    beats = sum(
        len(s.beats) + (1 + len(s.question.solution) if s.question else 0)
        for s in report.scenario.steps
    )
    assert len(cahier["camera"]) == beats  # the first beat already writes something
    els = out["els"]
    assert els["cone"]["kind"] == "figure" and els["cone"]["with"] == "t_cone"
    assert els["t_cone"]["block"] == "text"
    assert els["section:s1:0"]["block"] == "section" and els["section:s1:0"]["section"] == "s1"
    assert els["ask:s3"]["block"] == "text"
    first = cahier["camera"][0]
    # the text and its figure (600 wide in this older example: shown at the zone's 560)
    t, cone = Rect(*els["t_cone"]["box"]), Rect(*els["cone"]["box"])
    s = els["cone"]["glides"][0]["scale"]
    assert cone.x == FIGURE_COL[0] and cone.w * s == pytest.approx(FIGURE_COL[1], abs=0.1)
    assert first["focus"] == [
        24,
        t.y,
        pytest.approx(cone.x + cone.w * s - 24, abs=0.1),
        pytest.approx(cone.h * s, abs=0.1),
    ]
    lowest = max(
        e.get("final", e["box"])[1] + e.get("final", e["box"])[3]
        for e in els.values()
        if "box" in e
    )
    assert cahier["height"] == pytest.approx(lowest + MARGIN, abs=0.01)
    for cam in cahier["camera"]:
        focus, view = Rect(*cam["focus"]), Rect(*cam["view"])
        assert shows(view, focus)  # whole, above the subtitle (S08f: zoomed out if needed)


def test_prepare_route_returns_the_cahier():
    from fastapi.testclient import TestClient

    from app.main import app

    res = TestClient(app).post("/scenario/preparer", json=load("cone-cahier"))
    assert res.status_code == 200
    body = res.json()
    assert body["ok"] and body["layout"]["cahier"]["height"] > 900


@pytest.mark.parametrize("path", sorted(SCENARIOS_DIR.glob("[01]*.json")), ids=lambda p: p.stem)
def test_acceptance_scenarios_in_pages_stay_valid(path):
    raw = json.loads(path.read_text(encoding="utf-8"))
    assert validate_scenario(raw).ok


def test_doc_example_is_valid_without_fixes():
    import re

    doc = (Path(__file__).parents[2] / "docs" / "SCENARIO.md").read_text(encoding="utf-8")
    section = doc[doc.index("## Mode cahier") :]
    raw = json.loads(re.search(r"```json\n(.*?)```", section, re.S).group(1))
    report = validate_scenario(raw)
    assert report.ok and not report.fixes, report.to_dict()


# --- Player inputs (S08e) --------------------------------------------------------------------


def test_cone_cahier_camera_never_goes_back_up_for_a_short_line():
    report = validate_scenario(load("cone-cahier"))
    cams = resolve_layout(report.scenario)["cahier"]["camera"]
    full = [c for c in cams if c["view"][2] == 1600]  # zoom 1 (S08f: zoomed out views aside)
    ys = [c["view"][1] for c in full]
    assert ys == sorted(ys)  # at zoom 1, the camera only goes down
    by = {(c["step"], c["beat"]): c for c in cams}
    # the clock runs and h = ... changes: the cone and the graph together (S08f2: in a row)
    both = by[("s2", "beats[2]")]
    v = Rect(*both["view"])
    assert not both.get("zoom") and both["figures"] == ["cone", "graphe"]
    assert v.w >= 1600 and v.w / v.h == pytest.approx(16 / 9, rel=1e-4)
    # a section is written while the water is pointed at: the title is whole in the view
    title = resolve_layout(report.scenario)["els"]["section:s4:0"]["box"]
    assert shows(Rect(*by[("s4", "beats[0]")]["view"]), Rect(*title))


def out_box(report, el_id: str) -> list[float]:
    return resolve_layout(report.scenario)["els"][el_id]["box"]


def test_view_is_kept_while_it_shows_the_focus():
    from app.scenario.layout import camera_view

    prev = Rect(0, 500, 1600, 900)
    assert camera_view(Rect(24, 900, 300, 60), prev) == prev
    moved = camera_view(Rect(24, 1350, 300, 60), prev)  # under the subtitle band: it moves
    assert moved.y > prev.y and moved.bottom - 96 >= 1410 - 0.01
    up = camera_view(Rect(24, 200, 300, 60), prev)
    assert up.y <= 200 - MARGIN


def test_animation_alone_zooms_on_the_figure_it_moves():
    raw = lesson(
        [
            text("a"),
            figure("f", [circle("c1", r="20 + k")], **{"with": "a"}),
            figure("g", [circle("c2")]),
        ],
        [{"do": "animate", "var": "k", "to": 30, "dur": 2}],
        vars_=[{"name": "k", "init": 0, "min": 0, "max": 40}],
    )
    report = validate_scenario(raw)
    assert report.ok, report.to_dict()
    cam = resolve_layout(report.scenario)["cahier"]["camera"]
    assert cam[1]["zoom"] and cam[1]["focus"] == out_box(report, "f")


def test_blocks_give_the_whole_box_of_each_block():
    report = validate_scenario(load("cone-cahier"))
    out = resolve_layout(report.scenario)
    blocks = {b["id"]: b for b in out["cahier"]["blocks"]}
    assert blocks["t_cone"] == {"id": "t_cone", "kind": "text", "box": out["els"]["t_cone"]["box"]}
    # at its final place: side by side with the graph on figures + marge (S08n row)
    assert (
        blocks["cone"]["kind"] == "figure" and blocks["cone"]["box"] == out["els"]["cone"]["final"]
    )
    assert blocks["cone"]["box"][0] == WIDE_COL[0]
    assert blocks["section:s1:0"]["kind"] == "section"
    assert blocks["ask:s3"]["kind"] == "ask"
    assert "lbl_h" not in blocks and "ax" not in blocks  # inside a figure
    long = validate_scenario(lesson([text("p", "Un paragraphe " * 20)]))
    box = resolve_layout(long.scenario)["cahier"]["blocks"][0]["box"]
    assert box[3] > 100  # several lines: one box


def note(el_id: str, lines: list[str], **kw) -> dict:
    return {
        "do": "draw",
        "el": {"type": "note", "id": el_id, "title": "Rappel", "lines": lines, **kw},
    }


def test_note_goes_in_the_marge_next_to_the_text():
    report = validate_scenario(
        lesson([text("a"), text("b"), note("n", ["V = 1/3 pi r^2 h"])], [text("c")])
    )
    assert report.ok, report.to_dict()
    out = resolve_layout(report.scenario)
    n, b = out["els"]["n"], out["els"]["b"]
    assert n["block"] == "note" and n["folded"] == n["unfolded"]
    x, y, w, _ = n["unfolded"]
    assert x == MARGE_COL[0] and w == MARGE_COL[1] and y == pytest.approx(b["box"][1])
    assert {"id": "n", "kind": "note", "box": n["unfolded"]} in out["cahier"]["blocks"]


def test_note_too_tall_for_the_notebook_is_refused():
    lines = ["Une ligne de la fiche qui est assez longue pour passer à la ligne."] * 8
    sketch = [circle("s1", 140, 90, 60)]
    report = validate_scenario(lesson([text("a"), note("n", lines, sketch=sketch)]))
    assert any(p["type"] == "note_size" for p in report.to_dict()["errors"]), report.to_dict()


def test_pages_prompt_index_does_not_list_in():
    from app.scenario.prompt import element_index

    assert not any("in?:" in line for line in element_index())


# --- Aside blocks (S08i) ------------------------------------------------------------------------


def aside_list(el_id: str = "prog", items: tuple[str, ...] = ("Le volume", "La vitesse")) -> dict:
    return {"do": "draw", "el": {"type": "list", "id": el_id, "items": list(items), "aside": True}}


def test_aside_goes_in_the_right_column_aligned_with_the_text_being_written():
    from app.scenario.layout import ASIDE_PAD, ASIDE_TEXT_W, ASIDE_W

    p = placed(lesson([{"do": "section", "title": "1. Début"}, text("a"), aside_list(), text("b")]))
    a, b, prog = p.boxes["a"], p.boxes["b"], p.boxes["prog"]
    card = p.aside_cards["prog"]
    assert (card.x, card.y, card.w) == (MARGE_COL[0], a.y, ASIDE_W) and ASIDE_W == MARGE_COL[1]
    assert (prog.x, prog.y) == (card.x + ASIDE_PAD, card.y + ASIDE_PAD)
    assert card.bottom == pytest.approx(prog.bottom + ASIDE_PAD)
    assert prog.w <= ASIDE_TEXT_W
    assert b.y == pytest.approx(a.bottom + BLOCK_GAP)  # the text column goes on below `a`
    # S08n: a figure written next goes in `figures`, next to its text and beside the card
    p = placed(
        lesson([text("a"), aside_list(), text("b"), figure("f", [circle("c1")], **{"with": "b"})])
    )
    assert p.figures["f"].y == pytest.approx(p.boxes["b"].y)
    assert p.figures["f"].right < p.aside_cards["prog"].x


def test_aside_is_resolved_with_its_card_and_needs_cahier():
    raw = lesson([{"do": "section", "title": "1. Début"}, text("a"), aside_list()])
    out = resolve_layout(check_scenario(raw))
    el = out["els"]["prog"]
    assert el["block"] == "text" and len(el["aside"]) == 4
    assert el["box"][0] > el["aside"][0]
    raw = lesson(
        [
            {
                "do": "draw",
                "el": {
                    "type": "text",
                    "id": "t",
                    "text": "x",
                    "aside": True,
                    "at": {"zone": "main"},
                },
            }
        ],
        layout="pages",
    )
    with pytest.raises(ScenarioInvalid, match="aside"):
        check_scenario(raw)
    raw = lesson(
        [
            text("a"),
            figure("f", [circle("c1")]),
            {
                "do": "draw",
                "el": {
                    "type": "text",
                    "id": "t",
                    "text": "x",
                    "aside": True,
                    "at": {"near": "c1"},
                    "in": "f",
                },
            },
        ]
    )
    with pytest.raises(ScenarioInvalid, match="aside"):
        check_scenario(raw)


def test_asides_written_in_a_row_share_one_card():
    from app.scenario.layout import ASIDE_PAD

    title = {
        "do": "draw",
        "el": {"type": "text", "id": "t_prog", "text": "**Au programme**", "aside": True},
    }
    p = placed(
        lesson(
            [text("a"), title, aside_list()],
            [
                text("b"),
                {
                    "do": "draw",
                    "el": {"type": "text", "id": "t_rappel", "text": "Rappel", "aside": True},
                },
            ],
        )
    )
    card = p.aside_cards["t_prog"]
    assert "prog" not in p.aside_cards
    assert p.boxes["prog"].y > p.boxes["t_prog"].bottom
    # `b` is written under `a`, still next to the card: the reminder joins it too
    assert "t_rappel" not in p.aside_cards
    assert p.boxes["t_rappel"].y > p.boxes["prog"].bottom
    assert card.bottom == pytest.approx(p.boxes["t_rappel"].bottom + ASIDE_PAD)
    # a section closes the card
    p = placed(
        lesson(
            [text("a"), title], [{"do": "section", "title": "2. Suite"}, text("b"), aside_list()]
        )
    )
    assert set(p.aside_cards) == {"t_prog", "prog"}
