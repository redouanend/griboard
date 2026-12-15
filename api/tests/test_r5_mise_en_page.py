"""R5 (essai du 10/12, point 46): a layout error never stops a lesson. The code moves the
labels of a figure itself (`validate.py`), then, as a last resort, keeps the step without the
elements at fault (`scenario/drop.py`), logged as `dropped`. Scripted models only."""

import copy
import json

import pytest

from app.generation.fil import FilGenerator, FilSession
from app.generation.journal import CallRecord, DbJournal
from app.providers.simulated import ScriptedLLM
from app.scenario.check import validate_header
from app.scenario.drop import (
    WITHOUT_FIGURE,
    definitions,
    figure_of,
    keep_without,
    leave_out,
    targets,
)
from app.scenario.report import Problem
from app.scenario.validate import validate_step
from tests.g1_cases import _EXAMPLE
from tests.test_generation import HAIKU, REQUEST, SONNET, dumps, limited

RAW = json.loads(_EXAMPLE.read_text(encoding="utf-8"))  # cone-cahier: a cahier lesson
ITEMS = [
    {"type": "rect", "id": "r1", "x": 380, "y": 100, "w": 160, "h": 120, "fill": "#D6E4F0"},
    {"type": "rect", "id": "r2", "x": 20, "y": 100, "w": 160, "h": 120, "fill": "#D6E4F0"},
    {"type": "arrow", "id": "a1", "x1": 180, "y1": 160, "x2": 380, "y2": 160},
    # M5: a box linked by an arrow has its name written in it
    {"type": "text", "id": "t_r2", "text": "Urne", "at": {"center": [100, 160]}, "size": "s"},
    {"type": "text", "id": "t_r1", "text": "Tirage", "at": {"center": [460, 160]}, "size": "s"},
]


def label(el_id: str, words: str, near: str, side: str = "right", gap: float = 12) -> dict:
    el = {"type": "text", "id": el_id, "text": words, "size": "s"}
    el["at"] = {"near": near, "side": side, "gap": gap}
    return {"do": "draw", "el": el}


def with_schema(*extra: dict, items: list | None = None) -> dict:
    """Step s2 of the example with one more beat: a figure drawn by hand (560 x 320)."""
    step = copy.deepcopy(RAW["steps"][1])
    fig = {
        "type": "figure",
        "id": "f_schema",
        "w": 560,
        "h": 320,
        "items": copy.deepcopy(items or ITEMS),
    }
    step["beats"].append({"say": "Voici le schéma.", "do": [{"do": "draw", "el": fig}, *extra]})
    return step


def context():
    header = validate_header(RAW["header"])
    first = validate_step(RAW["steps"][0], header, [])
    assert first.ok
    return header, [first.step]


# the three steps of the prompt
OVERFLOW = with_schema(label("tr_t", "Tirage avec remise", "r1", gap=7))
THREE = with_schema(
    label("l1", "Échantillon 1", "r1", "below", 4),
    label("l2", "Échantillon 2", "r1", "below", 4),
    label("l3", "Échantillon 3", "r1", "below", 4),
)
BAD_ARROW = {"type": "arrow", "id": "a1", "from": [180, 160], "to": [380, 160]}
INVALID = with_schema({"do": "highlight", "id": "a1"}, items=[*ITEMS[:2], BAD_ARROW])


# --- 1. repaired by the code -------------------------------------------------------------------


def test_a_label_234_px_out_of_its_figure_is_put_back_by_the_code() -> None:
    header, previous = context()
    before = validate_step(OVERFLOW, header, previous, fix=False)
    out = [e for e in before.errors if e.type == "out_of_figure"]
    assert out and "'tr_t' goes 234 px outside figure 'f_schema'" in out[0].msg
    report = validate_step(OVERFLOW, header, previous)
    assert report.ok, [str(e) for e in report.errors]
    assert any(f.id == "tr_t" for f in report.fixes)


def test_a_long_label_with_no_side_free_is_centered_inside_its_figure() -> None:
    header, previous = context()
    words = "Tirage avec remise : chaque exemple revient"
    step = with_schema(label("tr_t", words, "r1"))
    report = validate_step(step, header, previous)
    assert report.ok, [str(e) for e in report.errors]
    fix = next(f for f in report.fixes if f.id == "tr_t")
    assert "center" in fix.msg
    # the step as fixed is valid as it is (the player reads the same)
    again = validate_step(
        report.step.model_dump(mode="json", by_alias=True), header, previous, fix=False
    )
    assert again.ok, [str(e) for e in again.errors]


def test_three_overlapping_labels_are_moved_to_free_places() -> None:
    header, previous = context()
    before = validate_step(THREE, header, previous, fix=False)
    assert sum(e.type == "overlap" for e in before.errors) >= 3
    report = validate_step(THREE, header, previous)
    assert report.ok, [str(e) for e in report.errors]
    assert {f.id for f in report.fixes} >= {"l2", "l3"}


# --- 2. the last resort: kept without the elements at fault ------------------------------------


def test_a_structure_error_of_a_figure_element_leaves_it_out() -> None:
    header, previous = context()
    report = validate_step(INVALID, header, previous)
    assert not report.ok and {e.type for e in report.errors} == {"schema"}
    assert targets(INVALID, report.errors) == ["a1"]
    # alone, the two empty rectangles make an empty figure: the whole figure goes
    assert keep_without(INVALID, header, previous, report, figures=False) is None
    kept = keep_without(INVALID, header, previous, report)
    assert kept is not None and kept.report.ok
    assert kept.figures == ["f_schema"] and "a1" in kept.dropped
    said = [b.say for b in kept.report.step.beats]
    # Q3: the beat that only showed the figure gone goes too (never « sans dessin » alone)
    assert WITHOUT_FIGURE not in said and len(said) == len(INVALID["beats"]) - 1


def test_a_label_that_finds_no_place_is_left_out_alone() -> None:
    header, previous = context()
    huge = "Un très long texte qui ne tient nulle part " * 6
    step = with_schema(label("lb", huge, "r1"))
    report = validate_step(step, header, previous)
    assert not report.ok and {e.type for e in report.errors} <= {"out_of_figure", "overlap"}
    kept = keep_without(step, header, previous, report, figures=False, max_elements=3)
    assert kept is not None and kept.dropped == ["lb"] and not kept.figures
    assert kept.lines() == ["'lb' left out"]


def test_content_errors_and_column_texts_are_never_left_out() -> None:
    step = with_schema()
    calc = Problem("calc", "s2", "beats[0]", ("r1",), "wrong number")
    assert targets(step, [calc]) is None
    column = Problem("column", "s2", "beats[1]", ("t_graph",), "too wide")
    assert targets(step, [column]) is None  # a text of the column stays
    far = Problem("schema", "", "", (), "steps[1]{s2}.beats[0].do[9]{fantome}: unknown element")
    assert targets(step, [far]) is None


def test_leaving_out_takes_what_hangs_on_the_element() -> None:
    step = with_schema(label("lab", "Sac", "r1"), {"do": "circle", "id": "lab"})
    step["overlaps"] = [{"ids": ["r1", "a1"], "why": "touch"}]
    defs = definitions(step)
    assert figure_of(defs, "lab") == "f_schema"
    gone = leave_out(step, {"r1"})
    assert set(gone) == {"r1", "lab"}
    text = json.dumps(step)
    assert '"lab"' not in text and '"r1"' not in text and step["overlaps"] == []


# --- 3. in the lesson: no escalation, logged ---------------------------------------------------


def _generator(wrong: dict, times: int):
    header, steps = RAW["header"], RAW["steps"]
    main = ScriptedLLM(
        replies=[dumps({"header": header, "steps": [steps[0]]})] + [dumps({"step": wrong})] * times
    )
    backup = ScriptedLLM(replies=[dumps({"step": steps[1]})] * 2)
    llms = {HAIKU.name: limited(main), SONNET.name: limited(backup)}
    g = FilGenerator(HAIKU, SONNET, llm_for=lambda s: llms[s.name], system="SYSTEM")
    return g, main, backup


@pytest.mark.parametrize(
    ("name", "wrong", "calls"),
    [
        ("label 234 px out", OVERFLOW, 1),
        ("three overlaps", THREE, 1),
        ("invalid figure", INVALID, 3),
    ],
)
async def test_the_three_steps_pass_without_escalation(name, wrong, calls) -> None:
    g, main, backup = _generator(wrong, 3)
    session = FilSession(REQUEST, mode="expose")  # R7: s2 stays an explanation (layout only)
    _ = [e async for e in g.start(session)]
    out = await g.next_step(session, "s1", [])
    assert out["step"]["id"] == "s2", name
    s2 = [r for r in g.records if r.step == "s2"]
    assert [r.model for r in s2] == ["haiku"] * calls and not backup.requests, name
    assert s2[-1].outcome == "valide"
    counts = g.summary(session)
    assert counts["escalations"] == 0
    if name == "invalid figure":  # the figure left out as a last resort, told
        assert counts["dropped"] >= 2 and counts["dropped_steps"] == ["s2"]
        assert "s2: figure 'f_schema' left out" in counts["dropped_items"]
        assert s2[-1].error_types == "schema"  # why, in the journal
    else:
        assert counts["dropped"] == 0


async def test_a_few_labels_are_left_out_at_once_without_a_new_call() -> None:
    huge = "Un très long texte qui ne tient nulle part " * 6
    g, main, backup = _generator(with_schema(label("lb", huge, "r1")), 3)
    session = FilSession(REQUEST, mode="expose")  # R7: s2 stays an explanation (layout only)
    _ = [e async for e in g.start(session)]
    await g.next_step(session, "s1", [])
    s2 = [r for r in g.records if r.step == "s2"]
    assert len(s2) == 1 and not backup.requests
    last = s2[0]
    assert last.outcome == "valide" and last.dropped == ["'lb' left out"]
    assert g.summary(session)["dropped_items"] == ["s2: 'lb' left out"]


async def test_the_db_journal_keeps_the_dropped_elements_in_its_messages() -> None:
    seen = {}

    class Session:
        def add(self, row):
            seen["row"] = row

        async def commit(self):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *exc):
            return False

    record = CallRecord(
        "l", "scenario", "haiku", "h", "s2", outcome="valide", dropped=["'lb' left out"]
    )
    await DbJournal(lambda: Session()).add(record)
    assert seen["row"].error_messages == ["dropped: 'lb' left out"]


# --- 4. replay of the known refusals ----------------------------------------------------------


def test_replay_of_the_known_placement_and_schema_refusals() -> None:
    """The refusals `overlap`, `out_of_figure` and `schema` of the fixtures: repaired by the
    code, else kept without the elements at fault, else still refused (an error of content)."""
    from tests.g1_cases import CASES, run

    header = validate_header(RAW["header"])
    outcome: dict[str, str] = {}
    for case in CASES:
        report = run(case)
        if report.ok:
            outcome[case["name"]] = "repare"
            continue
        previous = [validate_step(RAW["steps"][i], header, []).step for i in range(case["step"])]
        step = copy.deepcopy(RAW["steps"][case["step"]])
        from tests.g1_cases import _apply

        _apply(step, case["ops"])
        kept = keep_without(step, header, previous, report)
        outcome[case["name"]] = "garde" if kept is not None else "refuse"
    assert outcome["overlap_deux_symboles_l_un_sur_l_autre"] == "garde"
    refused = sorted(n for n, o in outcome.items() if o == "refuse")
    # a size far from any allowed one on a label of a figure: the label goes
    assert outcome["schema_valeur_loin_de_toute_valeur_permise"] == "garde"
    # a gesture towards a missing element: not layout, still refused here (C5: left out at the
    # start only, `without_ghosts`); C5: a missing `say` is mended by the code
    assert outcome["schema_champ_obligatoire_manquant"] == "repare"
    assert refused == ["schema_reference_a_un_element_absent"]
