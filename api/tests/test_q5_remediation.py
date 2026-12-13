"""Q5 (DECISIONS 13/12 1 h 50): reliable remediation and fixes of the Q4 bench.

1. typical errors carried by the question, recognised by the code (value, choice, form);
2. the take-up added at the head of the prepared step, never a step written again;
3. the first hint after a recognised error starts from it;
4. the answer before the question looked for in the voice and the choices too;
5. right first time: a short validation, never a copy of a result already written;
6. tolerance: the rounding asked covered, the struck error never inside;
7. fewer escalations at step 1: a schema missing at a repair, a repeated beat: signals; the
   circuit template; `\\rightleftharpoons`.
No real call: scripted models only.
"""

from __future__ import annotations

import asyncio
import copy
import json
from types import SimpleNamespace

import pytest

from app.generation import banc_contenu as bc
from app.generation import controls, mistakes, reprise, tolerance
from app.generation.fil import (
    FIRST_SAY,
    HELPED_SAY,
    Event,
    FilGenerator,
    FilSession,
    _with_result,
)
from app.generation.judge import Judgement, error_hint
from app.generation.prompts import (
    CIRCUIT_EXAMPLE,
    LessonRequest,
    circuit_note,
    fil_part_repair_message,
    fil_repair_message,
)
from app.providers.simulated import ScriptedLLM
from app.scenario.answers import answer_problems
from app.scenario.models import Header, PlanItem, Question, Step
from app.scenario.report import Problem
from app.scenario.tex import tex_errors
from app.scenario.validate import validate_step
from tests.test_generation import HAIKU, dumps, limited

# --- 1. typical errors ---------------------------------------------------------------------


def _q(**kw) -> Question:
    data = {
        "ask": "Combien vaut x ?",
        "answer": {"type": "number", "value": 4},
        "hints": ["Regarde le signe."],
        "solution": [{"say": "On trouve 4."}],
    }
    data.update(kw)
    return Question.model_validate(data)


NUMBER = _q(
    erreurs=[
        {"reponse": "10", "cause": "Tu as additionné au lieu de multiplier.", "reprise": "x"},
        {"reponse": "-4", "cause": "Le signe a été oublié."},
    ]
)


def test_errors_are_read_without_ever_failing() -> None:
    q = _q(erreurs=[{"reponse": "3"}, {"cause": "sans réponse"}, "texte", {"reponse": 7}] * 2)
    assert [e.reponse for e in q.erreurs] == ["3", "7", "3"]  # 3 at most, bad ones dropped
    long = _q(erreurs=[{"reponse": "1", "cause": "x" * 500}])
    assert len(long.erreurs[0].cause) == 200


@pytest.mark.parametrize(
    ("given", "planned"),
    [
        ("10", "10"),
        ("Je pense que c'est 10.", "10"),
        ("10,0", "10"),
        ("−4", "−4"),
        ("-4", "−4"),
        ("7", None),
    ],
)
def test_a_number_is_recognised_by_its_value(given: str, planned: str | None) -> None:
    found = mistakes.recognised(NUMBER, given)
    assert (found.error.reponse if found.error else None) == planned
    assert found.given  # the exact text, kept


def test_a_choice_is_recognised_and_every_distractor_is_an_error() -> None:
    q = _q(
        ask="Que fait-on ?",
        answer={"type": "choice", "index": 0},
        choices=["Isoler x", "Développer", "Diviser par 3"],
        erreurs=[{"reponse": "Développer", "cause": "Il n'y a rien à développer."}],
    )
    assert [e.reponse for e in mistakes.completed(q)] == ["Développer", "Diviser par 3"]
    assert mistakes.recognised(q, "la B").error.cause == "Il n'y a rien à développer."
    assert mistakes.recognised(q, "diviser par 3").error.reponse == "Diviser par 3"
    assert mistakes.recognised(q, "la A").error is None  # the right one: no error


def test_the_struck_error_of_the_solution_is_one_never_its_sentence() -> None:
    q = _q(
        answer={"type": "number", "value": 6.9, "unit": "V"},
        solution=[
            {
                "say": "On pourrait additionner. C'est faux : la LED prend une partie.",
                "do": [
                    {
                        "do": "draw",
                        "el": {"type": "text", "id": "err", "text": "9 + 2,1 = 11,1 V ?"},
                    },
                    {"do": "strike", "ids": ["err"]},
                ],
            }
        ],
    )
    errors = mistakes.completed(q)
    assert [e.reponse for e in errors] == ["11,1"]
    assert "LED" in errors[0].cause or "additionner" in errors[0].cause
    expr = _q(
        answer={"type": "expr", "value": "3*x - 6"},
        solution=[
            {
                "say": "Non : le −2 aussi est multiplié.",
                "do": [
                    {
                        "do": "draw",
                        "el": {
                            "type": "text",
                            "id": "e",
                            "text": "3(x − 2) = 3x − 2 ? Non : le −2 aussi",
                        },
                    },
                    {"do": "strike", "ids": ["e"]},
                ],
            }
        ],
    )
    assert all(len(e.reponse) < 40 for e in mistakes.completed(expr))


def test_an_expression_is_recognised_by_its_form() -> None:
    q = _q(
        answer={"type": "expr", "value": "3*x - 6"},
        erreurs=[{"reponse": "3*x - 2", "cause": "Le 3 ne multiplie que x."}],
    )
    assert mistakes.recognised(q, "3x-2").error is not None
    assert mistakes.recognised(q, "x - 2").error is None


def test_the_gap_lines_name_the_error_or_say_it_was_not_planned() -> None:
    lines = mistakes.gap_lines(NUMBER, ["10", "12"])
    assert "erreur prévue « 10 »" in lines[0] and "additionné" in lines[0]
    assert "erreur non prévue" in lines[1] and '"12"' in lines[1]


# --- 3. the first hint from the error -------------------------------------------------------


def test_the_first_hint_starts_from_the_recognised_error() -> None:
    out = error_hint(NUMBER, "10", Judgement("faux", "code"), wrong=0)
    assert out.relance == "Tu as trouvé « 10 » : tu as additionné au lieu de multiplier."
    assert out.missing == out.relance
    # the second wrong answer, an unknown error, a right answer: unchanged
    assert error_hint(NUMBER, "10", Judgement("faux", "code"), wrong=1).relance == ""
    assert error_hint(NUMBER, "7", Judgement("faux", "code"), wrong=0).relance == ""
    assert error_hint(NUMBER, "4", Judgement("juste", "code"), wrong=0).relance == ""


# --- 2. the take-up added at the head ---------------------------------------------------------


def _beat(text: str, el: str) -> dict:
    return {"say": text, "do": [{"do": "draw", "el": {"type": "text", "id": el, "text": text}}]}


METHOD = {
    "ask": "Quelle démarche pour résoudre 3(x − 2) = 5x + 4 ?",
    "answer": {"type": "choice", "index": 0},
    "choices": ["Développer puis isoler x", "Diviser par 3", "Essayer des valeurs"],
    "hints": ["Le 3 multiplie la parenthèse."],
    "solution": [{"say": "On développe d'abord, puis on isole x."}],
    "genre": "methode",
    "erreurs": [
        {
            "reponse": "Diviser par 3",
            "cause": "Diviser seulement le membre de gauche casse l'égalité.",
            "reprise": "Une balance : ce qu'on fait à un plateau, on le fait à l'autre.",
        }
    ],
}
COMPUTE = {
    "ask": "Que vaut x ?",
    "answer": {"type": "number", "value": -5},
    "hints": ["Rassemble les x à droite."],
    "solution": [{"say": "On trouve x égal à moins cinq, et on vérifie."}],
    "genre": "calcul",
}


def _header() -> dict:
    items = [("Situation", "explain", None), ("Démarche", "question", "methode"),
             ("Calcul de x", "question", "calcul"), ("À retenir", "explain", None)]  # fmt: skip
    plan = [
        PlanItem(id=f"s{k}", title=t, kind=kind, dur=40, genre=g).model_dump(exclude_none=True)
        for k, (t, kind, g) in enumerate(items, 1)
    ]
    return {"version": 1, "lang": "fr", "layout": "cahier", "title": "Équation",
            "mode": "exercise", "length": "court", "plan": plan}  # fmt: skip


S1 = {"id": "s1", "kind": "explain",
      "beats": [_beat("On veut résoudre l'équation donnée.", "t_eq"),
                _beat("Le 3 multiplie toute la parenthèse.", "t_par")]}  # fmt: skip
S2 = {"id": "s2", "kind": "question",
      "beats": [_beat("Deux membres, une égalité à garder.", "t_mb"),
                _beat("Plusieurs démarches sont possibles ici.", "t_dm")],
      "question": METHOD}  # fmt: skip
S3 = {"id": "s3", "kind": "question",
      "beats": [_beat("On développe le membre de gauche.", "t_dev"),
                _beat("Puis on regroupe les x du même côté.", "t_grp")],
      "question": COMPUTE}  # fmt: skip
TAKE_UP = {
    "reprise": [
        {
            "say": "Tu as répondu diviser par 3 : diviser un seul membre casse l'égalité.",
            "do": [
                {
                    "do": "draw",
                    "el": {
                        "type": "text",
                        "id": "rp_bal",
                        "text": "Balance : même geste des deux côtés",
                    },
                }
            ],
        },
        {"say": "Pense à une balance : ce qu'on retire d'un plateau, on le retire de l'autre."},
    ]
}
WRONG = [Event("s2", "reponse", "Diviser par 3", False, "faux"), Event("s2", "indice"),
         Event("s2", "reponse", "la A", True, "juste")]  # fmt: skip


async def _lesson(replies: list[str]) -> tuple[FilGenerator, FilSession, ScriptedLLM]:
    llm = ScriptedLLM(replies=replies)
    g = FilGenerator(HAIKU, llm_for=lambda s: limited(llm), system="SYSTEM")
    session = FilSession(LessonRequest("Résoudre 3(x − 2) = 5x + 4.", "exercise"), "interactif")
    _ = [e async for e in g.start(session)]
    await g.drain()
    return g, session, llm


def _start() -> list[str]:
    return [dumps({"header": _header(), "steps": [S1]}), dumps({"step": S2}), dumps({"step": S3})]


async def test_the_take_up_is_added_at_the_head_of_the_prepared_step() -> None:
    g, session, llm = await _lesson([*_start(), dumps(TAKE_UP)])
    await g.next_step(session, "s1", [])
    prepared = await g.next_step(session, "s2", [])  # s3 prepared while s2 plays
    assert prepared["step"]["id"] == "s3"
    out = await g.next_step(session, "s2", WRONG)
    said = [b["say"] for b in out["step"]["beats"]]
    kept = [b["say"] for b in S3["beats"]]
    assert said[-2:] == kept  # the prepared step, as it is
    assert out["step"]["question"]["ask"] == COMPUTE["ask"]
    assert any("Tu as répondu diviser par 3" in s for s in said)
    assert said.index(next(s for s in said if "Tu as répondu" in s)) < len(said) - 2
    assert session.discarded == 0 and out["rewritten"]
    # one call, the take-up alone; the error recognised and its cause told
    asked = llm.requests[-1].messages[-1].content
    assert "erreur prévue « Diviser par 3 »" in asked and "casse l'égalité" in asked
    assert "telle quelle" in asked and "Tout à l'heure" in asked
    assert [r.attempt for r in g.records if r.step == "s3"][-1] == "s3:remediation"
    # the step committed is the one played (the take-up in the conversation)
    assert g.playing(session, "s3")
    assert "rp_bal" in session.turns[-1].content  # the take-up, in the conversation


async def test_a_take_up_without_the_answer_quoted_is_asked_again_then_quoted_by_the_code() -> None:
    bad = {"reprise": [{"say": "Une balance garde son équilibre si on agit des deux côtés."}]}
    g, session, llm = await _lesson([*_start(), dumps(bad), dumps(bad)])
    await g.next_step(session, "s1", [])
    await g.next_step(session, "s2", [])
    out = await g.next_step(session, "s2", WRONG)
    said = [b["say"] for b in out["step"]["beats"]]
    assert any(s.startswith("Tout à l'heure, tu as répondu « Diviser par 3 ».") for s in said)
    assert said[-2:] == [b["say"] for b in S3["beats"]]
    refused = [r for r in g.records if r.attempt == "s3:remediation"]
    assert refused and refused[0].outcome == "invalide"
    assert "reprise_cite" in refused[0].error_messages[0]


async def test_a_take_up_that_cannot_be_written_leaves_the_prepared_step() -> None:
    g, session, _ = await _lesson([*_start(), "pas du JSON", "toujours pas"])
    await g.next_step(session, "s1", [])
    await g.next_step(session, "s2", [])
    out = await g.next_step(session, "s2", WRONG)
    said = [b["say"] for b in out["step"]["beats"]]
    assert said[-2:] == [b["say"] for b in S3["beats"]]
    assert not any("rp_" in json.dumps(b) for b in out["step"]["beats"])


async def test_a_right_answer_keeps_the_prepared_step_without_a_call() -> None:
    g, session, llm = await _lesson(_start())
    await g.next_step(session, "s1", [])
    await g.next_step(session, "s2", [])
    calls = len(llm.requests)
    out = await g.next_step(session, "s2", [Event("s2", "reponse", "la A", True, "juste")])
    assert len(llm.requests) == calls and not out["rewritten"]
    # Q5 (point 5): a method chosen right first time: a short validation, nothing copied
    assert out["step"]["beats"][0] == {"say": FIRST_SAY}


def test_the_take_up_checks() -> None:
    q = Question.model_validate(METHOD)
    combined = {"id": "s3", "beats": [*TAKE_UP["reprise"], *S3["beats"]], "question": COMPUTE}
    assert reprise.problems(TAKE_UP["reprise"], combined, q, "Diviser par 3") == []
    copied = [{"say": "Tu as répondu diviser par 3. On développe d'abord, puis on isole x."}]
    found = reprise.problems(copied, combined, q, "Diviser par 3")
    assert any("reprise_copy" in p.msg for p in found)
    three = [{"say": "Tu as répondu diviser par 3."}] * 3
    assert any("1 or 2 beats" in p.msg for p in reprise.problems(three, combined, q, "x"))
    # the prepared step whole behind the take-up
    assert reprise.kept_problems(S3, combined, 2) == []
    lost = copy.deepcopy(combined)
    lost["beats"] = lost["beats"][:3]
    assert reprise.kept_problems(S3, lost, 2)


def test_a_number_take_up_quotes_the_value() -> None:
    assert reprise.cites("Tu as trouvé 10 : tu as additionné.", NUMBER, "Je pense que c'est 10.")
    assert not reprise.cites("Tu as additionné au lieu de multiplier.", NUMBER, "10")


# --- 5. right first time ------------------------------------------------------------------


def _session(events, question: dict) -> SimpleNamespace:
    asked = Step.model_validate({"id": "s5", "kind": "question", "beats": [{"say": "À toi."}],
                                 "question": question})  # fmt: skip
    return SimpleNamespace(find_step=lambda sid: asked if sid == "s5" else None,
                           events=events, written={})  # fmt: skip


def test_right_first_time_a_result_already_written_is_never_copied() -> None:
    q = {**COMPUTE, "genre": "calcul"}
    nxt = Step.model_validate(
        {
            "id": "s6",
            "kind": "explain",
            "beats": [
                {
                    "say": "Donc x vaut moins cinq.",
                    "do": [{"do": "draw", "el": {"type": "math", "id": "m_x", "tex": "x = -5"}}],
                }
            ],
        }  # fmt: skip
    )
    first = [SimpleNamespace(step="s5", kind="reponse", correct=True, verdict="juste")]
    out = _with_result(_session(first, q), "s5", nxt)
    assert out.beats[0].say == FIRST_SAY and out.beats[0].do == []
    helped = [
        SimpleNamespace(step="s5", kind="reponse", correct=False, verdict="faux"),
        SimpleNamespace(step="s5", kind="indice", correct=None, verdict=None),
        SimpleNamespace(step="s5", kind="reponse", correct=True, verdict="juste"),
    ]
    out = _with_result(_session(helped, q), "s5", nxt)
    assert out.beats[0].say == HELPED_SAY
    # nothing written yet: the result is written (an echo, as before)
    bare = Step.model_validate({"id": "s6", "kind": "explain", "beats": [{"say": "Suite."}]})
    out = _with_result(_session(first, q), "s5", bare)
    assert out.beats[0].say.startswith("Du premier coup") and out.beats[0].do


def test_a_wrong_answer_taken_up_gets_no_other_explanation() -> None:
    wrong = [SimpleNamespace(step="s5", kind="reponse", correct=False, verdict="faux")]
    taken = Step.model_validate({"id": "s6", "kind": "explain", "beats": [
        {"say": "Tu as répondu 3 : le signe a été oublié."}, {"say": "Suite."}]})  # fmt: skip
    out = _with_result(_session(wrong, COMPUTE), "s5", taken)
    assert out.beats[0].say == "La bonne réponse, c'était −5."
    plain = Step.model_validate({"id": "s6", "kind": "explain", "beats": [{"say": "Suite."}]})
    out = _with_result(_session(wrong, COMPUTE), "s5", plain)
    assert out.beats[0].say.startswith("La bonne réponse, c'était −5. On trouve")


# --- 4. the answer before the question: the voice and the choices ------------------------


def _ask(beats: list[dict], question: dict) -> dict:
    return {"id": "s2", "kind": "question", "beats": beats, "question": question}


def test_a_calculation_said_before_the_question_is_refused() -> None:
    q = {"ask": "Combien vaut $U_R$ ?", "answer": {"type": "number", "value": 6.9, "unit": "V"},
         "hints": ["h"], "solution": [{"say": "s"}]}  # fmt: skip
    said = _ask([{"say": "Il reste donc 9 moins 2,1 pour la résistance."}], q)
    assert any("one operation away" in p.msg for p in controls.value_problems(said))
    clean = _ask([{"say": "Le générateur donne 9 volts, la LED en prend une partie."}], q)
    assert controls.value_problems(clean) == []
    assert controls.spoken_ops("6,9 divisé par 220") == ""  # accents: flat() first
    assert controls.spoken_ops("6.9 divise par 220") == "6.9 / 220"


def test_numbers_said_count_for_the_one_operation_check() -> None:
    q = {"ask": "Combien vaut $U_R$ ?", "answer": {"type": "number", "value": 6.9},
         "hints": ["h"], "solution": [{"say": "s"}]}  # fmt: skip
    step = _ask([{"say": "Le générateur donne 9 volts et la LED prend 2,1 volts."}], q)
    assert [p.type for p in controls.one_op_problems(step)] == ["one_op"]


def test_a_right_choice_that_repeats_the_question_word_is_signalled() -> None:
    q = {"ask": "Lequel est un atome ?", "answer": {"type": "choice", "index": 0},
         "choices": ["un atome de carbone (C)", "une molécule d'eau", "du sel"],
         "hints": ["h"], "solution": [{"say": "s"}]}  # fmt: skip
    found = controls.choice_problems(_ask([{"say": "Voici trois corps."}], q))
    assert [p.type for p in found] == ["choice_given"] and "atome" in found[0].msg
    fair = {**q, "choices": ["C", "H₂O", "NaCl"]}
    assert controls.choice_problems(_ask([{"say": "Voici trois corps."}], fair)) == []


# --- 6. tolerance -------------------------------------------------------------------------


def _hq(ask: str, answer: dict, consts=(), solution=None, erreurs=()) -> tuple[Question, Header]:
    header = Header.model_validate(
        {**_header(), "consts": [{"name": n, "value": v} for n, v in consts]}
    )
    q = Question.model_validate(
        {
            "ask": ask,
            "answer": answer,
            "hints": ["h"],
            "solution": solution or [{"say": "s"}],
            "erreurs": list(erreurs),
        }  # fmt: skip
    )
    return q, header


def test_the_rounding_of_intermediate_values_is_within_the_tolerance() -> None:
    q, h = _hq("Calcule la puissance dissipée par R.",
               {"type": "number", "value": 0.22, "tol": 0.005, "unit": "W",
                "expr": "(E - UL)^2 / R"},
               consts=[("E", 9.0), ("UL", 2.1), ("R", 220)])  # fmt: skip
    tol, why = tolerance.fitted_tol(q, h)
    assert tol >= 0.01 and "arrondi" in why  # 0,21 (with I = 0,031 A) is right


def test_the_significant_figures_asked_are_never_refused() -> None:
    q, h = _hq("Quantité de matière, à 2 chiffres significatifs ?",
               {"type": "number", "value": 0.013, "tol": 0.0003, "unit": "mol",
                "expr": "m / M"}, consts=[("m", 2.0), ("M", 159.6)])  # fmt: skip
    assert answer_problems(q, "s2", h, {}) == []  # 0,013 for 0,01253: right
    tol, _ = tolerance.fitted_tol(q, h)
    assert abs(0.0125 - 0.013) <= tol and abs(0.013 - 0.013) <= tol


def test_the_struck_error_is_never_within_the_tolerance() -> None:
    error = {"type": "text", "id": "e", "text": "T = 2π/ω₀ = 0,31 s"}
    struck = [
        {
            "say": "On pourrait prendre 2π/ω₀. Faux : la pulsation est amortie.",
            "do": [{"do": "draw", "el": error}, {"do": "strike", "ids": ["e"]}],
        }
    ]
    answer = {"type": "number", "value": 0.32, "tol": 0.01, "unit": "s"}
    q, h = _hq("Calcule la pseudo-période, à 2 chiffres significatifs.", answer, solution=struck)
    tol, why = tolerance.fitted_tol(q, h)
    assert abs(0.31 - 0.32) > tol and abs(0.3157 - 0.32) <= tol and "erreur" in why
    dumped = q.model_dump(mode="json", exclude_none=True)
    step = Step.model_validate(
        {"id": "s2", "kind": "question", "beats": [{"say": "x"}], "question": dumped}
    )
    fitted, line = tolerance.fitted(step, h)
    assert fitted.question.answer.tol == tol and "tolérance" in line


# --- 7. step 1's repairs, the circuit, the equilibrium sign -------------------------------


def test_the_circuit_template_is_valid_and_shown_with_an_electric_repair() -> None:
    raw = json.loads(json.dumps(_header()))
    header = Header.model_validate(raw)
    step = {"id": "s1", "kind": "explain", "beats": [{"say": "Voici le circuit et ses données.",
            "do": [{"do": "draw", "el": json.loads(CIRCUIT_EXAMPLE)}]}]}  # fmt: skip
    report = validate_step(step, header, [])
    assert report.ok, report.errors
    assert not [e for e in report.errors if e.type == "circuit"]
    err = [Problem("schema", "s1", "", (), "unreadable: Expecting ',' … lib:resistance …")]
    assert "Gabarit d'un circuit" in fil_repair_message(err, "s1")
    assert "Gabarit d'un circuit" in fil_part_repair_message(err, "s1", [0], False)
    assert circuit_note([Problem("tex", "s1", "", (), "bad tex")]) == ""


def test_the_equilibrium_sign_is_accepted() -> None:
    assert tex_errors(r"CH_3COOH + H_2O \rightleftharpoons CH_3COO^- + H_3O^+") == ()


async def test_a_repeated_beat_after_a_repair_is_never_a_refusal() -> None:
    g = FilGenerator(HAIKU, llm_for=lambda s: None, system="SYSTEM")
    header = Header.model_validate(_header())
    session = FilSession(LessonRequest("x", "exercise"), "interactif")
    session.header = header
    same = "On veut résoudre l'équation donnée."
    raw = {"id": "s1", "kind": "explain", "beats": [{"say": same}, {"say": same}]}
    report = validate_step(raw, header, [])
    out, lines = await g._controls(session, header, report, last=True, played=0)
    assert out.ok and lines


def test_a_schema_missing_at_a_repair_is_a_signal() -> None:
    from app.generation.prompts import situation_error

    header = Header.model_validate(_header())
    step = Step.model_validate(S1)
    assert situation_error(header, [], step, True).startswith("situation_missing")
    assert situation_error(header, [], step, False) == ""  # the repair: let through


# --- the bench: the simulated student errs from the list -----------------------------------


def test_the_simulated_student_takes_its_errors_from_the_list() -> None:
    q = {**COMPUTE, "erreurs": [{"reponse": "-1", "cause": "c"}]}
    assert bc.wrong_answer(q) == "−1"  # the minus sign of the scenario's typography
    method = copy.deepcopy(METHOD)
    assert bc.wrong_answer(method) == "Diviser par 3"
    sentence = {
        "answer": {"type": "expr", "value": "3*x - 6"},
        "solution": [{"do": [{"do": "draw", "el": {"type": "text", "id": "e",
                      "text": "3(x − 2) = 3x − 2 ? Non : le −2 aussi est multiplié"}},
                             {"do": "strike", "ids": ["e"]}]}],
    }  # fmt: skip
    assert "Non" not in bc.wrong_answer(sentence)


def test_nothing_real_is_called() -> None:
    assert asyncio.iscoroutinefunction(FilGenerator._take_up)


async def test_a_second_wrong_answer_takes_up_the_same_prepared_step_again() -> None:
    again = {"reprise": [{"say": "Tu as répondu essayer des valeurs : c'est long et incertain."}]}
    g, session, llm = await _lesson([*_start(), dumps(TAKE_UP), dumps(again)])
    await g.next_step(session, "s1", [])
    await g.next_step(session, "s2", [])
    first = [Event("s2", "reponse", "Diviser par 3", False, "faux")]
    await g.next_step(session, "s2", first)
    second = [*first, Event("s2", "reponse", "Essayer des valeurs", False, "faux")]
    out = await g.next_step(session, "s2", second)
    said = [b["say"] for b in out["step"]["beats"]]
    assert said[-2:] == [b["say"] for b in S3["beats"]]  # the same prepared step, once
    assert sum("Tu as répondu" in s for s in said) == 1 and "essayer" in " ".join(said)
    assert session.discarded == 0
