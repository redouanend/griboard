"""Q3 (DECISIONS 12/12 20 h 30, bench of 12/12): « montrer au lieu de dire ».

The prompt of the lessons au fil (told once with the start, one line with each step), the
controls of the code (the value of a question given before it, a calculation as an MCQ, no
more count of figures, the use of the board signalled), the echo of a right answer, the
sentences left after an element left out, an unreadable JSON shown where it breaks, and the
`--dossier` of the content bench. No real call: scripted or simulated models only.
"""

from __future__ import annotations

import json

import pytest

from app.generation import controls, montrer
from app.generation.fil import FilGenerator, FilSession, json_context, result_element
from app.generation.prompts import (
    FIL_QUESTION_AGAIN,
    FIL_QUESTION_RULE,
    FIL_SHOW,
    FIL_SHOW_AGAIN,
    FIL_START,
    LessonRequest,
    fil_next_message,
    fil_start_message,
    system_prompt,
)
from app.generation.questions import (
    FIL_QUESTIONS_PLAN,
    numeric_choices,
    question_problems,
    with_questions,
)
from app.providers.simulated import ScriptedLLM
from app.scenario import prompt as base
from app.scenario.drop import WITHOUT_FIGURE, trim_says
from app.scenario.models import PlanItem, Question
from tests.test_generation import HAIKU, SONNET, dumps, limited

# --- 1. the prompt: told once, compact, outside the base prompt -------------------------------


def test_the_decisions_of_20h30_are_in_the_prompt_au_fil() -> None:
    for words in (
        "Image fil rouge",
        "objet visuel central",
        "**pendant** que la voix en parle",
        "l'étape 1 dessine la situation",
        "jamais entourer ce qu'on vient d'écrire",
        "`box` par étape au plus",
        "une opération par ligne",
        "la **méthode a un nom**",
        "3 à 5 étapes de méthode réutilisables",
        "barrée (`strike`) et réfutée par une vraie raison",
        "jamais un « parce que » inventé",
        "Chiffres significatifs",
        "Attendus par niveau",
        "jamais un mot vu au lycée",
        "rien pour remplir",
    ):
        assert words in FIL_SHOW, words
    # images expected by subject (NOTES-B, motif 0)
    for image in ("Fourier", "tri fusion", "SQL", "méiose", "potentiel d'action", "balance"):
        assert image in FIL_SHOW
    for words in (
        "Jamais la réponse avant la question",
        "jamais la seule dernière opération",
        "Supérieur : plus d'une opération",
        "Un calcul n'est jamais un QCM",
        "vraies erreurs fréquentes du niveau",
    ):
        assert words in FIL_QUESTION_RULE, words
    assert "au plus tard à l'étape 2" in FIL_QUESTIONS_PLAN and "pas qui" in FIL_QUESTIONS_PLAN
    # the refusals seen most, told once with an example
    for words in ('"at": {"near"', "sans `**` ni `$…$`", "sans `_`", "3 boîtes au plus"):
        assert words in FIL_START.format(mode="", plan_court=4, plan_moyen=5, plan_long=7)
    assert "chaque sous-question de l'énoncé, numérotée comme lui" in FIL_START


def test_told_once_with_the_start_then_one_line_with_each_step() -> None:
    start = fil_start_message(LessonRequest("Résoudre 3x + 5 = 20.", "exercise"), "interactif")
    assert FIL_SHOW in start and FIL_QUESTION_RULE in start
    assert FIL_SHOW not in system_prompt()  # never in the base prompt (at its limit)
    assert len(FIL_SHOW_AGAIN) < 300 and len(FIL_QUESTION_AGAIN) < 300


def test_the_base_prompt_follows_and_stays_under_its_limit() -> None:
    text = base.PROMPT_FILE.read_text(encoding="utf-8")
    assert "too_few_figures" not in text and "Au moins 2 figures" not in text
    assert "**Une image fil rouge**" in text and "pas qui résiste" in text
    assert "jamais ce que tu viens d'écrire" in text and "(l'étape 1 : 2 à 4)" in text
    assert "la méthode en 3 à 5 étapes réutilisables" in text
    assert base.prompt_sizes(text)["tokens_without_examples"] < 11950


async def test_next_messages_carry_the_short_lines_only() -> None:
    llm = ScriptedLLM(replies=[dumps({"header": _header("exercise"), "steps": [_s1()]})])
    g = FilGenerator(HAIKU, llm_for=lambda s: limited(llm), system="SYSTEM")
    session = FilSession(LessonRequest("Résoudre 3x + 5 = 20.", "exercise"), "interactif")
    _ = [e async for e in g.start(session)]
    first = fil_next_message(session, "s1", "s2")  # the first question: the rule in full
    assert FIL_SHOW_AGAIN in first and FIL_SHOW not in first and FIL_QUESTION_RULE in first
    session.steps.append(session.steps[0].model_copy(update={"id": "s2"}))
    asked = Question.model_validate(_number_q("Combien vaut $x$ ?", 5))
    session.steps[-1] = session.steps[-1].model_copy(update={"kind": "question", "question": asked})
    later = fil_next_message(session, "s2", "s3")
    assert FIL_QUESTION_AGAIN in later and FIL_QUESTION_RULE not in later


# --- 2. questions: after an example in a notion, never a calculation as an MCQ -------------------


def _plan(*titles: str) -> list[PlanItem]:
    return [PlanItem(id=f"s{k}", title=t, kind="explain", dur=40) for k, t in enumerate(titles, 1)]


def test_a_notion_asks_nothing_before_its_example() -> None:
    # Q12 (essai du 15/12, point 12): a short plan (schema and example together) asks at step 2
    plan = _plan("Sujet", "Un exemple", "La règle", "Le piège", "À retenir")
    assert [p.kind for p in with_questions(plan, set(), example_first=True)][:3] == [
        "explain",
        "question",
        "question",
    ]
    assert with_questions(plan, set())[1].kind == "question"  # an exercise: from step 2


def test_a_calculation_is_never_an_mcq() -> None:
    assert numeric_choices(["2 m/s", "4 m/s", "8 m/s"])
    assert numeric_choices(["A. 0,5", "B. 1,5", "C. 2"])
    assert not numeric_choices(["Le bagging", "Le boosting", "La forêt"])
    assert not numeric_choices(["Plus vite", "Moins vite"])
    q = Question.model_validate(
        {
            "ask": "Que vaut v ?",
            "answer": {"type": "choice", "index": 1},
            "choices": ["2 m/s", "4 m/s", "8 m/s"],
            "hints": ["v = d / t"],
            "solution": [{"say": "On divise."}],
            "genre": "qcm",
        }
    )
    assert any("never an MCQ" in e for e in question_problems(q, None))


# --- 3. the value of a question given before it -----------------------------------------------


def _number_q(ask: str, value: float, tol: float = 0) -> dict:
    return {
        "ask": ask,
        "answer": {"type": "number", "value": value, "tol": tol},
        "hints": ["Regarde la ligne."],
        "solution": [{"say": "On calcule."}],
        "genre": "calcul",
    }


def _qstep(written: list[dict], ask: str, value: float, say: str = "On remplace.") -> dict:
    acts = [{"do": "draw", "el": el} for el in written]
    return {
        "id": "s2",
        "kind": "question",
        "beats": [{"say": say, "do": acts}],
        "question": _number_q(ask, value),
    }


def test_the_last_operation_left_on_the_board_is_refused_then_cut() -> None:
    # maths-lycee-exo of 12/12: u_1 = 0,5 × 2 + 3 written, then « Quelle est la valeur de u_1 ? »
    formula = {
        "type": "math",
        "id": "fu1",
        "tex": "u_1 = 0{,}5 \\times u_0 + 3 = 0{,}5 \\times 2 + 3",
    }
    step = _qstep([formula], "Quelle est la valeur de $u_1$ ?", 4)
    found = controls.problems(step)
    assert [p.type for p in found] == ["given"] and "one operation away" in found[0].msg
    cut = controls.cut(step, found)
    assert cut is not None and cut[2] == {"fu1"}  # a formula goes whole, never cut in half


_U1 = {"type": "text", "id": "t1", "text": "Donc $u_1 = 4$."}


@pytest.mark.parametrize(
    ("written", "ask", "value", "say", "given"),
    [
        ([_U1], "Que vaut $u_1$ ?", 4, "", True),
        ([{"type": "math", "id": "m1", "tex": "\\frac{12}{4}"}], "Que vaut $x$ ?", 3, "", True),
        # another symbol: never an alert (P3's false alert « f(2) = 4 » before « f(−2) »)
        ([{"type": "text", "id": "t1", "text": "$f(2) = 4$"}], "Que vaut $f(-2)$ ?", 4, "", False),
        # the premises only (the rule, the data): searched by the student
        ([{"type": "math", "id": "m1", "tex": "u_{n+1} = 0{,}5\\,u_n + 3"}], "Que vaut $u_1$ ?", 4,
         "", False),
        ([], "Quelle est la résistance $R$ ?", 230, "La résistance vaut donc 230 ohms.", True),
        ([], "Que vaut $f(-2)$ ?", 4, "On sait que f(2) = 4.", False),
    ],
)  # fmt: skip
def test_a_value_stated_before_its_question(written, ask, value, say, given) -> None:
    step = _qstep(written, ask, value, say or "On regarde.")
    assert bool(controls.value_problems(step)) is given


# no false alert on the scenarios of the repository: `test_p3_controles` runs `problems`
# (the value check included) on every recorded step


# --- 4. figures: no count, the good use signalled -----------------------------------------------


def _header(mode: str = "exercise", n: int = 5) -> dict:
    plan = [{"id": f"s{k}", "title": f"{k}) Partie", "kind": "explain", "dur": 40} for k in
            range(1, n + 1)]  # fmt: skip
    return {"version": 1, "lang": "fr", "layout": "cahier", "title": "T", "mode": mode,
            "length": "moyen", "plan": plan}  # fmt: skip


def _s1(drawn: bool = False) -> dict:
    say = "On regarde ensemble ce qui est écrit au tableau pour comprendre la suite."
    acts = [{"do": "draw", "el": {"type": "text", "id": "t_s1", "text": "Données : 3x + 5 = 20"}}]
    if drawn:
        acts.append({"do": "draw", "el": _figure("fs")})
    return {"id": "s1", "kind": "explain", "beats": [{"say": say, "do": acts}, {"say": say}]}


def _figure(fid: str) -> dict:
    circle = {"type": "circle", "id": f"{fid}c", "cx": 100, "cy": 100, "r": 40}
    return {"type": "figure", "id": fid, "w": 300, "h": 220, "items": [circle]}


def test_the_use_of_the_board_is_signalled_never_refused() -> None:
    steps = [_s1()]
    say = "On continue."
    for k in range(2, 6):
        text = {"type": "text", "id": f"t{k}", "text": f"Ligne {k}"}
        acts = [{"do": "draw", "el": text}, {"do": "circle", "id": f"t{k}"}]
        acts += [{"do": "box", "id": f"t{k}"}] * 2
        steps.append({"id": f"s{k}", "kind": "explain", "beats": [{"say": say, "do": acts}]})
    found = " | ".join(montrer.usage_warnings(_header(), steps, "1) Calculer x. 2) Vérifier."))
    assert "situation: the exercise draws nothing at step 1" in found
    assert "fil_rouge" in found and "geste" in found and "box: more than one box" in found
    assert "sous_questions" not in found  # « 1) Partie », « 2) Partie » name them
    # a running image: the figure of step 1 drawn into in two later steps
    steps[0] = _s1(drawn=True)
    for k in (2, 3):
        steps[k - 1]["beats"][0]["do"].append(
            {"do": "draw", "el": {"type": "point", "id": f"p{k}", "x": 50, "y": 50, "in": "fs"}}
        )
    found = " | ".join(montrer.usage_warnings(_header(), steps))
    assert "fil_rouge" not in found and "situation" not in found
    assert montrer.subquestions("1) Calculer u_1. 2) Montrer que v est géométrique.") == ["1", "2"]
    assert any("geste" in w for w in montrer.step_warnings(steps[1]))


def test_an_answer_on_the_board_in_an_earlier_step_is_signalled() -> None:
    s1 = _s1()
    s1["beats"][0]["do"].append(
        {"do": "draw", "el": {"type": "text", "id": "tres", "text": "Donc $x = 5$."}}
    )
    s2 = {"id": "s2", "kind": "question", "beats": [{"say": "À toi.", "do": []}],
          "question": _number_q("Que vaut $x$ ?", 5)}  # fmt: skip
    assert any("reponse_avant" in w for w in montrer.usage_warnings(_header(), [s1, s2]))


# --- 5. the echo of a right answer --------------------------------------------------------------


def _solution(*els: dict, acts: tuple = ()) -> list[dict]:
    return [{"say": "On corrige.", "do": [*({"do": "draw", "el": e} for e in els), *acts]}]


def test_the_echo_never_writes_the_error_and_rounds_as_asked() -> None:
    error = {"type": "text", "id": "terr", "text": "Erreur fréquente : 1/RC = 1 592"}
    good = {
        "type": "math",
        "id": "mres",
        "tex": "f_c = \\frac{1}{2\\pi RC} \\approx 1\\,592\\ \\text{Hz}",
    }
    q = Question.model_validate(
        _number_q("Calcule $f_c$, arrondie à l'unité.", 1591.5, 0.5)
        | {"solution": _solution(error, good, acts=({"do": "strike", "ids": ["terr"]},))}
    )
    assert result_element(q, "res_s3") == {"id": "res_s3", "type": "math", "tex": good["tex"]}
    # nothing to reuse: the value rounded as asked, the unit by hand, the symbol of the question
    q = Question.model_validate(
        _number_q("Calcule $f_c$, arrondie à l'unité.", 1591.5, 0.5)
        | {
            "answer": {"type": "number", "value": 1591.5, "tol": 0.5, "unit": "Hz"},
            "solution": _solution(error),
        }  # fmt: skip
    )
    assert result_element(q, "r")["text"] == "**Résultat :** $f_c = 1\\,592$ Hz"
    q = Question.model_validate(
        _number_q("Que vaut l'accélération ?", 5)
        | {"answer": {"type": "number", "value": 5, "unit": "m/s^2"}}
    )
    assert result_element(q, "r")["text"] == "**Résultat :** 5 m/s²"


# --- 6. what the code leaves out takes its sentences along -------------------------------------


def test_a_label_left_out_takes_the_sentence_that_names_it() -> None:
    # info-sup-sql s7 of 12/12: « 4. HAVING : sur les groupes » left out; Q11: a text left out
    # alone never cuts what is said (Q8 judges it); with a drawing, the sentence still goes
    label = {"type": "text", "id": "c4", "text": "4. HAVING : sur les groupes"}
    say = "WHERE agit sur chaque ligne. HAVING agit sur les groupes, car il voit leur compte."
    step = {"id": "s7", "kind": "explain", "beats": [{"say": say, "do": []}]}
    assert trim_says(step, {"c4": label}, []) == []
    assert step["beats"][0]["say"] == say
    box = {"type": "rect", "id": "b4"}
    cut = trim_says(step, {"c4": label, "b4": box}, [])
    assert cut == ["HAVING agit sur les groupes, car il voit leur compte."]
    assert step["beats"][0]["say"] == "WHERE agit sur chaque ligne."


def test_a_beat_about_a_figure_gone_goes_never_sans_dessin() -> None:
    fig = _figure("fp")
    step = {"id": "s6", "kind": "explain", "beats": [
        {"say": "On compte les cas.", "do": [{"do": "draw", "el": {"type": "text", "id": "t",
                                                                    "text": "Cas"}}]},
        {"say": "Regarde la figure.", "do": [{"do": "point", "id": "t"}]}]}  # fmt: skip
    trim_says(step, {"fp": fig}, [1])
    assert len(step["beats"]) == 1 and WITHOUT_FIGURE not in json.dumps(step)
    assert step["beats"][0]["do"][-1] == {"do": "point", "id": "t"}  # its actions kept


# --- 7. an unreadable JSON: shown where it breaks, written again the second time ---------------


def test_the_place_of_a_json_error_is_shown() -> None:
    text = '{"step": {"id": "s2", "beats": [{"say": "Un" "do": []}]}}'
    found = json_context(text)
    assert "around char" in found and "⟦ici⟧" in found and '"Un" ⟦ici⟧"do"' in found
    assert json_context('{"ok": 1}') == ""


async def test_the_same_unreadable_json_twice_is_written_again_from_the_request() -> None:
    bad = '{"step": {"id": "s2", "kind": : "explain"}}'  # beyond the JSON repairs
    good = {"id": "s2", "kind": "explain", "beats": [{"say": "On continue avec la suite du "
            f"calcul, ligne par ligne, au tableau ({k})."} for k in range(3)]}  # fmt: skip
    replies = [
        dumps({"header": _header("notion"), "steps": [_s1()]}),
        bad,
        bad,
        dumps({"step": good}),
    ]
    llm = ScriptedLLM(replies=replies)
    g = FilGenerator(HAIKU, SONNET, llm_for=lambda s: limited(llm), system="SYSTEM", max_repairs=3)
    session = FilSession(LessonRequest("La dérivée.", "notion"), "expose")
    _ = [e async for e in g.start(session)]
    out = await g.next_step(session, "s1", [])
    assert out["type"] == "step" and out["step"]["id"] == "s2"
    first, second, third = (r.messages for r in llm.requests[1:4])
    # R45: asked again from the request at the first unreadable answer already (the place of
    # the error is shown when a mend is asked: tests/test_r45_restes.py)
    assert [m.content for m in second] == [m.content for m in first]
    # R47: unreadable again: the fallback model, from the request (never mended again)
    assert not any(bad in m.content for m in third)


# --- 8. the content bench: --dossier ------------------------------------------------------------


def test_the_folder_of_a_run_is_a_name_under_the_bench(tmp_path, monkeypatch) -> None:
    from app.generation import banc_contenu as bc
    from app.scenario import cli

    assert bc.folder("q3-2026-12-13") == bc.OUT_ROOT / "q3-2026-12-13"
    for bad in ("../x", "a/b", "", ".cache"):
        with pytest.raises(ValueError):
            bc.folder(bad)
    assert cli.main(["contenu", "--dossier", "../x"]) == 1
    seen = {}

    async def fake_run(statements, out, llm_for, **kw):
        seen["out"] = out
        return True

    monkeypatch.setattr(bc, "run", fake_run)
    assert cli.main(["contenu", "--dossier", "q3-essai", "--seulement", "maths-college"]) == 0
    assert seen["out"] == bc.OUT_ROOT / "q3-essai"
