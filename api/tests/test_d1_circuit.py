"""D1 (test of 10/12, point 25): the circuit of the lesson « La loi d'Ohm ». A dipole cuts the
wire (both terminals joined), the voltage arrow beside it and parallel, the current arrow on
the wire; a wire running under a dipole is cut at its terminals."""

import copy
import json
from pathlib import Path

from app.scenario.validate import validate_scenario

EX = Path(__file__).parents[1] / "app" / "scenario" / "exemples"


def _with(elements: list[dict]) -> dict:
    raw = json.loads((EX / "cone.json").read_text(encoding="utf-8"))
    raw["steps"][0]["beats"][0]["do"] += [{"do": "draw", "el": el} for el in elements]
    return raw


def _use(id_: str, symbol: str, x: float, y: float, **extra) -> dict:
    return {"type": "use", "id": id_, "symbol": f"lib:{symbol}", "x": x, "y": y, **extra}


def _line(id_: str, x1: float, y1: float, x2: float, y2: float) -> dict:
    return {"type": "line", "id": id_, "x1": x1, "y1": y1, "x2": x2, "y2": y2}


# the loop: a cell on the left side, R on the top side (x 1100 -> 1400, y 120 -> 320)
SIDES = [
    _line("w_left_up", 1100, 320, 1100, 260),
    _line("w_left_down", 1100, 180, 1100, 120),
    _line("w_bottom", 1100, 320, 1400, 320),
    _line("w_right", 1400, 120, 1400, 320),
]
CELL = _use("pile", "pile_elec", 1100, 220, rotate=90)


def _circuit(report) -> list:
    return [e for e in report.errors if e.type == "circuit"]


def test_the_good_circuit_of_ohms_law_passes() -> None:
    raw = _with(
        [
            *SIDES,
            CELL,
            _line("w_top_l", 1100, 120, 1210, 120),
            _use("r", "resistance", 1250, 120),
            _line("w_top_r", 1290, 120, 1400, 120),
            _use("u", "fleche_tension", 1250, 80),
            _use("i", "fleche_courant", 1150, 120),
        ]
    )
    report = validate_scenario(raw)
    assert _circuit(report) == [], _circuit(report)


def test_a_resistor_floating_over_the_wire_is_refused() -> None:
    """The lesson of 10/12: R above the top wire, U under R far from it, I beside the wire."""
    raw = _with(
        [
            *SIDES,
            CELL,
            _line("w_top", 1100, 120, 1400, 120),
            _use("r", "resistance", 1250, 60),
            _use("u", "fleche_tension", 1250, 200, rotate=90),
            _use("i", "fleche_courant", 1070, 200, rotate=90),
        ]
    )
    report = validate_scenario(raw)
    found = {e.ids[0] for e in _circuit(report)}
    assert {"r", "u", "i"} <= found, _circuit(report)
    floating = next(e for e in _circuit(report) if e.ids[0] == "r")
    assert "both its terminals" in floating.msg and "r.a" in floating.suggest


def test_a_wire_running_under_the_resistor_is_cut_at_its_terminals() -> None:
    raw = _with(
        [
            *SIDES,
            CELL,
            _line("w_top", 1100, 120, 1400, 120),
            _use("r", "resistance", 1250, 120),
            _use("u", "fleche_tension", 1250, 80),
            _use("i", "fleche_courant", 1150, 120),
        ]
    )
    report = validate_scenario(copy.deepcopy(raw))
    assert _circuit(report) == [], _circuit(report)
    assert any(f.id == "w_top" and "cut" in f.msg for f in report.fixes), report.fixes
    lines = {
        a.el.id: a.el
        for a in report.scenario.steps[0].beats[0].do
        if getattr(a, "el", None) is not None and a.el.type == "line"
    }
    assert (lines["w_top"].x1, lines["w_top"].x2) == (1100, 1210)
    assert (lines["w_top_2"].x1, lines["w_top_2"].x2) == (1290, 1400)
    unfixed = validate_scenario(copy.deepcopy(raw), fix=False)
    assert [e.ids for e in _circuit(unfixed)] == [("r", "w_top")]
