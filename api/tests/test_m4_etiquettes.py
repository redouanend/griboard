"""M4 (bench Haiku of 14/12, `haiku-q10`): the labels placed by the code instead of three
refusals.

- a label or a short text placed `near` an element that overlaps is moved by the code to the
  first free place around its anchor (its sides, then a larger gap, a short arrow `points_to`
  when it goes far), noted `label moved`; it stays `near` its anchor, so a label of a moving
  drawing still follows it;
- a shape keeps the refusal; when the refusal stays, its message proposes a place checked free,
  or the erase of a text written in an earlier step;
- an `overlaps` naming an unknown element is left out (noted), never a schema refusal;
- a double quote inside a string (« Expecting ',' delimiter ») is repaired;
- the hand-made examples are unchanged.
The overlaps of the derivative and of the RAG are replayed on the accepted steps of the
archive (the refused answers were not archived: the steps below repeat their overlaps).
No real call.
"""

from __future__ import annotations

import copy
import json
import logging
from pathlib import Path

import pytest

from app.generation import banc_contenu as bc
from app.generation import fil
from app.generation.repair import repair_json
from app.scenario import validate as vmod
from app.scenario.check import validate_header
from app.scenario.models import Anchor, Scenario
from app.scenario.prompt import EXAMPLES_DIR
from app.scenario.report import Fix
from app.scenario.resolve import resolve_layout
from app.scenario.validate import (
    LABEL_MOVED,
    _follows,
    _Pass,
    _Shared,
    validate_scenario,
    validate_step,
)

BENCH = Path(__file__).parents[2] / "docs" / "recette" / "contenu" / "archives"
Q10 = BENCH / "visuel-2026-12-14" / "haiku-q10"


def _accepted(name: str):
    raw = json.loads((Q10 / f"visuel-{name}.scenario.json").read_text(encoding="utf-8"))
    header = validate_header(raw["header"])
    steps = []
    for step in raw["steps"]:
        report = validate_step(step, header, steps)
        assert report.ok, [str(e) for e in report.errors]
        steps.append(report.step)
    return header, steps


@pytest.fixture(scope="module")
def derivee():
    return _accepted("derivee")


@pytest.fixture(scope="module")
def rag():
    return _accepted("rag")


def _question(ask: str = "Que vaut f'(1) ?") -> dict:
    return {
        "ask": ask,
        "answer": {"type": "number", "value": 2, "tol": 0.05},
        "hints": ["Regarde la limite."],
        "genre": "calcul",
        "solution": [{"say": "Le taux tend vers 2, donc f'(1) vaut 2.", "do": []}],
    }


def _label(id_: str, text: str, near: str, side: str, gap: float, fig: str = "fig") -> dict:
    return {
        "do": "draw",
        "el": {
            "in": fig,
            "type": "text",
            "id": id_,
            "text": text,
            "at": {"near": near, "side": side, "gap": gap},
            "size": "s",
        },
    }


def _derivee_s5(erase: bool = False) -> dict:
    """s5 of the derivative (refused 3 times on 14/12): h goes to 0 and `lbl_taux` is written
    where `t_taux_h` already is (right of the secant, gap 72); `h_lbl` (s2) meets `lbla` (s1)."""
    acts = [
        {"do": "animate", "var": "h", "to": 0.01, "dur": 2.0},
        _label("lbl_taux", "pente → 2", "sec", "right", 72.0),
    ]
    if erase:
        acts.insert(0, {"do": "erase", "ids": ["h_lbl"]})
    return {
        "id": "s5",
        "kind": "question",
        "beats": [{"say": "Quand h tend vers 0, le taux 2 plus h tend vers 2.", "do": acts}],
        "question": _question(),
    }


def _moved(report) -> list[Fix]:
    return [f for f in report.fixes if f.msg.startswith(LABEL_MOVED)]


def _drawn(step, el_id: str):
    for beat in step.beats:
        for act in beat.do:
            if getattr(act, "el", None) is not None and act.el.id == el_id:
                return act.el
    raise KeyError(el_id)


# --- 1: the derivative -------------------------------------------------------------------------


def test_the_derivative_label_is_moved_by_the_code(derivee) -> None:
    header, steps = derivee
    report = validate_step(_derivee_s5(), header, steps)
    moved = _moved(report)
    assert [f.id for f in moved] == ["lbl_taux"]
    assert "'t_taux_h' and 'lbl_taux' overlap" in moved[0].msg
    assert not any("lbl_taux" in e.ids for e in report.errors)
    # the two labels of earlier steps brought together by `h`: a precise message
    (err,) = [e for e in report.errors if set(e.ids) == {"lbla", "h_lbl"}]
    assert '{"do": "erase", "ids": ["h_lbl"]}' in err.suggest
    assert "another side" not in err.suggest
    # done as the message says: accepted, the label still near the secant
    again = validate_step(_derivee_s5(erase=True), header, steps)
    assert again.ok, [str(e) for e in again.errors]
    el = _drawn(again.step, "lbl_taux")
    assert isinstance(el.at, Anchor) and el.at.near == "sec"


def test_a_label_of_a_moving_drawing_follows_it(derivee) -> None:
    header, steps = derivee
    report = validate_step(_derivee_s5(erase=True), header, steps)
    scenario = Scenario.model_construct(header=header, steps=[*steps, report.step])
    p = _Pass(scenario, len(steps), _Shared())
    assert _follows(p, "lbl_taux")  # `sec` ends at (1 + h, (1 + h)^2)
    assert not _follows(p, "lbla")  # `a` is fixed
    near = resolve_layout(scenario)["els"]["lbl_taux"]["near"]
    assert near["id"] == "sec"  # the player moves it with the ink of `sec`
    # never centered in the figure (a place that would stay behind the secant)
    report = validate_step(_derivee_s5(), header, steps)
    assert isinstance(_drawn(report.step, "lbl_taux").at, Anchor)


def test_a_label_moved_far_points_at_its_anchor(derivee) -> None:
    header, steps = derivee
    report = validate_step(_derivee_s5(), header, steps)
    el = _drawn(report.step, "lbl_taux")
    assert el.at.gap > 72 and el.at.gap >= 44  # farther than written: an arrow to the secant
    assert el.points_to == "sec" and "arrow to `sec`" in _moved(report)[0].msg
    # a label moved on another side at a small gap has no arrow
    header, steps = derivee
    again = validate_step(_derivee_s5(erase=True), header, steps)
    assert _drawn(again.step, "lbl_taux").points_to is None


# --- 2: the RAG --------------------------------------------------------------------------------


def _rag_s4(acts: list, overlaps: list | None = None) -> dict:
    return {
        "id": "s4",
        "kind": "question",
        "beats": [{"say": "On donne au modèle la question et les passages trouvés.", "do": acts}],
        "question": {
            "ask": "Que reçoit le modèle ?",
            "answer": {"type": "choice", "index": 0},
            "choices": ["la question et les passages", "la question seule"],
            "hints": ["Regarde le schéma."],
            "genre": "methode",
            "solution": [{"say": "Il reçoit la question et les passages.", "do": []}],
        },
        "overlaps": overlaps or [],
    }


def _box(id_: str, x: float, y: float, w: float, h: float, fig: str) -> dict:
    return {
        "do": "draw",
        "el": {"in": fig, "type": "rect", "id": id_, "x": x, "y": y, "w": w, "h": h},
    }


def test_the_rag_labels_are_placed_and_an_unknown_overlap_left_out(rag) -> None:
    header, steps = rag
    acts = [
        {"do": "draw", "el": {"type": "figure", "id": "fm", "w": 300, "h": 110}},
        _box("b_m", 100, 30, 100, 50, "fm"),
        _label("l_m", "Modèle", "b_m", "above", 6, "fm"),
        _label("msg", "question + passages", "b_m", "above", 6, "fm"),
    ]
    unknown = [{"ids": ["l_mm", "b_m"], "why": "étiquette sur la boîte"}]
    report = validate_step(_rag_s4(acts, unknown), header, steps)
    assert report.ok, [str(e) for e in report.errors]
    assert any(f.msg == "overlaps: unknown element 'l_mm' left out" for f in report.fixes)
    assert report.step.overlaps == []
    assert _moved(report)
    for el_id in ("l_m", "msg"):
        el = _drawn(report.step, el_id)
        assert isinstance(el.at, Anchor) and el.at.near == "b_m"


def test_a_shape_that_overlaps_stays_refused(rag) -> None:
    header, steps = rag
    # `b_m` drawn on the label `l_c` of step s3: a shape never moved, a label of an earlier step
    # never moved either: the message says to erase it
    report = validate_step(_rag_s4([_box("b_m", 230, 150, 100, 40, "schema")]), header, steps)
    assert not report.ok
    (err,) = [e for e in report.errors if set(e.ids) == {"l_c", "b_m"}]
    assert '{"do": "erase", "ids": ["l_c"]}' in err.suggest
    assert not _moved(report)
    el = _drawn(report.step, "b_m")
    assert (el.x, el.y) == (230, 150)


def test_a_long_text_keeps_the_refusal_with_a_free_place(rag, monkeypatch) -> None:
    header, steps = rag
    # the older small moves (R5) switched off: what M4 does alone with a long text
    monkeypatch.setattr(vmod, "_fix_loop", lambda s, sc, sh, problems, f, budget: (problems, 0))
    long = "le modèle reçoit la question et les passages trouvés"  # > 48 characters
    acts = [
        {"do": "draw", "el": {"type": "figure", "id": "fm", "w": 420, "h": 260}},
        _box("b_n", 20, 20, 60, 30, "fm"),
        _box("b_m", 20, 60, 380, 40, "fm"),
        _label("l_long", long, "b_n", "below", 6, "fm"),
    ]
    report = validate_step(_rag_s4(acts), header, steps)
    assert not report.ok and not _moved(report)  # a long text is never moved by M4
    (err,) = [e for e in report.errors if set(e.ids) == {"b_m", "l_long"}]
    assert err.suggest.startswith('put `l_long` at `"at": {"near": "')
    assert err.suggest.endswith(": this place is free"), err.suggest
    # the place proposed is free: written there, the step passes
    place = json.loads("{" + err.suggest.split("`")[3] + "}")["at"]
    acts[-1]["el"]["at"] = place
    assert validate_step(_rag_s4(acts), header, steps).ok


def test_an_unknown_overlap_is_never_a_schema_error(rag) -> None:
    header, steps = rag
    acts = [_label("l_m", "Modèle", "b_r", "below", 40, "schema")]
    report = validate_step(_rag_s4(acts, [{"ids": ["l_m", "zz"], "why": "x"}]), header, steps)
    assert not any(e.type == "schema" for e in report.errors)
    assert any("unknown element 'zz' left out" in f.msg for f in report.fixes)


# --- 3: the log -------------------------------------------------------------------------------


def test_each_move_is_logged(caplog) -> None:
    fixes = [
        Fix("s5", "lbl_taux", "label moved near `sec`: gap: 72 -> 104 (was: …)"),
        Fix("s5", "l_mm", "overlaps: unknown element 'l_mm' left out"),
        Fix("s5", "x", "at.side: above -> below"),
    ]
    with caplog.at_level(logging.INFO, logger=fil.log.name):
        fil._log_placed("L1", "s5", fixes)
    lines = [r.getMessage() for r in caplog.records]
    assert len(lines) == 2
    assert "label moved" in lines[0] and "lbl_taux" in lines[0]
    assert "l_mm" in lines[1]


# --- 4: the JSON ------------------------------------------------------------------------------


def test_a_quote_inside_a_string_is_repaired() -> None:
    text = '{"say": "Le mot "chunk" veut dire morceau.", "do": [1 2]}'
    with pytest.raises(json.JSONDecodeError, match="Expecting ',' delimiter"):
        json.loads(text)
    value, done = repair_json(text)
    assert value == {"say": 'Le mot "chunk" veut dire morceau.', "do": [1, 2]}
    assert "quote inside a string escaped" in done
    # a missing comma between two strings stays a missing comma
    assert repair_json('{"a": "x" "b": 2}') == ({"a": "x", "b": 2}, ["missing comma added"])
    # R45: a comma just after the inner quote: what follows the comma is not a key
    assert repair_json('{"a": "le "mot", puis", "b": 1}') == (
        {"a": 'le "mot", puis', "b": 1},
        ["quote inside a string escaped"],
    )


# --- 5: the hand-made examples ---------------------------------------------------------------


def test_the_hand_made_examples_are_unchanged() -> None:
    for path in [*bc.HAND_MADE, *sorted(EXAMPLES_DIR.glob("*.json"))]:
        raw = json.loads(path.read_text(encoding="utf-8"))
        report = validate_scenario(copy.deepcopy(raw))
        assert report.ok, (path.name, [str(e) for e in report.errors])
        assert not _moved(report), path.name
        assert not any("overlaps: unknown" in f.msg for f in report.fixes), path.name
