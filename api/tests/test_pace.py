"""S08l: lesson length estimated from the voice (a warning, never an error)."""

import json

from app.scenario.models import Scenario
from app.scenario.pace import lesson_min, pace_warnings, step_s
from app.scenario.validate import validate_scenario

from .test_cahier import EXAMPLES, lesson, text


def test_a_beat_is_its_words_said_at_the_tutor_pace():
    raw = lesson([text("a")])
    raw["steps"][0]["beats"][0]["say"] = " ".join(["mot"] * 27)  # 27 words: 10 s
    step = Scenario.model_validate(raw).steps[0]
    # S11f: + the pause after the beat (0.6 s) and at the end of the step (1.2 s)
    assert abs(step_s(step) - 11.8) < 0.01


def test_a_short_lesson_gets_warnings_not_errors():
    report = validate_scenario(lesson([text("a")]))
    assert report.ok
    joined = " ".join(report.warnings)
    assert "min of voice" in joined and "1 steps in the plan" in joined
    assert "warnings" in report.full() and "warnings" not in report.to_dict()


def test_examples_length_is_estimated():
    for path in sorted(EXAMPLES.glob("*.json")):
        sc = Scenario.model_validate(json.loads(path.read_text(encoding="utf-8")))
        est = lesson_min(sc.header, sc.steps)
        assert 0.5 < est < 10.0, (path.name, est)
        assert isinstance(pace_warnings(sc.header, sc.steps), list)
