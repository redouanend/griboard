"""S08n: the notebook in three zones, wrapped with the student's font."""

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.scenario.layout import TEXT_COL, TEXT_PAD
from app.scenario.metrics import (
    CAHIER_SIZES_PX,
    board_font,
    line_height,
    measure_text,
    plain_width,
    student_font,
    tex_box,
)
from app.scenario.resolve import resolve_layout
from app.scenario.validate import validate_scenario

from .test_cahier import lesson, text

LONG = (
    "Le volume d'un cône est le tiers de celui du cylindre qui a la même base et la même "
    "hauteur : on le voit en remplissant trois cônes d'eau pour remplir un seul cylindre."
)


def test_caveat_is_narrower_and_shorter_than_the_widest_font():
    px = CAHIER_SIZES_PX["m"]
    with board_font("Caveat"):
        cav_w, cav_line = plain_width(LONG, px), line_height(px)
    assert cav_w < 0.85 * plain_width(LONG, px)
    assert cav_line < line_height(px)
    with board_font("Caveat"):  # the cache is per font
        assert plain_width(LONG, px) == cav_w


def test_unknown_font_measures_prudently():
    with board_font("Comic"):
        wide = plain_width(LONG, 32)
    assert wide == plain_width(LONG, 32)


def block_h(raw: dict, font: str | None) -> tuple[float, int]:
    with student_font(font):
        report = validate_scenario(raw)
        assert report.ok, report.to_dict()
        el = resolve_layout(report.scenario)["els"]["a"]
    return el["box"][3], len(el["lines"])


def test_a_paragraph_wrapped_with_caveat_is_shorter_than_with_the_widest_font():
    raw = lesson([text("a", LONG)])
    (prudent_h, prudent_n), (caveat_h, caveat_n) = block_h(raw, None), block_h(raw, "Caveat")
    assert caveat_n < prudent_n and caveat_h < prudent_h
    # and the lines still fit the zone with Caveat
    with board_font("Caveat"):
        box = measure_text(LONG, CAHIER_SIZES_PX["m"], TEXT_COL[1] - 2 * TEXT_PAD)
    assert box.lines == caveat_n and box.w <= TEXT_COL[1] - 2 * TEXT_PAD


def test_labels_inside_figures_stay_prudent():
    raw = lesson(
        [
            text("a"),
            {
                "do": "draw",
                "el": {
                    "type": "figure",
                    "id": "f",
                    "w": 400,
                    "h": 300,
                    "items": [
                        {"type": "circle", "id": "c", "cx": 100, "cy": 100, "r": 40},
                        {"type": "text", "id": "lbl", "text": LONG[:40], "at": {"near": "c"}},
                    ],
                },
            },
        ]
    )
    with student_font("Caveat"):
        caveat = resolve_layout(validate_scenario(raw).scenario)["els"]["lbl"]["box"]
    prudent = resolve_layout(validate_scenario(raw).scenario)["els"]["lbl"]["box"]
    assert caveat == prudent


def test_a_formula_too_wide_for_calculs_is_refused_whatever_the_font():
    terms = 4
    while tex_box(" + ".join(f"x_{{{i}}}" for i in range(terms)), 26, True)[0] < 700:
        terms += 1
    tex = " + ".join(f"x_{{{i}}}" for i in range(terms))
    raw = lesson([{"do": "draw", "el": {"type": "math", "id": "m", "tex": tex}}])
    with student_font("Caveat"):
        report = validate_scenario(raw)
    assert any(p.type == "column" for p in report.errors), report.to_dict()


def test_a_long_word_is_checked_with_the_widest_font():
    """Wrapped with Caveat, but its width is checked as if any font could be chosen."""
    px = CAHIER_SIZES_PX["s"]
    word = "a"
    while True:
        with board_font("Caveat"):
            narrow = plain_width(word, px)
        if plain_width(word, px) > TEXT_COL[1]:
            break
        word += "m"
    assert narrow < TEXT_COL[1] - 2 * TEXT_PAD
    raw = lesson([text("a", word, size="s")])
    with student_font("Caveat"):
        report = validate_scenario(raw, fix=False)
    assert any(p.type == "column" for p in report.errors)


@pytest.mark.parametrize("font", ["Caveat", "Lexend", "Kalam", "ShadowsIntoLightTwo"])
def test_prepare_route_takes_the_student_font(font):
    raw = lesson([text("a", LONG)])
    body = TestClient(app).post(f"/scenario/preparer?police={font}", json=raw).json()
    assert body["ok"]
    lines = len(body["layout"]["els"]["a"]["lines"])
    default = TestClient(app).post("/scenario/preparer", json=raw).json()
    if font == "Caveat":  # the default
        assert default["layout"]["els"]["a"] == body["layout"]["els"]["a"]
    assert lines >= 1


def test_prepare_route_refuses_an_unknown_font():
    res = TestClient(app).post("/scenario/preparer?police=Comic", json=lesson([text("a")]))
    assert res.status_code == 422 and "police" in res.json()["detail"]
