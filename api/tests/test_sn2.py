"""SN2: crossing-out (`cross`) and a result framed after its explanation; a wrong one is left
out by the code and never refuses a step."""

import json
from pathlib import Path

import pytest

from app.scenario import validate_scenario as check_scenario
from app.scenario.clock import action_weight
from app.scenario.marks import Rect, extent
from app.scenario.models import MARK_KINDS, Mark
from app.scenario.resolve import resolve_layout
from app.scenario.validate import validate_scenario

from .test_cahier import circle, figure, lesson, text
from .test_marks import mark, marks_of

EXAMPLES = Path(__file__).parents[1] / "app" / "scenario" / "exemples"
FX = {"do": "draw", "el": {"type": "math", "id": "f_x", "tex": "\\frac{6}{3} = 2"}}


def test_cross_strikes_a_piece_of_a_text_and_stays_inside_it():
    raw = lesson(
        [text("a", "$3x$ $+ 5$ $- 5$ $= 12$")],
        [mark("cross", "a", text="$+ 5$"), mark("cross", "a", text="$- 5$")],
        [text("b", "$3x = 12$")],
    )
    got = marks_of(raw)
    m = got["cross|a|$+ 5$|1"]
    assert m["kind"] == "cross" and len(m["pieces"]) == 1
    x, y, w, h = m["pieces"][0]
    ext = extent("cross", [Rect(x, y, w, h)], True)
    assert (ext.x, ext.w, ext.y, ext.h) == pytest.approx((x - 3, w + 6, y, h))
    assert "cross|a|$- 5$|1" in got


def test_cross_on_a_whole_formula_and_its_time():
    got = marks_of(lesson([FX], [mark("cross", "f_x")]))
    assert got["cross|f_x||1"]["kind"] == "cross"
    assert "cross" in MARK_KINDS
    assert action_weight(Mark(do="cross", id="a")) == 0.4


@pytest.mark.parametrize(
    ("act", "why"),
    [
        (mark("cross", "nope"), "unknown element 'nope'"),
        (mark("cross", "a", text="absent"), "'absent' is not in the text"),
        (mark("cross", "f_x", text="6"), "a piece of a formula cannot be crossed out"),
        (mark("cross", "c1", text="x"), "not of a circle"),
        (mark("box", "c1"), "box frames a block of text"),
        (mark("box", "a", text="ligne"), "leave out `text`"),
        (mark("underline", "gone"), "was erased"),
        (mark("box", "nope"), "unknown element 'nope'"),
    ],
)
def test_a_wrong_cross_or_late_frame_is_left_out_not_refused(act, why):
    raw = lesson(
        [text("a"), text("gone"), figure("f", [circle("c1")]), FX],
        [{"do": "erase", "ids": ["gone"]}],
        [act, text("b", "La suite.")],
    )
    fixes: list = []
    scenario = check_scenario(raw, fixes=fixes)
    last = scenario.steps[0].beats[-1].do
    assert [a.do for a in last] == ["draw"]  # the rest of the beat is kept
    (fix,) = [f for f in fixes if "left out" in f[2]]
    assert fix[1] == act["id"] and fix[2].startswith(f"{act['do']}: left out") and why in fix[2]
    report = validate_scenario(raw)
    assert report.ok, report.errors
    assert not any(
        k.startswith(act["do"]) for k in resolve_layout(report.scenario).get("marks", {})
    )


def test_a_result_is_framed_or_underlined_in_a_later_beat():
    raw = lesson([FX], [text("why", "Car six divisé par trois fait deux.")], [mark("box", "f_x")])
    assert "box|f_x||1" in marks_of(raw)
    raw = lesson(
        [text("a", "Donc $x = 4$.")], [text("b")], [mark("underline", "a", text="$x = 4$")]
    )
    assert "underline|a|$x = 4$|1" in marks_of(raw)


def test_a_frame_in_the_beat_of_its_target_is_still_checked():
    # same beat: the usual refusal (the model is told), as before SN2
    from app.scenario import ScenarioInvalid

    with pytest.raises(ScenarioInvalid, match="leave out `text`"):
        check_scenario(lesson([text("a"), mark("box", "a", text="ligne")]))


@pytest.mark.parametrize("path", sorted(EXAMPLES.glob("*.json")), ids=lambda p: p.stem)
def test_older_scenarios_stay_valid_unchanged(path):
    raw = json.loads(path.read_text(encoding="utf-8"))
    fixes: list = []
    check_scenario(raw, fixes=fixes)
    assert not [f for f in fixes if "left out (" in f[2] and f[2].split(":")[0] in MARK_KINDS]
