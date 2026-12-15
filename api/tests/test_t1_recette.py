"""T1: the simulated acceptance test (« recette simulée »). Whole live lessons replayed « au
fil » with a scripted model that returns, on purpose, the defects of the trial of 15/12
(`docs/retours/essai-1512/RETOURS-CLAUDE.md`); the chain must repair or refuse them: R41
(animation seen whole), R42 (next step written while a step plays), R43 (verdict, order of the
plan, prefixes, « ?. »), M5 (clean figures), Q12 (a notion asks from step 2).

The final scenarios are written for the reader's tests (`web/src/lib/lesson/__fixtures__/
t1-*.json`: Vitest `t1-recette.test.ts`, Playwright `e2e/t1-recette.spec.ts`).
How to add a case from a trial: `docs/recette/RECETTE_SIMULEE.md`. No real call.
"""

from __future__ import annotations

import dataclasses
import json
import os
import time
from pathlib import Path

import pytest

from app.generation import ordre, propres, questions
from app.scenario.models import PlanItem
from tests.recette import chute_libre, circulation_sang
from tests.recette.base import HEADER, START, Case, Played, walk
from tests.recette.base import play as _play_case
from tests.recette.invariants import INVARIANTS

CASES: dict[str, Case] = {c.name: c for c in (chute_libre.CASE, circulation_sang.CASE)}
FIXTURES = Path(__file__).parents[2] / "web" / "src" / "lib" / "lesson" / "__fixtures__"
PLAY_S, WRITE_S = 0.3, 0.05  # a step played, a step written by the model (30 s and 12 s, scaled)
BUDGET_S = 120  # the whole test, CI included

_PLAYED: dict[str, Played] = {}
_SPENT: list[float] = []  # seconds of each lesson replayed (in this worker)


def play(case: Case, **kw) -> Played:
    started = time.monotonic()
    try:
        return _play_case(case, **kw)
    finally:
        _SPENT.append(time.monotonic() - started)


def played(name: str) -> Played:
    """Each lesson is replayed once for all its checks."""
    if name not in _PLAYED:
        _PLAYED[name] = play(CASES[name], play_s=PLAY_S, write_s=WRITE_S)
    return _PLAYED[name]


# --- 1. the lesson is played to its end, within its budget of calls ------------------------------


@pytest.mark.parametrize("name", CASES)
def test_the_lesson_is_played_to_its_end(name: str) -> None:
    p = played(name)
    assert p.llm.unexpected == [], p.summary()
    assert p.start_events[-1].get("status") == "valide", p.summary()
    assert [o.get("type") for o in p.outs] == ["step"] * (len(p.outs) - 1) + ["end"], p.summary()
    assert [s.id for s in p.session.steps] == [i.id for i in p.session.header.plan]


@pytest.mark.parametrize("name", CASES)
def test_the_calls_to_the_model_stay_under_the_cap(name: str) -> None:
    """A refusal in a loop would cost money: every call is counted, the cap is the case's."""
    p = played(name)
    keys = [f"{c.key}#{c.rank}" for c in p.llm.calls]
    assert len(keys) <= p.case.cap, keys
    assert len(p.generator.records) <= p.case.cap + 2, p.summary()  # logged calls, not more
    assert max(c.rank for c in p.llm.calls) <= 1, keys  # nothing asked more than twice


@pytest.mark.parametrize("name", CASES)
def test_each_defect_was_met_by_the_chain(name: str) -> None:
    """The refusals expected were made (once each): the script still triggers them."""
    p = played(name)
    refused = "\n".join(p.refusals())
    for code in p.case.refused:
        assert code in refused, f"{code} never refused:\n{p.summary()}"
    assert p.case.final is not None and p.case.final(p) == []


# --- 2. the invariants of the final scenario -----------------------------------------------------


@pytest.mark.parametrize("invariant", INVARIANTS)
@pytest.mark.parametrize("name", CASES)
def test_invariant(name: str, invariant: str) -> None:
    broken = INVARIANTS[invariant](played(name))
    assert broken == [], f"{name}: {invariant}\n" + "\n".join(broken)


def test_the_script_holds_the_defects_of_the_trial() -> None:
    """The proof that the test tests: the answers of the scripted model, read raw, break the
    rules (else a pass would say nothing)."""
    a = chute_libre
    plan = [PlanItem.model_validate(p) for p in a.header()["plan"]]
    assert ordre.order_error(type("H", (), {"plan": plan})(), "exercise").startswith("plan_order")
    dirty = a.s2(dirty=True)
    assert [x["dur"] for x in walk(dirty) if x.get("do") == "animate"] == [2]
    assert [x["xr"] for x in walk(dirty) if x.get("type") == "axes"] == [[0, 3]]
    assert not [x for x in walk(dirty) if x.get("do") == "erase"]  # two balls
    assert any(t.startswith("1) ") for t in (x.get("title", "") for x in walk(dirty)))
    b = circulation_sang
    head = b.header(b.PLAN_NO_STOP)
    kinds = questions.with_questions(
        [PlanItem.model_validate(p) for p in head["plan"]], set(), example_first=True
    )
    assert questions.stops_error(kinds).startswith("stops_missing")
    assert "figure_poor" in propres.error(head, [], b.s1(dirty=True))
    second = propres.error(head, [b.s1(dirty=False)], b.s2(dirty=True))
    assert "figure_empty_node" in second and "figure_orphan" in second


# --- 3. a stubborn model never costs more --------------------------------------------------------


def test_a_model_that_never_corrects_costs_no_more_calls() -> None:
    """The model gives the same faulty answer for ever: each defect is refused once, then
    signalled; the lesson goes on (never a loop of refusals), within the same cap."""
    b = circulation_sang
    stubborn = dataclasses.replace(
        b.CASE,
        replies={**b.CASE.replies, "s1": [{"step": b.s1(True)}], "s2": [{"step": b.s2(True)}]},
    )
    p = play(stubborn, stubborn=True)
    assert p.llm.unexpected == [] and len(p.llm.calls) <= b.CASE.cap, p.summary()
    assert p.outs[-1].get("type") == "end" and len(p.session.steps) == 5
    assert max(c.rank for c in p.llm.calls) <= 1
    # known limit (M5: « refused once, then signalled »): the faulty figures are then shown
    assert any("figure_empty_node" in line for line in INVARIANTS["clean_figures"](p))
    a = chute_libre
    stubborn = dataclasses.replace(
        a.CASE, replies={**a.CASE.replies, HEADER: [{"header": a.header()}]}
    )
    p = play(stubborn, stubborn=True)
    assert [c.key for c in p.llm.calls].count(HEADER) == 1  # the plan asked again once only
    assert p.llm.unexpected == [] and len(p.llm.calls) <= a.CASE.cap, p.summary()
    assert p.outs[-1].get("type") == "end"


def test_a_call_nobody_wrote_fails_with_its_name() -> None:
    """The scripted model never answers what was not written: one call too many is seen."""
    a = chute_libre
    short = dataclasses.replace(
        a.CASE, replies={k: v for k, v in a.CASE.replies.items() if k != HEADER}
    )
    # (the chain swallows the failure of the header asked alone, then asks the start again)
    with pytest.raises(AssertionError, match="no answer written for"):
        play(short)
    capped = dataclasses.replace(a.CASE, cap=2)
    with pytest.raises(AssertionError, match="over the cap of 2 calls"):
        play(capped)
    assert START in a.CASE.replies


# --- 4. found by T1 ------------------------------------------------------------------------------


@pytest.mark.xfail(
    strict=True,
    reason="Trouvé par T1 : quand l'en-tête est accepté du premier coup, l'étape 1 est gardée "
    "dès sa lecture dans le flux (`FilGenerator._early`) sans passer les contrôles des figures "
    "(M5 `propres.error`, M2/M3, Q7) : le rond rouge seul de l'essai (point 10) reste au "
    "tableau. Correctif possible dans `fil.py` (`_early` rend False si `propres.error`), mais "
    "il coûte un appel de plus au départ (premier contenu plus tard) et N1a découpe `fil.py` : "
    "à décider par Redouane (docs/ETAT.md, « Trouvé par T1 »).",
)
def test_step_1_kept_from_the_stream_has_clean_figures() -> None:
    p = play(circulation_sang.CASE_STEP_1_EARLY)
    assert p.outs[-1].get("type") == "end", p.summary()
    assert INVARIANTS["clean_figures"](p) == []


# --- 5. the final scenarios, for the reader's tests ----------------------------------------------


def _fixture(p: Played) -> dict:
    return {
        "cas": p.case.name,
        "source": p.case.source,
        "mode": p.case.request.mode,
        "fil": p.case.fil_mode,
        "enonce": p.case.request.statement,
        "reponses": p.case.answers,
        "reponses_fausses": p.case.wrong,
        "appels": [f"{c.key}#{c.rank}" for c in p.llm.calls],
        "scenario": p.scenario,
    }


@pytest.mark.parametrize("name", CASES)
def test_the_reader_fixture_is_the_final_scenario(name: str) -> None:
    """`T1_ECRIRE=1` writes the files again (after a change of a case or of the chain); the
    reader's tests (Vitest, Playwright) play exactly what the API gives."""
    path = FIXTURES / f"t1-{name}.json"
    text = json.dumps(_fixture(played(name)), ensure_ascii=False, indent=1) + "\n"
    if os.environ.get("T1_ECRIRE") == "1":
        path.write_text(text, encoding="utf-8")
    assert path.exists(), (
        f"{path.name} missing: run pytest tests/test_t1_recette.py with T1_ECRIRE=1"
    )
    assert json.loads(path.read_text(encoding="utf-8")) == json.loads(text), (
        f"{path.name} is out of date: run pytest tests/test_t1_recette.py with T1_ECRIRE=1, "
        "then the reader's tests (web: t1-recette)"
    )


def test_the_whole_test_fits_the_ci_budget() -> None:
    """Every lesson replayed (the two cases, at the scaled speed of a real lesson) in well
    under 2 min, even on a busy machine."""
    for name in CASES:
        played(name)
    assert sum(_SPENT) < BUDGET_S, _SPENT
