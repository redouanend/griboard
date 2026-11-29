"""Lesson time and animated variables (clock.py, S05): the rules the player follows."""

import json
from pathlib import Path

import pytest

from app.scenario.clock import (
    MIN_BEAT,
    Event,
    Tracks,
    beat_duration,
    build_lesson,
    build_tracks,
    ease,
    values_at,
)
from app.scenario.models import Scenario

EXAMPLES = Path(__file__).parents[1] / "app" / "scenario" / "exemples"


def _tracks(*events: Event) -> Tracks:
    return Tracks({"x": (0.0, 0.0, 10.0)}, list(events))


def test_beat_duration_counts_like_javascript():
    assert beat_duration("x" * 60) == pytest.approx(4)
    assert beat_duration("Oui.") == MIN_BEAT
    assert beat_duration("😀" * 30) == pytest.approx(4)  # UTF-16 code units, as in the browser


def test_animate_smooth_and_linear():
    smooth = _tracks(Event(1, "x", "animate", to=8, dur=2))
    assert values_at(smooth, 1)["x"] == 0
    assert values_at(smooth, 2)["x"] == pytest.approx(4)
    assert values_at(smooth, 1.5)["x"] == pytest.approx(8 * ease(0.25, "smooth"))
    assert values_at(smooth, 3)["x"] == 8
    linear = _tracks(Event(0, "x", "animate", to=10, dur=4, ease="linear"))
    assert values_at(linear, 1)["x"] == pytest.approx(2.5)


def test_clock_stops_at_its_bound_and_rate_zero_stops_it():
    assert values_at(_tracks(Event(2, "x", "clock", rate=4)), 3)["x"] == 4
    assert values_at(_tracks(Event(2, "x", "clock", rate=4)), 9)["x"] == 10
    stopped = _tracks(Event(0, "x", "clock", rate=2), Event(1.5, "x", "clock", rate=0))
    assert values_at(stopped, 20)["x"] == 3


def test_a_motion_goes_on_into_the_next_beat():
    cone = Scenario.model_validate(json.loads((EXAMPLES / "cone.json").read_text("utf-8")))
    lesson = build_lesson(cone)
    tracks = build_tracks(cone)
    (clock,) = [e for e in tracks.events if e.kind == "clock"]
    seg = next(i for i, s in enumerate(lesson) if any(a.do == "clock" for a, _ in s.acts))
    later = tracks.starts[seg + 1] + 0.5
    assert values_at(tracks, later)["t"] == pytest.approx(4 * (later - clock.t))


def test_solutions_not_shown_take_no_time():
    pont = Scenario.model_validate(json.loads((EXAMPLES / "pont.json").read_text("utf-8")))
    shown = {s.id for s in pont.steps if s.question is not None}
    assert build_tracks(pont).end < build_tracks(pont, shown).end
    assert None in build_tracks(pont).starts


def test_widest_live_value_uses_defs_of_other_variables():
    # `g` depends on `k` and `lr`; `lr` alone in the text must still find real values
    from app.scenario.validate import _Pass, _Shared

    gradient = Scenario.model_validate(json.loads((EXAMPLES / "gradient.json").read_text("utf-8")))
    p = _Pass(gradient, len(gradient.steps), _Shared())
    assert p.live("{{lr:2}}", 32) != "0"
    assert p.live("{{w:1}}", 32) != "0"
