import json
from pathlib import Path

import pytest

from app.scenario import Header, ScenarioInvalid, validate_header, validate_scenario, validate_step
from app.scenario.export import SCHEMA_PATH, build_schema, render_schema

EXAMPLES = Path(__file__).parents[1] / "app" / "scenario" / "exemples"
NAMES = ["cone", "pont", "gradient"]


def load(name: str) -> dict:
    return json.loads((EXAMPLES / f"{name}.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("name", NAMES)
def test_example_is_valid(name):
    raw = load(name)
    scenario = validate_scenario(raw)
    assert 6 <= len(scenario.steps) <= 10
    kinds = [s.kind for s in scenario.steps]
    assert "question" in kinds
    answers = {s.question.answer.type for s in scenario.steps if s.question}
    assert {"choice", "number"} <= answers
    assert scenario.header.vars, "examples must animate variables"
    assert '"note"' in json.dumps(raw), "examples must have a sticky note"


def test_pont_uses_two_boards():
    boards = [s.board.id for s in validate_scenario(load("pont")).steps if s.board]
    assert len(boards) >= 2


@pytest.mark.parametrize("name", NAMES)
def test_steps_validate_one_by_one(name):
    """Progressive generation: header first, then each step alone with its past."""
    raw = load(name)
    header = validate_header(raw["header"])
    previous = []
    for step_raw in raw["steps"]:
        previous.append(validate_step(step_raw, header, previous))
    assert len(previous) == len(raw["steps"])


def test_partial_scenario_is_accepted_when_not_complete():
    raw = load("cone")
    raw["steps"] = raw["steps"][:2]
    validate_scenario(raw, complete=False)
    with pytest.raises(ScenarioInvalid, match="missing planned steps: s3"):
        validate_scenario(raw)


def test_step_referring_to_the_future_is_refused_alone():
    raw = load("cone")
    header = Header.model_validate(raw["header"])
    first = validate_step(raw["steps"][0], header)
    step = raw["steps"][3]  # s4 points at "water", drawn in s2
    step["id"], step["kind"] = "s2", "explain"
    with pytest.raises(ScenarioInvalid) as err:
        validate_step(step, header, [first])
    assert any("unknown element 'water'" in i.msg for i in err.value.issues)
    assert err.value.issues[0].path.startswith("steps[1]{s2}.beats[0].do[0]")


def test_schema_export_is_stable_and_committed():
    assert render_schema() == render_schema()
    assert SCHEMA_PATH.read_text(encoding="utf-8") == render_schema(), (
        "run: uv run python -m app.scenario.export"
    )


def test_schema_has_no_font_and_no_text_coordinates():
    schema = build_schema()
    assert "font" not in json.dumps(schema).lower()
    for name in ("Text", "Math", "ListEl", "Note"):
        props = schema["$defs"][name]["properties"]
        assert not {"x", "y", "x1", "cx"} & props.keys()
    assert "eval" not in json.dumps(schema)


def test_short_example_of_the_doc_is_valid():
    doc = (Path(__file__).parents[2] / "docs" / "SCENARIO.md").read_text(encoding="utf-8")
    block = doc.split("## Exemple court commenté")[1].split("```json")[1].split("```")[0]
    validate_scenario(json.loads(block))
