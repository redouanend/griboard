"""S13z: a figure shows something (never a frame alone), two figures show different things."""

import pytest

from app.scenario import ScenarioInvalid
from app.scenario import validate_scenario as check_scenario

from .test_cahier import circle, figure, lesson, text


def rect(el_id: str, **kw) -> dict:
    return {"type": "rect", "id": el_id, "x": 40, "y": 40, "w": 260, "h": 200, **kw}


def label(el_id: str, words: str, x: float, y: float) -> dict:
    return {"type": "text", "id": el_id, "text": words, "at": {"center": [x, y]}}


def grid(prefix: str, values: list[str]) -> list[dict]:
    """A 2 x 2 grid of pixels: its frame, its two inner lines and its values."""
    lines = [
        {"type": "line", "id": f"{prefix}v", "x1": 170, "y1": 40, "x2": 170, "y2": 240},
        {"type": "line", "id": f"{prefix}h", "x1": 40, "y1": 140, "x2": 300, "y2": 140},
    ]
    spots = [(90, 70), (220, 70), (90, 170), (220, 170)]
    cells = [label(f"{prefix}n{i}", v, *spots[i]) for i, v in enumerate(values)]
    return [rect(f"{prefix}r"), *lines, *cells]


def problems(raw: dict) -> str:
    with pytest.raises(ScenarioInvalid) as err:
        check_scenario(raw)
    return " ".join(str(i) for i in err.value.issues)


def test_a_frame_alone_is_refused():
    # the capture of 07/12: « image = grille de pixels » drawn as an empty filled rectangle
    msg = problems(lesson([text("a"), figure("f", [rect("r1", fill="#AED6F1")])]))
    assert "empty_figure" in msg and "'f'" in msg


def test_a_figure_without_anything_is_refused():
    assert "empty_figure" in problems(lesson([text("a"), figure("f", [])]))


def test_content_drawn_later_in_the_same_step_counts():
    late = {"do": "draw", "el": {**circle("c1"), "in": "f"}}
    check_scenario(lesson([text("a"), figure("f", [rect("r1")])], [late, text("b")]))


def test_a_grid_with_its_cells_and_values_is_accepted():
    check_scenario(lesson([text("a"), figure("f", grid("g", ["0", "255", "128", "64"]))]))


def test_two_figures_of_the_same_drawing_are_refused():
    same = lesson(
        [text("a"), figure("f", grid("g", ["0", "255", "128", "64"]))],
        [text("b"), figure("f2", grid("k", ["0", "255", "128", "64"]))],
    )
    msg = problems(same)
    assert "same_figure" in msg and "'f2'" in msg and "'f'" in msg


def test_two_grids_with_other_values_are_accepted():
    check_scenario(
        lesson(
            [text("a"), figure("f", grid("g", ["0", "255", "128", "64"]))],
            [text("b"), figure("f2", grid("k", ["3", "1", "2", "0"]))],
        )
    )
