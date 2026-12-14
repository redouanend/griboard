"""Broken scenarios are refused with a message that gives the right path."""

import copy
import json
from pathlib import Path

import pytest

from app.scenario import ScenarioInvalid, validate_scenario

EXAMPLES = Path(__file__).parents[1] / "app" / "scenario" / "exemples"
_CACHE = {n: json.loads((EXAMPLES / f"{n}.json").read_text("utf-8")) for n in ("cone", "pont")}


def ex(name: str = "cone") -> dict:
    return copy.deepcopy(_CACHE[name])


def beat(raw: dict, step: int, beat_i: int = 0) -> dict:
    return raw["steps"][step]["beats"][beat_i]


def refused(raw: dict) -> list:
    with pytest.raises(ScenarioInvalid) as err:
        validate_scenario(raw)
    return err.value.issues


def assert_issue(raw: dict, path: str, msg: str) -> None:
    issues = refused(raw)
    hits = [i for i in issues if i.path == path and msg in i.msg]
    assert hits, "\n".join(str(i) for i in issues)


def test_reference_to_a_future_element():
    raw = ex()
    beat(raw, 0)["do"].append({"do": "highlight", "id": "h_curve"})
    assert_issue(raw, "steps[0]{s1}.beats[0].do[4].id", "unknown element 'h_curve'")


def test_anchor_to_a_future_element():
    raw = ex()
    beat(raw, 0, 1)["do"][1]["el"]["at"]["near"] = "water"
    assert_issue(raw, "steps[0]{s1}.beats[1].do[1].el{lbl_h}.at.near", "unknown element 'water'")


def test_unknown_zone():
    raw = ex()
    beat(raw, 0)["do"][0]["el"]["at"] = {"zone": "nowhere"}
    assert_issue(raw, "steps[0]{s1}.beats[0].do[0].el{title}.at.zone", "unknown zone 'nowhere'")


def test_board_zone_only_exists_on_its_board():
    raw = ex("pont")  # "calc" of b1 is redefined on b2: remove it there
    raw["steps"][4]["board"]["zones"] = []
    assert_issue(raw, "steps[4]{s5}.beats[1].do[0].el{f_m}.at.zone", "unknown zone 'calc'")


@pytest.mark.parametrize("field", ["x", "y", "font"])
def test_text_with_coordinates_or_font(field):
    # G1: an unknown field is removed by the code (a fix), never a refusal
    raw = ex()
    beat(raw, 0)["do"][0]["el"][field] = 10
    fixes: list = []
    scenario = validate_scenario(raw, fixes=fixes)
    assert not hasattr(scenario.steps[0].beats[0].do[0].el, field)
    assert any(f"unknown field `{field}`" in f[2] for f in fixes)


def test_question_without_answer():
    raw = ex()
    del raw["steps"][2]["question"]["answer"]
    assert_issue(raw, "steps[2]{s3}.question.answer", "Field required")


def test_question_step_without_question():
    raw = ex()
    del raw["steps"][2]["question"]
    assert_issue(raw, "steps[2]{s3}", "a question step needs a question")


def test_choice_index_out_of_choices():
    raw = ex()
    raw["steps"][2]["question"]["answer"]["index"] = 5
    assert_issue(raw, "steps[2]{s3}.question", "out of the choices")


@pytest.mark.parametrize("color", ["blue", "#12345G", "#1234"])
def test_invalid_color(color):
    raw = ex()
    beat(raw, 0)["do"][1]["el"]["color"] = color
    assert_issue(raw, "steps[0]{s1}.beats[0].do[1].el{rim}.color", "String should match pattern")


def test_header_zone_in_subtitle_band():
    raw = ex()
    raw["header"]["zones"][0]["h"] = 760
    assert_issue(raw, "header.zones[0]{calc}", "overlaps the subtitle band")


def test_board_zone_in_thumbnail_corner():
    raw = ex("pont")
    raw["steps"][4]["board"]["zones"][0].update(x=40, y=40)
    assert_issue(raw, "steps[4]{s5}.board.zones[0]{calc}", "overlaps the thumbnail corner")


def test_first_board_may_use_the_corner():
    raw = ex("pont")
    raw["steps"][0]["board"]["zones"][0].update(x=40, y=40)
    validate_scenario(raw)


def test_drawing_in_thumbnail_corner_of_a_later_board():
    raw = ex("pont")
    dot = {"type": "point", "id": "stray", "x": 100, "y": 100}
    beat(raw, 4)["do"].append({"do": "draw", "el": dot})
    assert_issue(raw, "steps[4]{s5}.beats[0].do[6].el{stray}", "is in the thumbnail corner")


def test_reference_to_an_element_of_a_previous_board():
    raw = ex("pont")
    beat(raw, 4)["do"].append({"do": "highlight", "id": "beam"})
    assert_issue(raw, "steps[4]{s5}.beats[0].do[6].id", "is on board 'b1'")


def test_reference_to_an_erased_element():
    raw = ex()
    beat(raw, 3, 1)["do"].append({"do": "point", "id": "fast_slow"})
    assert_issue(raw, "steps[3]{s4}.beats[1].do[2].id", "was erased")


def test_element_from_a_solution_is_not_available_later():
    raw = ex()
    beat(raw, 6)["do"].append({"do": "highlight", "id": "f_sol"})
    assert_issue(raw, "steps[6]{s7}.beats[0].do[1].id", "only exists in the solution")


def test_unknown_variable_in_binding():
    raw = ex()
    beat(raw, 1)["do"][0]["el"]["points"][1][1] = "700 - 40 * depth"
    assert_issue(raw, "steps[1]{s2}.beats[0].do[0].el{water}.points[1][1]", "unknown name 'depth'")


def test_forbidden_characters_in_expression():
    raw = ex()
    raw["header"]["defs"][0]["expr"] = "__import__('os')"
    assert_issue(raw, "header.defs[0].expr", "String should match pattern")


def test_animate_out_of_bounds_and_unknown_variable():
    raw = ex()
    beat(raw, 6, 1)["do"][0]["to"] = 500
    beat(raw, 6, 2)["do"][0]["var"] = "time"
    assert_issue(raw, "steps[6]{s7}.beats[1].do[0]", "outside [0, 50]")
    assert_issue(raw, "steps[6]{s7}.beats[2].do[0].var", "unknown variable 'time'")


def test_empty_beat_and_empty_step():
    raw = ex()
    beat(raw, 0)["say"] = ""
    raw["steps"][1]["beats"] = []
    issues = refused(raw)
    paths = {i.path for i in issues}
    assert "steps[0]{s1}.beats[0].say" in paths
    assert "steps[1]{s2}.beats" in paths


def test_first_step_must_open_a_board():
    raw = ex()
    del raw["steps"][0]["board"]
    assert_issue(raw, "steps[0]{s1}.board", "the first step must open a board")


def test_steps_must_follow_the_plan():
    raw = ex()
    raw["steps"][1]["id"] = "s9"
    assert_issue(raw, "steps[1]{s9}.id", "expected step 's2' here")


def test_curve_must_be_on_an_axes():
    raw = ex()
    beat(raw, 1, 1)["do"][1]["el"]["on"] = "rim"
    assert_issue(raw, "steps[1]{s2}.beats[1].do[1].el{h_curve}.on", "expected 'axes'")


def test_overlap_with_unknown_element():
    """M4: an overlap naming an unknown element is left out (noted), never a refusal."""
    raw = ex()
    n = len(raw["steps"][0]["overlaps"])
    raw["steps"][0]["overlaps"].append({"ids": ["rim", "ghost"], "why": "test"})
    fixes: list = []
    scenario = validate_scenario(raw, fixes=fixes)
    assert len(scenario.steps[0].overlaps) == n
    assert ("s1", "ghost", "overlaps: unknown element 'ghost' left out") in fixes


def test_error_message_is_readable():
    raw = ex()
    beat(raw, 0)["do"][0]["el"]["size"] = "enorme"  # G1: far from every size: refused
    with pytest.raises(ScenarioInvalid) as err:
        validate_scenario(raw)
    assert str(err.value) == (
        "steps[0]{s1}.beats[0].do[0].el{title}.size: Input should be 's', 'm', 'l' or 'xl'"
    )


# T2: one table for the refusals of a single field of a drawn element (were 5 tests)
@pytest.mark.parametrize(
    ("step", "do", "field", "value", "path", "msg"),
    [
        (
            1,
            2,
            "id",
            "title",
            "steps[1]{s2}.beats[0].do[2].el{title}",
            "duplicate element id 'title'",
        ),  # duplicate_id
        (
            0,
            2,
            "y2",
            860,
            "steps[0]{s1}.beats[0].do[2].el{cone_l}",
            "is in the subtitle band",
        ),  # drawing_in_subtitle_band
        (
            0,
            1,
            "cx",
            1590,
            "steps[0]{s1}.beats[0].do[1].el{rim}",
            "outside the board",
        ),  # drawing_outside_the_board
        (
            1,
            1,
            "cy",
            "eval(h)",
            "steps[1]{s2}.beats[0].do[1].el{surface}.cy",
            "unknown function 'eval'",
        ),  # unknown_function_in_binding
        (
            1,
            2,
            "text",
            "h = {{height:1}} ft",
            "steps[1]{s2}.beats[0].do[2].el{h_val}.text",
            "unknown name 'height'",
        ),  # unknown_variable_in_text_placeholder
    ],
)
def test_a_wrong_field_of_an_element_is_refused(step, do, field, value, path, msg):
    raw = ex()
    beat(raw, step)["do"][do]["el"][field] = value
    assert_issue(raw, path, msg)
