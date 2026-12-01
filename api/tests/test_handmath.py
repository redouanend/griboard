"""Handwritten formulas (S08i): glyph file up to date, API boxes against the browser's."""

import json
from pathlib import Path

import pytest

from app.scenario import handmath
from app.scenario.tex import tex_extent

FIXTURE = Path(__file__).parent / "fixtures" / "math_boxes_hand.json"
_DATA = json.loads(FIXTURE.read_text("utf-8"))


def test_glyph_file_is_up_to_date():
    assert handmath.OUT.read_text("utf-8") == handmath.render_ts(), (
        "run: uv run python -m app.scenario.handmath --write"
    )


def test_glyphs_cover_letters_digits_and_common_operators():
    for key, glyphs in handmath.hand_glyphs().items():
        missing = [c for c in handmath.LETTERS + handmath.DIGITS + "+=()" if c not in glyphs]
        assert not missing, (key, missing)


def test_hand_box_is_the_widest_font():
    w, h, d = handmath.char_box("x")
    for glyphs in handmath.hand_glyphs().values():
        assert glyphs["x"][2] <= w and glyphs["x"][0] <= h


@pytest.mark.parametrize(
    "tex,display", [tuple(f) for f in _DATA["formulas"]], ids=range(len(_DATA["formulas"]))
)
def test_estimate_holds_every_font_and_is_at_most_40_percent_larger(tex, display):
    """Never smaller than the box of any font: the browser (MathJax with the handwriting
    glyphs, web/src/lib/board/handmath.test.ts) against the API estimate, for MathJax-Fira and
    the three handwriting fonts."""
    ew, eh = tex_extent(tex, display, ink=False)
    for font, boxes in _DATA["boxes"].items():
        w, h = boxes[tex]
        assert ew >= w, (font, ew, w)
        assert eh >= h, (font, eh, h)
    # measured with the widest font (as plain text): at most 40 % larger than its box
    widest = max(b[tex][0] for b in _DATA["boxes"].values())
    tallest = max(b[tex][1] for b in _DATA["boxes"].values())
    assert ew <= 1.4 * widest, ew / widest
    assert eh <= 1.4 * tallest, eh / tallest


# --- Cream paper (S08i) ---------------------------------------------------------------------------


def test_contrast_is_checked_against_the_cream_paper():
    from app.scenario.colors import LIGHT_BOARD, STROKE_MIN, TEXT_MIN, check_light, ratio
    from app.scenario.engines import PALETTE

    assert LIGHT_BOARD == "#FBF8F1"
    # the default ink and the engine palette stay readable on cream, the felt-pen red visible
    for color in ("#2B2B2B", *PALETTE):
        assert ratio(color, LIGHT_BOARD) >= TEXT_MIN, color
    assert ratio("#D2553F", LIGHT_BOARD) >= STROKE_MIN
    # a grey that just passes on white fails on cream (darker paper) and is darkened
    grey = "#767676"
    assert ratio(grey, "#FFFFFF") >= TEXT_MIN
    check = check_light(grey, TEXT_MIN)
    assert not check.ok and check.fixed and check.fixable
    assert ratio(check.fixed, LIGHT_BOARD) >= TEXT_MIN
