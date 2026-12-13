"""V2b: the real bench of 12/12 at 7 h 05 (`--mode parole --cas r2`, 6/9) and its 3 failures:
an empty speech when (b) writes before the first sentence, a clear request for another notion
asked back « X ou Y ? », two calls for the actions (an escalation under « X ou Y ? »); and
« je sais pas » whose hint must be said. No real call: the real answers are replayed."""

from __future__ import annotations

import asyncio
import io
import json
from pathlib import Path

from app.generation import actes as actes_mod
from app.generation import banc_interventions as banc
from app.generation import parole, tour_parole
from app.generation.actes import Actes, Hints, agree, decide_actes, named_choice, repair
from app.generation.banc_interventions import _Failing
from app.providers.registry import get_registry
from app.providers.simulated import ScriptedLLM
from tests.test_v2_parole import ctx_of

run = asyncio.run
HAIKU = get_registry().get("haiku")
SONNET = get_registry().get("sonnet")
FIXTURE = Path(__file__).parent / "fixtures" / "v2b_banc_reel.json"
ASK = "Tu veux dire la dérivée seconde, ou la dérivée d'une fonction multipliée par deux ?"
WRITE = '{"tableau": [{"nom": "ecrire", "quoi": "La dérivée seconde", "type": "explication"}]}'


def turn(ctx, said, said_s, acts, acts_s, escalade=None):
    async def go():
        items = []
        async for kind, value in tour_parole.run(
            ctx,
            (HAIKU, ScriptedLLM(replies=[said], ttft_s=said_s)),
            (HAIKU, ScriptedLLM(replies=[acts], ttft_s=acts_s)),
            escalade,
        ):
            items.append((kind, value))
        return items, items[-1][1]

    return run(go())


def test_the_nine_real_answers_replayed_hold_without_asking_again() -> None:
    cases = json.loads(FIXTURE.read_text(encoding="utf-8"))["cas"]
    replay = {name: {**reply, "_scale": 0.05} for name, reply in cases.items()}
    out = io.StringIO()
    results = run(banc.run_parole(replay=replay, out=out))
    assert len(results) == 9, out.getvalue()
    assert all(not bad for _, bad, _ in results), out.getvalue()
    by = {case.name: outcome for case, _, outcome in results}
    # 1. never an empty speech: the « X ou Y ? » is said, the writing set aside
    double = by["r29-derivee-double-reel"]
    assert double.said and "seconde" in double.said[0] and double.decision.resume == "attendre"
    assert len(double.decision.quick) == 2 and double.decision.forme == "orale"
    # 2. a clear request for another notion: the new programme, never « X ou Y ? »
    other = by["r28-autre-notion"]
    assert other.decision.resume == "replanifier" and len(other.decision.plan) >= 3
    assert other.said == ["D'accord, la dérivée seconde."] and not other.decision.quick
    assert other.fait == tour_parole.FAIT_PROGRAMME
    # 3. one call for the actions: no escalation under « X ou Y ? », no « étape 0 »
    asked = by["r28-derivee-double"]
    assert asked.acted.calls == 1 and not asked.acted.tried
    assert actes_mod.NOTE_NO_ESCALATION in asked.repairs
    assert not any("étape 0" in r for r in asked.repairs)
    # 4. « je sais pas »: the hint is said, with its question that awaits the answer
    hint = by["r29-sais-pas-indice-auto"]
    # R34 (point 1): its leading « pas de souci » is taken out (Gribou said its phrase)
    assert len(hint.said) == 2 and hint.said[-1].endswith("?")
    assert any(parole.REASSURED in r for r in hint.repairs)
    assert hint.decision.forme == "orale" and hint.decision.resume == "attendre"
    assert actes_mod.REPAIR_DONT_KNOW_WRITE in hint.repairs


def test_the_first_sentence_is_said_even_when_the_writing_comes_first() -> None:
    ctx = ctx_of("explique-moi le taux")
    text = "Le taux, c'est une pente. Elle mesure la montée de la courbe, pas à pas."
    items, out = turn(ctx, text, 0.05, WRITE, 0.0)
    kinds = [k for k, _ in items]
    assert kinds.index("phrase") < len(kinds) - 1 and out.said[0] == "Le taux, c'est une pente."
    assert out.decision.forme == "tableau" and out.fait == tour_parole.FAIT_ECRIRE
    # the actions are told once the first sentence is known (never a silent mini-step)
    told = next(v for k, v in items if k == "actions")
    assert told.actes.writes is not None


def test_the_actions_told_under_a_choice_carry_no_writing() -> None:
    items, out = turn(ctx_of("explique-moi la dérivée double"), ASK, 0.05, WRITE, 0.0)
    told = next(v for k, v in items if k == "actions")
    assert told.actes.writes is None and not out.speech.cut
    assert [v for k, v in items if k == "phrase"] == [ASK]
    assert out.decision.resume == "attendre" and out.decision.forme == "orale"


def test_a_choice_already_named_by_the_student_is_a_clear_request() -> None:
    ask = "Tu veux dire la dérivée seconde, ou la dérivée d'une fonction en un point ?"
    assert named_choice(ask, "explique plutôt la dérivée seconde") == "La dérivée seconde"
    assert named_choice(ask, "explique-moi la dérivée double") == ""
    assert (
        named_choice("Tu veux dire la dérivée seconde, ou la dérivée de 2f ?", "la dérivée") == ""
    )
    plan = Actes(replanifier={"titre": "La dérivée seconde", "plan": ["A", "B", "C"]})
    found, said, done = agree(plan, [ask], "explique plutôt la dérivée seconde")
    assert found.replanifier is not None and found.attendre_reponse is None
    assert said == ["D'accord, la dérivée seconde."] and done[0].startswith("question « X ou Y")
    # with a sentence before it, the question is only taken out
    found, said, done = agree(plan, ["Bonne idée.", ask], "explique plutôt la dérivée seconde")
    assert said == ["Bonne idée."] and found.replanifier is not None
    # no new programme: the question still waits for his choice
    found, said, done = agree(Actes(), [ask], "explique plutôt la dérivée seconde")
    assert said == [ask] and found.attendre_reponse is not None


def test_no_escalation_under_a_choice_and_a_failed_one_is_told() -> None:
    plan = '{"replanifier": {"titre": "La dérivée seconde", "plan": ["A", "B", "C"]}}'
    ctx = ctx_of("explique-moi la dérivée double")

    async def first() -> str:
        return ASK

    sonnet = ScriptedLLM(replies=[plan])
    acted = run(
        decide_actes(
            ctx, HAIKU, ScriptedLLM(replies=[plan]), (SONNET, sonnet), first_sentence=first
        )
    )
    assert acted.calls == 1 and sonnet.requests == [] and not acted.tried
    assert actes_mod.NOTE_NO_ESCALATION in acted.repairs

    async def plain() -> str:
        return "La dérivée seconde, c'est la dérivée de la dérivée."

    acted = run(
        decide_actes(
            ctx, HAIKU, ScriptedLLM(replies=[plan]), (SONNET, _Failing("illisible")), plain
        )
    )
    assert acted.tried and not acted.escalated and acted.calls == 2
    assert acted.actes.replanifier is not None  # Haiku's actions kept
    assert any(r.startswith("escalade échouée") for r in acted.repairs)


def test_a_step_zero_is_no_going_back_and_dont_know_is_never_written() -> None:
    ctx = ctx_of("explique-moi la dérivée double")
    found, done = repair(Actes(naviguer={"vers": "etape", "etape": 0}), ctx, Hints())
    assert found.naviguer is None and done == []
    sais = ctx_of("je sais pas", question=banc.QUESTION)
    sais.dont_know = True
    found, done = repair(Actes.model_validate(json.loads(WRITE)), sais, Hints())
    assert found.writes is None and done == [actes_mod.REPAIR_DONT_KNOW_WRITE]


def test_the_speech_prompt_tells_a_clear_request_from_two_meanings() -> None:
    assert "Une demande claire n'a qu'un sens" in parole.PAROLE_SYSTEM
    assert "dérivée double" in parole.PAROLE_SYSTEM
    assert "jamais 0" in actes_mod.ACTES_SYSTEM
