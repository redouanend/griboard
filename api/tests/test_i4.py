"""I4: the failures of the fixed rules of the bench (measure « apres-i3 ») fixed at the root:
a value close to the contract brought back to it, a misheard word never said again (checked by
the code from `compris`), the prompt's lengths counting everything said; the bench measures
another tutor (`--tuteur`) with an estimate that follows the model. Simulated and scripted
models only: no paid call."""

import asyncio
import json

import pytest

from app.generation.judge import (
    INTERVENE_SYSTEM,
    contradiction,
    decide,
    decide_stream,
    misheard,
    read_decided,
    read_decided_why,
)
from app.generation.presented import PresentationState, Visible
from app.providers.llm import get_llm
from app.providers.registry import get_registry
from app.providers.simulated import ScriptedLLM
from app.scenario import cli
from evaluations import interruptions as bench
from tests.contract import decided

ARGS = {"statement": "Les dérivées", "plan": ["A", "B"], "step_title": "A", "sentence": "x"}
STATE = PresentationState(
    etape=2,
    etapes=4,
    titre="Le taux d'accroissement",
    dites=["Cette pente entre a et a plus h s'appelle le taux d'accroissement."],
    tableau=[Visible(id="d3", type="formule", sens="\\frac{f(a+h) - f(a)}{h}")],
)
HEARD = "C'est quoi le thé ?"
UNDERSTOOD = "C'est quoi le taux ?"


# --- objection_001: a value close to the contract ---------------------------------------


@pytest.mark.parametrize(
    "field, given, read",
    [
        ("reponse", "corriger", "repondre"),  # the pedagogy put in the answer (apres-i3)
        ("reponse", "Répondre", "repondre"),
        ("reprise", "Attente", "attendre"),
        ("forme", "oral", "orale"),
        ("verdict", "correct", "juste"),
        ("pedagogie", "Correction", "corriger"),
    ],
)
def test_a_value_close_to_the_contract_is_brought_back(field, given, read) -> None:
    fields = {"forme": "orale", "dit": "Non : moins cinq au carré fait 25."} | {field: given}
    out = read_decided(decided(**fields))
    assert out is not None and getattr(out, field) == read


def test_what_changes_what_is_done_is_never_guessed() -> None:
    # an unknown resume or action stays refused (guessing could resume a waiting lesson)
    _, why = read_decided_why(decided(reprise="plus tard", forme="orale", dit="Oui."))
    assert why.startswith("format: reprise")
    assert read_decided(decided(actions=["stop"], forme="orale", dit="Oui.")) is None
    # an unknown pedagogy changes nothing that is done: its default; unknown intents dropped
    out = read_decided(
        decided(intentions=["objection", "contestation"], pedagogie="?", forme="orale", dit="Oui.")
    )
    assert out is not None and out.pedagogie == "directe" and out.intentions == ["objection"]
    assert read_decided(decided(intentions=["contestation"], forme="orale", dit="Oui.")) is None


def test_the_prompt_says_the_four_values_of_the_answer_and_how_to_correct() -> None:
    assert '`reponse`, exactement une de ces quatre valeurs : "repondre"' in INTERVENE_SYSTEM
    assert 'Corriger une erreur, c\'est `reponse` "repondre"' in INTERVENE_SYSTEM


# --- transcription_001/002/009: the misheard word -----------------------------------------


def test_the_misheard_words_are_those_replaced_in_compris() -> None:
    assert misheard(HEARD, UNDERSTOOD) == ["the"]
    assert misheard("C'est quoi la saison de la suite ?", "C'est quoi la raison de la suite ?") == [
        "saison"
    ]
    assert misheard(HEARD, "") == []  # nothing misheard
    # a word of the lesson is never a misheard one; a paraphrase (3 words or more) is not checked
    assert misheard("C'est quoi la pente ?", "C'est quoi le taux ?", "la pente entre a et b") == []
    paraphrase = ("Redis le machin bizarre avec les lettres", "Redis la formule du discriminant")
    assert misheard(*paraphrase) == []


def test_the_code_refuses_an_answer_that_repeats_the_misheard_word() -> None:
    wrong = read_decided(
        decided(compris=UNDERSTOOD, forme="orale", dit="Ce n'est pas le thé, c'est le taux.")
    )
    why = contradiction(wrong, STATE, HEARD)
    assert why.startswith("dit redit le mot mal reconnu") and "thé" not in why
    right = read_decided(decided(compris=UNDERSTOOD, forme="orale", dit="Le taux, c'est la pente."))
    assert contradiction(right, STATE, HEARD) == ""
    assert contradiction(wrong, STATE) == ""  # no student's text: nothing to check


def test_the_decision_is_asked_again_and_the_misheard_word_is_never_said_early() -> None:
    spec = get_registry().get("haiku")
    wrong = decided(compris=UNDERSTOOD, forme="orale", dit="Pas le thé : le taux. C'est la pente.")
    right = decided(compris=UNDERSTOOD, forme="orale", dit="Le taux, c'est la pente. Regarde.")
    llm = ScriptedLLM(replies=[wrong, right])
    found = asyncio.run(decide(HEARD, spec=spec, llm=llm, state=STATE, **ARGS))
    assert found.ok and found.dit.startswith("Le taux") and found.failed is not None
    assert "redit le mot mal reconnu" in found.failed.cause
    assert "(Ta décision précédente a été refusée" in llm.requests[1].messages[-1].content

    async def kinds(replies: list[str]) -> list:
        scripted = ScriptedLLM(replies=replies)
        stream = decide_stream(HEARD, spec=spec, llm=scripted, state=STATE, **ARGS)
        return [(k, v) async for k, v in stream]

    seen = asyncio.run(kinds([wrong, right]))
    assert [k for k, _ in seen] == ["forme", "decision"]  # « pas le thé » never said early
    assert seen[-1][1].dit.startswith("Le taux")
    assert [k for k, _ in asyncio.run(kinds([right]))] == ["forme", "debut", "decision"]


def test_the_prompt_asks_for_compris_before_the_answer() -> None:
    example = INTERVENE_SYSTEM[INTERVENE_SYSTEM.index('{"intentions"') :]
    assert example.index('"actions"') < example.index('"compris"') < example.index('"dit"')
    assert "Écris alors dans `compris` sa phrase avec le mot de la leçon" in INTERVENE_SYSTEM
    assert "même pour le corriger" in INTERVENE_SYSTEM


# --- the other failures of layer 1 and the weak substance: the prompt ----------------------


def test_the_prompt_answers_the_failures_of_the_measure_after_i3() -> None:
    for rule in (
        "**tout ce qui est dit compté**",  # hors_sujet_001/003: the transition counts
        "question sur toi ou la connexion (« tu m'entends ? »), 8 mots au plus",
        "`dit` ne parle jamais du retour à la leçon",  # « on continue… on reprend… »
        "2 à 10 mots vers la leçon",
        "est toujours recentrée",  # hors_sujet_006: the prompt said both
        "hésitation seule (« euh… », « hmm ») n'est ni une question ni une ambiguïté",
        "ne la lui redemande pas",  # action_010
        "la définition précise déjà dite",  # cours_012
        "ne redis ni les phrases déjà dites ni les explications déjà tentées",  # incompréhension
        "sans t'excuser ni rien effacer",  # objection_002
        "seulement l'élément désigné",  # action_011 (R10: « efface le tableau » erases it all)
    ):
        assert rule in INTERVENE_SYSTEM, rule
    assert "5 à 15 mots" not in INTERVENE_SYSTEM


def test_cours_005_accepts_one_third_said_as_divided_by_three() -> None:
    case = next(c for c in bench.load_cases() if c.id == "cours_005")
    said = "Le cône a un volume trois fois plus petit : on divise par trois."
    seen = bench.Observed(True, "orale", said, "auto")
    assert bench.check(case.attendu, seen).ok


# --- 3. the tutor measured: `--tuteur` ------------------------------------------------------


def test_the_estimate_follows_the_tutor() -> None:
    registry = get_registry()
    haiku, sonnet, judge = registry.get("haiku"), registry.get("sonnet"), registry.get("sonnet-bas")
    assert bench.tutor_output(haiku) == bench.TUTOR_OUTPUT_TOKENS
    assert bench.tutor_output(sonnet) > bench.TUTOR_OUTPUT_TOKENS  # it thinks first
    fixtures, cases = bench.load_fixtures(), bench.load_cases()
    cheap = bench.estimate(cases, fixtures, haiku, judge)
    dear = bench.estimate(cases, fixtures, sonnet, judge)
    # A1: the contract grew by one field (`reponses_rapides`): the Sonnet estimate is ≈ 1.50 $
    assert 0.2 < cheap < 0.4 and 1.0 < dear < 1.6 and dear > 3 * cheap
    # the judge counted apart even when it is the tutor's model
    same = bench.estimate(cases, fixtures, judge, judge)
    assert same == pytest.approx(dear, rel=0.01)


def test_the_command_measures_the_tutor_asked(tmp_path, capsys) -> None:
    args = ["eval", "interruptions", "--simule", "--cas", "avancement", "--sortie", str(tmp_path)]
    assert cli.main([*args, "--tuteur", "sonnet", "--estimer"]) == 0
    assert "tuteur sonnet ; juge sonnet-bas" in capsys.readouterr().out
    assert cli.main([*args, "--tuteur", "sonnet", "--etiquette", "t"]) == 0
    data = json.loads((tmp_path / "mesure-t-simule.json").read_text(encoding="utf-8"))
    assert data["tuteur"] == "sonnet" and data["juge"] == "sonnet-bas"
    assert cli.main([*args, "--etiquette", "d"]) == 0  # default: the exchanges' model
    assert json.loads((tmp_path / "mesure-d-simule.json").read_text())["tuteur"] == "haiku"
    assert cli.main([*args, "--tuteur", "inconnu", "--estimer"]) == 1
    assert "unknown model 'inconnu'" in capsys.readouterr().out


def test_the_whole_bench_still_runs_simulated_with_another_tutor() -> None:
    fixtures, cases = bench.load_fixtures(), bench.load_cases()
    registry, llm = get_registry(), get_llm(provider="simule")
    report = asyncio.run(
        bench.run(
            cases,
            fixtures,
            tutor=registry.get("sonnet"),
            tutor_llm=llm,
            judge=registry.get("sonnet"),
            judge_llm=llm,
            budget_usd=50.0,
        )
    )
    assert len(report.results) == 87 and not report.stopped and report.judge == "sonnet"
