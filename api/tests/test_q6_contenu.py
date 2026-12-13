"""Q6 (DECISIONS 13/12 5 h and 17 h): content checked by the code (we stay on Haiku).

1. the calculations written recomputed by the restricted evaluator; the expected answer is
   never the struck error;
2. the quantities asked by the statement boxed before « À retenir »; an invented sub-question
   left out of the plan;
3. the collège level (schema, detection, bench);
4. a text written twice under two ids: the 2nd left out by the code;
5. the piece of a gesture found through simple LaTeX and thin spaces;
6. the right choice said before its question (its value, its approach);
7. right first time: nothing written again when the result is already boxed.
No real call: scripted models only.
"""

from __future__ import annotations

import copy
from types import SimpleNamespace

from app.generation import banc_contenu as bc
from app.generation import calculs, controls, structure
from app.generation.fil import FIRST_SAY, Event, _with_result
from app.generation.niveau import stated_level, with_stated_level
from app.scenario.marks import tex_piece
from app.scenario.models import Header, PlanItem, Question, Step
from tests.test_generation import dumps
from tests.test_q5_remediation import S1, S2, S3, _header, _lesson

# --- 1. calculations ---------------------------------------------------------------------------


def test_a_wrong_result_at_the_rounding_shown_is_found() -> None:
    wrong = calculs.wrong_equalities("$P = 220 \\times 0{,}031^2 \\approx 0{,}22$ W")
    assert [(w.calc, w.shown, w.right) for w in wrong] == [("220 * 0.031^2", "0.22", "0.21")]
    assert calculs.wrong_equalities("6,9 × 0,031 ≈ 0,22")[0].right == "0.21"
    assert calculs.wrong_equalities("$10^{-4{,}76} \\approx 1{,}5 \\times 10^{-5}$")
    assert calculs.wrong_equalities("$\\dfrac{1}{3} = 0{,}34$")
    assert calculs.wrong_equalities("$\\sqrt{16} = 5$")
    # a share written as a percentage
    assert calculs.wrong_equalities("$\\dfrac{9}{18} = 50\\ \\%$") == []
    assert calculs.wrong_equalities("$\\dfrac{9}{18} = 40\\,\\%$")[0].right == "50"


def test_right_or_unreadable_calculations_are_never_refused() -> None:
    for text in [
        "$10^{-4{,}76} \\approx 1{,}7 \\times 10^{-5}$",
        "$\\frac{6{,}9}{220} \\approx 0{,}031$ A",
        "$u_1 = 0{,}5 \\times 2 + 3 = 4$",
        "2x + 3 = 7",
        "2a + 3 + 1 = 5",  # a letter takes part
        "f(3 + 1) = 5",  # a function
        "18 000 / 3 = 6 000",
        "v = 100/8 = 12,5 m/s",
        "$x^2 = 4$",
        "$2^{10} = 1\\,024$",
    ]:
        assert calculs.wrong_equalities(text) == [], text


def _calc_step(tex: str) -> dict:
    return {
        "id": "s2",
        "kind": "explain",
        "beats": [
            {
                "say": "On calcule.",
                "do": [{"do": "draw", "el": {"type": "math", "id": "m_p", "tex": tex}}],
            }
        ],
    }


def test_the_code_writes_the_right_number_in_the_same_writing() -> None:
    step = _calc_step("P = 220 \\times 0{,}031^2 \\approx 0{,}22")
    assert "calculation" in calculs.calc_error(step) and "0,21" in calculs.calc_error(step)
    fixed, lines = calculs.corrected(step)
    assert fixed["beats"][0]["do"][0]["el"]["tex"] == "P = 220 \\times 0{,}031^2 \\approx 0{,}21"
    assert lines and "0,21" in lines[0]
    assert calculs.calc_error(fixed) == ""
    assert step["beats"][0]["do"][0]["el"]["tex"].endswith("0{,}22")  # never in place


def test_a_wrong_calculation_is_refused_once_then_corrected_by_the_code() -> None:
    import asyncio

    bad = copy.deepcopy(S2)
    bad["beats"][1] = {
        "say": "Un petit calcul pour fixer les idées.",
        "do": [{"do": "draw", "el": {"type": "math", "id": "m_c", "tex": "3 \\times 4 = 13"}}],
    }

    async def go():
        g, session, _ = await _lesson(
            [
                dumps({"header": _header(), "steps": [S1]}),
                dumps({"step": bad}),
                dumps({"step": bad}),
                dumps({"step": S3}),
            ]
        )
        out = await g.next_step(session, "s1", [])
        return g, out

    g, out = asyncio.run(go())
    tex = [
        a["el"]["tex"]
        for b in out["step"]["beats"]
        for a in b.get("do", [])
        if a.get("el", {}).get("id") == "m_c"
    ]
    assert tex == ["3 \\times 4 = 12"]
    refused = [r for r in g.records if r.step == "s2" and r.outcome != "valide"]
    assert refused and "calculation" in refused[0].error_messages[0]


def test_the_expected_answer_is_never_the_struck_error() -> None:
    step = {
        "id": "s3",
        "question": {
            "ask": "Que vaut x ?",
            "answer": {"type": "number", "value": 1.5},
            "solution": [
                {
                    "say": "Diviser seulement à gauche, c'est faux.",
                    "do": [
                        {"do": "draw", "el": {"type": "text", "id": "t_err", "text": "x = 1,5"}},
                        {"do": "strike", "ids": ["t_err"]},
                    ],
                }
            ],
        },
    }
    assert calculs.answer_struck(step).startswith("answer_struck")
    step["question"]["answer"]["value"] = -5
    assert calculs.answer_struck(step) == ""
    step["question"]["erreurs"] = [{"reponse": "-5", "cause": "x"}]
    assert calculs.answer_struck(step)


# --- 2. quantities asked, sub-questions ------------------------------------------------------


def test_the_quantities_asked_are_read_in_the_statement() -> None:
    assert structure.asked_quantities("Résoudre 3(x − 2) = 5x + 4. Je suis en 4e") == ["x"]
    assert structure.asked_quantities(
        "X suit B(100 ; 0,03). 1) Donner E(X) et V(X). 2) Calculer P(X = 2) puis approcher."
    ) == ["E(X)", "V(X)", "P(X = 2)"]
    assert structure.asked_quantities("Diagonaliser A puis en déduire Aⁿ") == ["Aⁿ"]
    assert structure.asked_quantities("Calculer le pH de la solution") == ["pH"]
    assert structure.asked_quantities("Un sac de 5 kg. Quel est son poids sur la Lune ?") == [
        "poids"
    ]


def _plan(*titles: str) -> list[PlanItem]:
    return [
        PlanItem(id=f"s{k}", title=t, kind="question" if 1 < k < len(titles) else "explain", dur=40)
        for k, t in enumerate(titles, 1)
    ]


def _boxing(sid: str, text: str) -> dict:
    return {
        "id": sid,
        "beats": [
            {
                "say": "On écrit.",
                "do": [
                    {"do": "draw", "el": {"type": "text", "id": f"r_{sid}", "text": text}},
                    {"do": "box", "id": f"r_{sid}"},
                ],
            }
        ],
    }


def test_the_step_before_retenir_needs_every_quantity_boxed() -> None:
    plan = _plan("Situation", "1) E(X)", "2) V(X)", "À retenir")
    statement = "X suit B(100 ; 0,03). 1) Donner E(X). 2) Donner V(X)."
    done = [_boxing("s2", "E(X) = 3")]
    last = _boxing("s3", "rien")
    assert structure.unboxed(plan, statement, [*done, last], last) == ["V(X)"]
    last = _boxing("s3", "$V(X) = 2{,}91$")
    assert structure.unboxed(plan, statement, [*done, last], last) == []
    assert structure.unboxed(plan, statement, [], _boxing("s2", "rien")) == []  # not the end
    assert "V(X)" in structure.unknowns_error("s3", ["V(X)"])
    note = structure.unknowns_note(plan, statement, done, "s3")
    assert "V(X)" in note and "E(X)" not in note
    # a question that asks for it: the student's answer, boxed by the code
    asked = {
        "id": "s3",
        "question": {"ask": "Que vaut $V(X)$ ?", "answer": {"type": "number", "value": 2.91}},
    }
    assert structure.unboxed(plan, statement, [*done, asked], asked) == []


def test_an_invented_sub_question_is_left_out_of_the_plan() -> None:
    header = Header.model_validate(
        {
            **_header(),
            "plan": [
                p.model_dump(exclude_none=True)
                for p in _plan(
                    "Situation",
                    "1) Calculer E(X)",
                    "2) Calculer V(X)",
                    "3) Vérifier par le contraire",
                    "À retenir",
                )
            ],
        }
    )
    out, notes = structure.structured(
        header, "1) Calculer E(X). 2) Calculer V(X).", mode="interactif", mock=False
    )
    assert "3) Vérifier par le contraire" not in [p.title for p in out.plan]
    assert any("retirée" in n for n in notes)


# --- 3. collège ------------------------------------------------------------------------------


def test_the_college_level_exists_and_is_detected() -> None:
    header = Header.model_validate({**_header(), "niveau": "college"})
    assert header.niveau == "college"
    assert stated_level("Résoudre 3(x − 2) = 5x + 4. Je suis en 4e") == "college"
    assert stated_level("exercice de 3ème") == "college"
    assert stated_level("je suis en terminale") == "lycee"
    assert stated_level("la première question") is None
    fixed, line = with_stated_level(header.model_copy(update={"niveau": "lycee"}), "en 5e")
    assert fixed.niveau == "college" and "college" in line
    same, line = with_stated_level(header, "sans classe dite")
    assert same is header and line == ""


def test_the_bench_checks_the_level_found() -> None:
    assert bc.level_check("collège", "college") == "attendu"
    assert bc.level_check("collège", "lycee") == "≠ collège"
    assert bc.level_check("supérieur", "licence") == "attendu"
    assert bc.level_check("autre", "licence") == "–"


# --- 4. duplicates ---------------------------------------------------------------------------


def test_a_text_written_twice_is_left_out_with_its_gestures() -> None:
    earlier = [
        {
            "id": "s1",
            "beats": [
                {
                    "say": "a",
                    "do": [
                        {
                            "do": "draw",
                            "el": {"type": "text", "id": "t_vm", "text": "**Vitesse moyenne**"},
                        }
                    ],
                }
            ],
        }
    ]
    step = {
        "id": "s2",
        "beats": [
            {
                "say": "b",
                "do": [
                    {"do": "draw", "el": {"type": "text", "id": "t_v2", "text": "vitesse moyenne"}},
                    {"do": "circle", "id": "t_v2"},
                    {
                        "do": "draw",
                        "el": {"type": "text", "id": "t_x", "text": "autre chose", "below": "t_v2"},
                    },
                ],
            }
        ],
    }
    out, lines = controls.without_duplicates(step, earlier)
    acts = out["beats"][0]["do"]
    assert [a.get("el", {}).get("id") for a in acts] == ["t_x"]
    assert acts[0]["el"]["below"] == "t_vm"  # placed by the first one
    assert "t_v2" in lines[0]
    # a label of a figure, a cell: never compared
    cell = copy.deepcopy(step)
    cell["beats"][0]["do"][0]["el"]["in"] = "f_tab"
    assert controls.without_duplicates(cell, earlier)[1] == []
    # a result boxed in the step: kept (the final result of a sub-question)
    boxed = copy.deepcopy(step)
    boxed["beats"].append({"say": "c", "do": [{"do": "box", "id": "t_v2"}]})
    assert controls.without_duplicates(boxed, earlier)[1] == []


# --- 5. the piece of a gesture ---------------------------------------------------------------


def test_a_quoted_piece_is_found_through_simple_latex() -> None:
    assert tex_piece(["On mesure $t = 12\\,\\text{s}$ au chrono"], "12 s") == "$t = 12\\,\\text{s}$"
    assert tex_piece(["$0{,}5 \\times 2$"], "0,5 × 2") == "$0{,}5 \\times 2$"
    assert tex_piece(["rien ici"], "12 s") is None


# --- 6. the right choice said before the question ---------------------------------------------


def _method(say: str) -> dict:
    return {
        "id": "s2",
        "beats": [{"say": say}],
        "question": {
            "ask": "On fait quoi ?",
            "choices": [
                "A. Retirer la tension de la LED à celle du générateur",
                "B. Diviser la tension du générateur par R",
                "C. Additionner les tensions",
            ],
            "answer": {"type": "choice", "index": 0},
        },
    }


def test_the_approach_of_the_right_choice_said_before_is_found() -> None:
    found = controls.said_choice_problems(_method("On isole U R en retirant la tension de la LED."))
    assert found and found[0].type == "choice_given" and "approach" in found[0].msg
    assert (
        controls.said_choice_problems(_method("Une LED et une résistance avec le générateur."))
        == []
    )
    listed = (
        "Trois pistes : retirer la tension de la LED, diviser par R, ou additionner les tensions."
    )
    assert controls.said_choice_problems(_method(listed)) == []
    # in the controls of a step (refused once, then signalled: `choice_given`)
    assert any(
        p.type == "choice_given"
        for p in controls.problems(_method("On retire la tension de la LED."))
    )


# --- 7. right first time, already boxed ------------------------------------------------------


def test_right_first_time_never_writes_a_result_already_boxed() -> None:
    question = Question.model_validate(
        {
            "ask": "Que vaut x ?",
            "answer": {"type": "number", "value": -5},
            "hints": ["h"],
            "solution": [{"say": "On trouve -5."}],
        }
    )
    asked = Step.model_validate(
        {
            "id": "s3",
            "kind": "question",
            "beats": [{"say": "On calcule."}],
            "question": question.model_dump(exclude_none=True),
        }
    )
    boxed = Step.model_validate(
        {
            "id": "s2",
            "kind": "explain",
            "beats": [
                {
                    "say": "Résultat.",
                    "do": [
                        {"do": "draw", "el": {"type": "math", "id": "m_x", "tex": "x = -5"}},
                        {"do": "box", "id": "m_x"},
                    ],
                }
            ],
        }
    )
    nxt = Step.model_validate(
        {"id": "s4", "kind": "explain", "beats": [{"say": "On retient."}, {"say": "Fin."}]}
    )
    events = [Event("s3", "reponse", "-5", True, "juste")]
    session = SimpleNamespace(
        steps=[boxed, asked],
        events=events,
        find_step=lambda sid: asked if sid == "s3" else None,
        written={},
    )
    out = _with_result(session, "s3", nxt)
    assert out.beats[0].say == FIRST_SAY and not out.beats[0].do
    session.steps = [asked]  # nothing boxed: the result written as before
    out = _with_result(session, "s3", nxt)
    assert out.beats[0].do
