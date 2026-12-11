"""T4: the board in four named zones (`fil`, `visuel`, `programme`, `aparte`), a blank zone
when a step no longer fits the screen, and what the code refuses (the same content twice, a
graph without ticks nor axis names). Old lessons (no `quatre_zones`) keep their layout.
Layout only: no model, no paid call."""

import pytest

from app.generation.prompts import level_header
from app.scenario import validate_scenario as check_scenario
from app.scenario.layout import (
    FIGURE_COL,
    MARGE_COL,
    PAGE_ROOM,
    TEXT_COL,
    ZONE_NAMES,
    Rect,
)
from app.scenario.models import Header
from app.scenario.resolve import resolve_layout
from app.scenario.validate import _Pass, _Shared, validate_scenario

LONG = "Une ligne de texte assez longue pour remplir une bonne partie de la colonne de gauche."


def lesson(*steps: list[list[dict]], zones: bool = True) -> dict:
    """Explain steps, each a list of beats (lists of actions)."""
    header = {
        "version": 1,
        "lang": "fr",
        "layout": "cahier",
        "title": "Test",
        "mode": "notion",
        "plan": [
            {"id": f"s{k + 1}", "title": f"Étape {k + 1}", "kind": "explain", "dur": 30}
            for k in range(len(steps))
        ],
    }
    if zones:
        header["quatre_zones"] = True
    return {
        "header": header,
        "steps": [
            {
                "id": f"s{k + 1}",
                "kind": "explain",
                "beats": [{"say": "Et voilà.", "do": b} for b in beats],
            }
            for k, beats in enumerate(steps)
        ],
    }


def text(el_id: str, words: str = "Une ligne de texte.", **kw) -> dict:
    return {"do": "draw", "el": {"type": "text", "id": el_id, "text": words, **kw}}


def section(title: str) -> dict:
    return {"do": "section", "title": title}


def figure(el_id: str, items: list[dict], w: float = 400, h: float = 300, **kw) -> dict:
    return {
        "do": "draw",
        "el": {"type": "figure", "id": el_id, "w": w, "h": h, "items": items, **kw},
    }


def dot(el_id: str) -> dict:
    return {"type": "circle", "id": el_id, "cx": 60, "cy": 60, "r": 20}


def placed(raw: dict) -> _Pass:
    return _Pass(check_scenario(raw), 0, _Shared())


def test_the_four_zones_are_named_and_reserved_from_the_header():
    report = validate_scenario(lesson([[section("1. Début"), text("a")]]))
    assert report.ok, report.errors
    zones = resolve_layout(report.scenario)["cahier"]["zones"]
    assert tuple(zones) == ZONE_NAMES
    fil, visuel, programme, aparte = (Rect(*zones[k]) for k in ZONE_NAMES)
    assert fil.x == TEXT_COL[0] and 0.33 <= fil.w / 1600 <= 0.40  # about 35 % (39 %)
    assert visuel.x == FIGURE_COL[0] and fil.right < visuel.x
    assert programme.x == aparte.x == MARGE_COL[0] and visuel.right < programme.x
    # the post-it at the top right, reserved for the plan; the aside zone under it
    assert programme.y < 100 and programme.h > 64
    assert aparte.y >= programme.bottom


def test_an_old_lesson_has_no_zones_and_keeps_its_layout():
    raw = lesson([[section("1. Début"), text("a")]], zones=False)
    out = resolve_layout(validate_scenario(raw).scenario)["cahier"]
    assert "zones" not in out and "vierges" not in out
    new = resolve_layout(validate_scenario(lesson([[section("1. Début"), text("a")]])).scenario)
    assert new["cahier"]["blocks"] == out["blocks"]  # one step: the same place


def test_the_model_may_name_a_zone_and_nothing_overlaps():
    p = placed(
        lesson(
            [
                [
                    text("a", LONG),
                    text("b", "Rappel : la dérivée.", zone="aparte"),
                    text("c", "Un mot au centre.", zone="visuel"),
                    figure("f", [dot("d1")], w=300, h=200, zone="fil"),
                    figure("g", [dot("d2")], w=300, h=200),
                ]
            ]
        )
    )
    a, b, c = p.boxes["a"], p.boxes["b"], p.boxes["c"]
    assert a.x == TEXT_COL[0]
    assert b.x >= MARGE_COL[0]  # an aside card
    assert c.x == FIGURE_COL[0]
    f, g = p.figures["f"], p.figures["g"]
    assert f.x == TEXT_COL[0] and f.y >= a.bottom  # a small figure in the left column
    assert g.x == FIGURE_COL[0] and g.y >= c.bottom
    boxes = [a, b, c, p.fig_box("f", 0), p.fig_box("g", 0)]
    for i, r in enumerate(boxes):
        for s in boxes[i + 1 :]:
            assert not r.intersects(s), (r, s)


def test_a_step_that_no_longer_fits_opens_a_blank_zone_and_the_camera_goes_there():
    long_step = [[section("1. Début")] + [text(f"a{k}", LONG) for k in range(8)]]
    second = [[section("2. Suite"), text("b0", LONG), text("b1", LONG), text("b2", LONG)]]
    report = validate_scenario(lesson(long_step, second))
    assert report.ok, report.errors
    p = _Pass(report.scenario, 0, _Shared())
    assert "s2" in p.blanks
    top = p.blanks["s2"]
    assert top > p.boxes["a7"].bottom  # under everything written
    out = resolve_layout(report.scenario)["cahier"]
    assert out["vierges"] == [{"step": "s2", "y": pytest.approx(top, abs=0.01)}]
    first = next(c for c in out["camera"] if c["step"] == "s2")
    view = Rect(*first["view"])
    assert view.y <= top <= view.y + 100 and view.w == 1600  # the top of the blank zone
    # a short step still fits its screen: no blank zone
    short = validate_scenario(lesson([[section("1."), text("a")]], [[section("2."), text("b")]]))
    assert _Pass(short.scenario, 0, _Shared()).blanks == {}
    assert PAGE_ROOM < 900


def test_the_same_content_twice_is_refused():
    words = "La dérivée mesure la pente de la tangente."
    raw = lesson([[text("a", words), text("b", words, aside=True)]])
    report = validate_scenario(raw)
    assert not report.ok
    assert [e.type for e in report.errors] == ["duplicate"]
    assert report.errors[0].ids == ("b", "a")
    # old lessons: not checked; in one zone, a block may come back (a step recalls it)
    assert validate_scenario(
        lesson([[text("a", words), text("b", words, aside=True)]], zones=False)
    ).ok
    assert validate_scenario(lesson([[text("a", words)], [text("b", words)]])).ok


def _axes(**kw) -> dict:
    el = {
        "type": "axes",
        "id": "ax",
        "x": 40,
        "y": 20,
        "w": 300,
        "h": 200,
        "xr": [0, 5],
        "yr": [0, 5],
    }
    return {"type": "figure", "id": "f", "w": 400, "h": 280, "items": [el | kw]}


@pytest.mark.parametrize(
    ("kw", "ok"),
    [
        ({"ticks": False}, False),
        ({"ticks": False, "xlabel": "temps"}, True),
        ({}, True),
    ],
)
def test_a_graph_without_ticks_nor_axis_names_is_refused(kw, ok):
    raw = lesson([[text("a"), {"do": "draw", "el": _axes(**kw)}]])
    report = validate_scenario(raw)
    assert report.ok is ok, report.errors
    if not ok:
        assert [e.type for e in report.errors] == ["axes"]


def test_a_new_notebook_lesson_is_laid_out_in_zones():
    base = {
        "version": 1,
        "lang": "fr",
        "title": "T",
        "mode": "notion",
        "plan": [{"id": "s1", "title": "Un", "kind": "explain", "dur": 30}],
    }
    assert level_header(Header.model_validate(base | {"layout": "cahier"})).quatre_zones
    assert not level_header(Header.model_validate(base)).quatre_zones  # pages: never
    # the model cannot set it: outside the schema
    assert "quatre_zones" not in Header.model_json_schema()["properties"]
