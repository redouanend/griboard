"""SN3: `annotate`, a short remark added later next to an element already written. The code
turns it into a small text placed near its target; a wrong one is left out, never an error."""

import pytest

from app.scenario import validate_scenario as check_scenario
from app.scenario.models import ANNOTATE_GAP
from app.scenario.report import Problem
from app.scenario.resolve import resolve_layout
from app.scenario.validate import _drop_annotations, validate_scenario, validate_step

from .test_cahier import lesson, text

NOTE = {"do": "annotate", "id": "a", "text": "en m/s"}


def _annotations(scenario) -> list:
    return [
        act.el
        for step in scenario.steps
        for beat in step.beats
        for act in beat.do
        if act.do == "draw" and getattr(act.el, "points_to", None)
    ]


def test_an_annotation_becomes_a_small_text_near_its_target():
    raw = lesson([text("a", "v = 12")], [text("b", "La suite.")], [NOTE])
    report = validate_scenario(raw)
    assert report.ok, report.errors
    (el,) = _annotations(report.scenario)
    assert (el.type, el.text, el.size, el.points_to) == ("text", "en m/s", "s", "a")
    assert (el.at.near, el.at.side, el.at.gap) == ("a", "right", ANNOTATE_GAP)
    assert not any(a.do == "annotate" for s in report.scenario.steps for b in s.beats for a in b.do)
    els = resolve_layout(report.scenario)["els"]
    assert els[el.id]["near"]["id"] == "a" and els[el.id]["near"]["gap"] == ANNOTATE_GAP


def test_an_annotation_without_arrow_stays_close():
    raw = lesson([text("a", "v = 12")], [{**NOTE, "arrow": False, "side": "below"}])
    report = validate_scenario(raw)
    assert report.ok, report.errors
    (el,) = _annotations(report.scenario)
    assert el.at.gap == 16  # the side may be moved by the geometry when there is no room


@pytest.mark.parametrize(
    ("act", "why"),
    [
        ({**NOTE, "id": "nowhere"}, "unknown element"),
        ({**NOTE, "id": "gone"}, "was erased"),
        ({**NOTE, "text": "x" * 61}, "text"),
        ({**NOTE, "side": "around"}, "side"),
        ({"do": "annotate", "id": "a"}, "text"),
        ({**NOTE, "id": 3}, "id"),
        ({**NOTE, "colour": "red"}, "colour"),
    ],
)
def test_a_wrong_annotation_is_left_out_not_refused(act, why):
    raw = lesson(
        [text("a"), text("gone")],
        [{"do": "erase", "ids": ["gone"]}],
        [act, text("b", "La suite.")],
    )
    fixes: list = []
    scenario = check_scenario(raw, fixes=fixes)
    assert [a.el.id for a in scenario.steps[0].beats[-1].do] == ["b"]  # the rest is kept
    (fix,) = [f for f in fixes if "left out" in f[2]]
    assert fix[2].startswith("annotate: left out") and why in fix[2]
    report = validate_scenario(raw)
    assert report.ok, report.errors
    assert not _annotations(report.scenario)


def test_an_annotation_without_room_is_moved_or_left_out_by_the_geometry():
    # nothing fits to the left of a block of the text column: moved by the fixes, else dropped
    raw = lesson([text("a", "v = 12")], [{**NOTE, "side": "left", "text": "x" * 60}])
    report = validate_scenario(raw)
    assert report.ok, report.errors
    assert all(el.at.side != "left" for el in _annotations(report.scenario))
    # an error that names an annotation drops it (and only it)
    scenario = validate_scenario(
        lesson([text("a", "v = 12")], [NOTE, text("b", "Suite.")])
    ).scenario
    (el,) = _annotations(scenario)
    assert not _drop_annotations(
        scenario.steps, [Problem("overlap", "s1", "beats[0]", ("a", "b"), "x")]
    )
    (fix,) = _drop_annotations(
        scenario.steps, [Problem("overlap", "s1", "beats[1]", (el.id, "b"), "x")]
    )
    assert fix.id == "a" and fix.msg.startswith("annotate: left out")
    assert not _annotations(scenario)
    assert [a.el.id for a in scenario.steps[0].beats[-1].do] == ["b"]


def test_a_step_alone_is_never_refused_for_its_annotation():
    raw = lesson([text("a", "v = 12")], [{**NOTE, "id": "nowhere"}, text("b", "Suite.")])
    report = validate_step(raw["steps"][0], check_scenario(raw).header)
    assert report.ok, report.errors
    assert any("annotate: left out" in f.msg for f in report.fixes)
