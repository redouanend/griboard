"""R44 (Redouane, 15/12): a `clock` reaching its bound in less than 3 s is slowed to last 3 s,
as an `animate` (R41), when its start value and its bound read in the step and the header.
The player does the same at run time (web vars.holdMotions), with the real start value.
"""

from __future__ import annotations

import copy
import json

import pytest

from app.scenario.check import validate_scenario, validate_step
from app.scenario.prompt import EXAMPLES_DIR
from app.scenario.slips import ANIM_MIN_S, fix_slips

VARS = [
    {"name": "t", "init": 0, "min": 0, "max": 50},
    {"name": "h", "init": 2, "min": -4, "max": 8},
]


def _step(*acts: dict, solution: list[dict] | None = None) -> dict:
    step: dict = {"id": "s2", "beats": [{"say": "Regarde.", "do": list(acts)}]}
    if solution is not None:
        step["question"] = {"solution": [{"say": "Voilà.", "do": solution}]}
    return step


def _rates(step: dict) -> list[float]:
    beats = step["beats"] + ((step.get("question") or {}).get("solution") or [])
    return [a["rate"] for b in beats for a in b.get("do") or [] if a.get("do") == "clock"]


def test_fast_clock_is_slowed_to_three_seconds():
    # 0 -> 50 at 25 /s: 2 s
    step = _step({"do": "set", "var": "t", "value": 0}, {"do": "clock", "var": "t", "rate": 25})
    fixes = fix_slips(step, VARS)
    assert _rates(step) == [pytest.approx(50 / ANIM_MIN_S)]
    assert fixes == [
        ("s2", "t", "clock rate 25 -> 16.6667: run of 2 s -> 3 s (too short to be seen)")
    ]


def test_start_value_and_direction_count():
    # 44 -> 50 at 5 /s: 1.2 s -> 2 /s ; h: 2 -> -4 at -6 /s: 1 s -> -2 /s (set in the beats,
    # clock in the solution)
    step = _step(
        {"do": "set", "var": "t", "value": 44},
        {"do": "set", "var": "h", "value": 2},
        {"do": "clock", "var": "t", "rate": 5},
        solution=[{"do": "clock", "var": "h", "rate": -6}],
    )
    fixes = fix_slips(step, VARS)
    assert _rates(step) == [pytest.approx(2), pytest.approx(-2)]
    assert [f[:2] for f in fixes] == [("s2", "t"), ("s2", "h")]
    assert fixes[1][2] == "clock rate -6 -> -2: run of 1 s -> 3 s (too short to be seen)"


def test_slow_clock_untouched():
    for rate in (5, 50 / 3, 0.5, 0):  # 10 s, exactly 3 s, 100 s, stopped
        step = _step(
            {"do": "set", "var": "t", "value": 0}, {"do": "clock", "var": "t", "rate": rate}
        )
        before = copy.deepcopy(step)
        assert fix_slips(step, VARS) == []
        assert step == before


def test_clock_whose_start_is_not_read_in_the_step_is_left_to_the_player():
    cases = [
        _step({"do": "clock", "var": "t", "rate": 25}),  # no `set` before
        _step(  # an `animate` moves it since the `set`
            {"do": "set", "var": "t", "value": 0},
            {"do": "animate", "var": "t", "to": 40, "dur": 4},
            {"do": "clock", "var": "t", "rate": 25},
        ),
        _step(  # a second clock: where the first one left it is not read
            {"do": "set", "var": "t", "value": 0},
            {"do": "clock", "var": "t", "rate": 1},
            {"do": "clock", "var": "t", "rate": 40},
        ),
        _step({"do": "set", "var": "t", "value": 50}, {"do": "clock", "var": "t", "rate": 99}),
        _step({"do": "set", "var": "x", "value": 0}, {"do": "clock", "var": "x", "rate": 99}),
        _step({"do": "set", "var": "t", "value": "0"}, {"do": "clock", "var": "t", "rate": 99}),
        _step({"do": "set", "var": "t", "value": 0}, {"do": "clock", "var": "t", "rate": "99"}),
    ]
    for step in cases:
        before = copy.deepcopy(step)
        assert fix_slips(step, VARS) == [], step
        assert step == before
    # without the header's variables (or with unsound ones): nothing
    step = _step({"do": "set", "var": "t", "value": 0}, {"do": "clock", "var": "t", "rate": 25})
    for variables in (None, [], [{"name": "t", "min": 5, "max": 5}], "t", [7]):
        assert fix_slips(copy.deepcopy(step), variables) == []


def _reservoir() -> dict:
    return json.loads((EXAMPLES_DIR / "reservoir.json").read_text(encoding="utf-8"))


def _first_clock(raw: dict) -> tuple[int, dict, dict]:
    for k, step in enumerate(raw["steps"]):
        for beat in step["beats"]:
            for act in beat.get("do") or []:
                if act.get("do") == "clock" and act["rate"]:
                    return k, beat, act
    raise AssertionError("no clock")


def test_repaired_in_validation_whole_scenario_and_step_by_step():
    """The reservoir made by hand, its clock made 20 times faster after a `set`: validated with
    a run of 3 s, noted, by `validate_scenario` and by `validate_step` (the lesson au fil)."""
    raw = _reservoir()
    k, beat, act = _first_clock(raw)
    var = next(v for v in raw["header"]["vars"] if v["name"] == act["var"])
    bound = var["max"] if act["rate"] > 0 else var["min"]
    beat["do"].insert(beat["do"].index(act), {"do": "set", "var": act["var"], "value": var["init"]})
    span = abs(bound - var["init"])
    act["rate"] = span / 0.5 * (1 if act["rate"] > 0 else -1)  # 0.5 s
    fixes: list = []
    scenario = validate_scenario(raw, fixes=fixes)
    got = [a.rate for b in scenario.steps[k].beats for a in b.do if a.do == "clock" and a.rate]
    assert abs(got[0]) == pytest.approx(span / ANIM_MIN_S)
    assert sum("clock rate" in f[2] and "too short to be seen" in f[2] for f in fixes) == 1

    steps = [
        validate_step(s, scenario.header, scenario.steps[:i])
        for i, s in enumerate(raw["steps"][:k])
    ]
    fixes = []
    step = validate_step(raw["steps"][k], scenario.header, steps, fixes)
    assert abs(next(a.rate for b in step.beats for a in b.do if a.do == "clock" and a.rate)) == (
        pytest.approx(span / ANIM_MIN_S)
    )
    assert sum("clock rate" in f[2] for f in fixes) == 1


def test_examples_made_by_hand_need_no_repair():
    for path in sorted(EXAMPLES_DIR.glob("*.json")):
        raw = json.loads(path.read_text(encoding="utf-8"))
        raw = raw.get("scenario", raw)
        fixes: list = []
        validate_scenario(raw, fixes=fixes)
        assert not [f for f in fixes if "too short to be seen" in f[2]], path.name
