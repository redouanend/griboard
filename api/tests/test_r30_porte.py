"""R30 (banc réel R29 du 12/12 à 3 h: 5/9 tenus, 7 redemandés): `porte` is the code's (R16) when
no answer of the tutor is recent, a question of precision keeps its text, a question ending a
replan is taken out. The 9 cases replayed with the real model's replies (fixtures, rebuilt from
the causes the bench wrote): 9/9 decided at the first call. No real call (scripted)."""

from __future__ import annotations

import asyncio
import dataclasses
import io
import json
from pathlib import Path

import pytest

from app.generation import banc_interventions as banc
from app.generation import referent
from app.generation.judge import (
    REPAIR_ABOUT,
    REPAIR_REPLAN_ASK,
    REPAIR_WAITS,
    contradiction,
    decide,
    decide_stream,
    mended,
    read_decided,
)
from app.generation.presented import LastExchange, render
from app.providers.simulated import ScriptedLLM
from tests.contract import decided
from tests.test_judge import SPEC, STATEMENT

run = asyncio.run
FIXTURES = json.loads(
    (Path(__file__).parent / "fixtures" / "r30_banc_reel.json").read_text(encoding="utf-8")
)["cas"]
ARGS = dict(
    statement=STATEMENT,
    plan=banc.PLAN,
    step_title=banc.PLAN[1],
    sentence=banc.SAID[-1],
    spec=SPEC,
)
DIVIDE = "attends j'ai pas compris pourquoi on divise par h"
DOUBLE = "explique-moi la dérivée double"
ASK_DOUBLE = "Tu veux la dérivée seconde, ou la dérivée de la fonction double ?"


def _old(tours: int) -> LastExchange:
    return LastExchange(
        eleve="c'est quoi la vitesse moyenne ?",
        tuteur=banc.SPEED_SAID,
        objet="la vitesse moyenne",
        forme="orale",
        tours=tours,
    )


# --- 4. the 9 cases of the real bench, with the real replies: 9/9 without asking again ----------


def test_the_fixtures_cover_the_nine_cases_of_the_real_bench() -> None:
    names = {c.name for c in banc.all_cases() if "r2" in c.name}
    assert names == set(FIXTURES)
    assert len(FIXTURES) == 9


@pytest.mark.parametrize("name", sorted(FIXTURES))
def test_the_real_reply_is_decided_at_the_first_call(name: str) -> None:
    case = next(c for c in banc.all_cases() if c.name == name)
    reply = FIXTURES[name]["reponse"]
    # the expectations of the case, without what the simulated first reply was refused for
    expect = dataclasses.replace(case.expect, first_refused="", repaired="", once=True)
    played = dataclasses.replace(case, expect=expect, replies=[reply])
    found, state = run(banc.play(played, SPEC, None, [], False, {}))
    assert found.ok and found.failed is None, found.cause
    assert banc.failures(played, found, state, real=False) == []


def test_the_real_replies_are_repaired_by_the_code() -> None:
    about = {"r28-jamais-taire", "r28-sais-pas", "r29-sais-pas-indice-auto"}
    about |= {"r29-attends-on-attend", "r29-compris-reformule"}
    about |= {"r28-derivee-double", "r29-derivee-double-reel"}
    for name in sorted(FIXTURES):
        case = next(c for c in banc.all_cases() if c.name == name)
        played = dataclasses.replace(case, replies=[FIXTURES[name]["reponse"]])
        found, _ = run(banc.play(played, SPEC, None, [], False, {}))
        porte = any(r.startswith("porte ") for r in found.repairs)
        assert porte == (name in about), (name, found.repairs)
        if name == "r28-autre-notion":
            assert REPAIR_REPLAN_ASK in found.repairs
            assert not found.dit.rstrip().endswith("?") and found.quick == []
            assert found.resume == "replanifier" and found.title == "La dérivée seconde"


# --- 1. `porte` repaired when no answer is recent ------------------------------------------------


def test_porte_reponse_without_a_recent_answer_becomes_the_step() -> None:
    out = read_decided(
        decided(intentions=["incomprehension"], dit="C'est une pente.", porte="reponse")
    )
    for state in (banc.base_state(), banc.base_state(dernier=_old(3))):
        fixed, repairs = mended(out, DIVIDE, state)
        assert fixed.porte == "etape"
        assert repairs == [REPAIR_ABOUT.format(was="reponse")]
    # a recent answer: `porte` is the model's, nothing repaired
    recent = banc.base_state(dernier=_old(2))
    assert mended(out, DIVIDE, recent) == (out, [])


def test_a_board_after_an_old_answer_is_still_asked_again() -> None:
    # « écris-le » 3 tours after: what it writes may be the old answer, not the step (R16)
    out = read_decided(
        decided(forme="tableau", geste="ecrire", ecrire=banc.SPEED_WRITE, porte="reponse")
    )
    state = banc.base_state(dernier=_old(3))
    assert mended(out, "écris-le au tableau", state)[1] == []
    results = run(banc.run(only="ref-ancienne", out=io.StringIO()))
    assert all(not bad for _, bad, _ in results)


def test_a_question_of_precision_keeps_its_text_and_quick_answers() -> None:
    reply = decided(
        reponse="preciser",
        reprise="attendre",
        porte="doute",
        dit=ASK_DOUBLE,
        reponses_rapides=["La dérivée seconde", "La fonction double"],
    )
    llm = ScriptedLLM(replies=[reply])
    found = run(decide(DOUBLE, llm=llm, state=banc.base_state(), **ARGS))
    assert found.ok and found.failed is None and len(llm.requests) == 1
    assert found.dit == ASK_DOUBLE and found.resume == "attendre"
    assert found.quick == ["La dérivée seconde", "La fonction double"]
    assert found.about == "etape" and found.reponse == "preciser"


def test_a_doubt_answered_as_an_answer_is_still_a_precision_that_waits() -> None:
    out = read_decided(decided(reprise="auto", porte="doute", dit=ASK_DOUBLE, transition="Bon."))
    fixed, repairs = mended(out, DOUBLE, banc.base_state())
    assert fixed.reponse == "preciser" and fixed.reprise == "attendre" and fixed.porte == "etape"
    assert repairs == [REPAIR_ABOUT.format(was="doute"), REPAIR_WAITS]


def test_the_second_attempt_never_erases_the_text() -> None:
    # the 1st reply unreadable, the 2nd a precision: its words and its quick answers kept
    reply = decided(
        reponse="preciser",
        reprise="attendre",
        porte="doute",
        dit=ASK_DOUBLE,
        reponses_rapides=["La dérivée seconde", "La fonction double"],
    )
    for stream in (False, True):
        llm = ScriptedLLM(replies=["pas du JSON", reply])
        if stream:

            async def items(llm=llm) -> list:
                return [
                    x async for x in decide_stream(DOUBLE, llm=llm, state=banc.base_state(), **ARGS)
                ]

            found = run(items())[-1][1]
        else:
            found = run(decide(DOUBLE, llm=llm, state=banc.base_state(), **ARGS))
        assert found.ok and found.failed is not None, stream
        assert found.dit == ASK_DOUBLE and len(found.quick) == 2


def test_the_prompt_says_porte_is_fixed_when_no_answer_is_recent() -> None:
    assert "`porte` est fixé par le système" in render(banc.base_state())
    old = render(banc.base_state(dernier=_old(3)))
    assert 'fixé par le système ("etape")' in old
    recent = render(banc.base_state(dernier=_old(1)))
    assert "fixé par le système" not in recent and '`porte` "reponse"' in recent
    # left empty, the code fills it by the rule of R16
    assert referent.about("écris-le", "", None) == "etape"
    assert referent.about("écris-le", "", _old(1)) == "reponse"
    assert referent.about(DIVIDE, "", None) == ""


# --- 3. a question asked with « replanifier » ---------------------------------------------------


def test_a_question_ending_a_replan_is_taken_out() -> None:
    out = read_decided(
        decided(
            intentions=["demande_action"],
            reprise="replanifier",
            dit="D'accord, on passe à la dérivée seconde. Tu es prêt ?",
            plan=["La dérivée seconde"],
            titre="La dérivée seconde",
            reponses_rapides=["Oui", "Non"],
        )
    )
    assert contradiction(out).startswith("question posée avec la reprise replanifier")
    fixed, repairs = mended(out)
    assert fixed.dit == "D'accord, on passe à la dérivée seconde."
    assert fixed.reponses_rapides == [] and repairs == [REPAIR_REPLAN_ASK]
    assert contradiction(fixed) == ""
    # a check (`verifie`) with a replan: taken out too
    check = out.model_copy(
        update={"dit": "On passe à la dérivée seconde.", "verifie": "Ça te va ?"}
    )
    fixed, repairs = mended(check)
    assert fixed.verifie == "" and repairs == [REPAIR_REPLAN_ASK] and contradiction(fixed) == ""


def test_a_replan_that_is_only_a_question_is_still_asked_again() -> None:
    out = read_decided(
        decided(reprise="replanifier", dit="On passe à la dérivée seconde ?", plan=["A"], titre="B")
    )
    assert mended(out)[1] == []
    assert contradiction(out).startswith("question posée avec la reprise replanifier")
    # a question of precision with a new plan stays refused (R28)
    ask = out.model_copy(update={"reponse": "preciser", "dit": "Celle-ci, ou l'autre ?"})
    assert mended(ask)[1] == [] and contradiction(ask).startswith("question de précision")
