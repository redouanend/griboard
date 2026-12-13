"""Q4 (DECISIONS 12/12 22 h, bench Q3 of 12/12 21 h 46): the structure imposed by the plan and
checked by the code, the questions that diagnose, the next step adapted to the answer, and the
simulated student who errs of the content bench. No real call: simulated models only.
"""

from __future__ import annotations

import asyncio
from types import SimpleNamespace

from app.generation import banc_contenu as bc
from app.generation import controls, montrer, structure
from app.generation.fil import Event, matters
from app.generation.prompts import (
    FIL_COMPUTE_STEP,
    FIL_METHOD_STEP,
    LessonRequest,
    adapt_note,
    situation_error,
)
from app.generation.questions import question_error, question_problems
from app.scenario.models import Header, PlanItem, Question, Step

EXO = (
    "Seconde. On dissout 2,0 g de CuSO4 dans 250 mL. 1) Calculer la quantité de matière. "
    "2) Calculer la concentration. 3) Quel volume prélever ?"
)


def plan(*titles: str, genre: dict[int, str] | None = None) -> list[PlanItem]:
    genre = genre or {}
    return [
        PlanItem.model_validate(
            {"id": f"s{k}", "title": t, "kind": "question", "dur": 40}
            | ({"genre": genre[k]} if k in genre else {})
        )
        for k, t in enumerate(titles, start=1)
    ]


def header(mode: str, items: list[PlanItem], niveau: str | None = None) -> Header:
    data = {
        "version": 1,
        "lang": "fr",
        "layout": "cahier",
        "title": "Leçon",
        "mode": mode,
        "plan": [p.model_dump(exclude_none=True) for p in items],
    }
    if niveau:
        data["niveau"] = niveau
    return Header.model_validate(data)


def q(**kw) -> Question:
    base = {"ask": "Combien ?", "hints": ["Relis."], "solution": [{"say": "Voilà."}]}
    return Question.model_validate(base | kw)


# --- the plan --------------------------------------------------------------------------------


def test_plan_items_read_genre_and_object_and_never_fail() -> None:
    item = PlanItem.model_validate(
        {
            "id": "s2",
            "title": "a",
            "kind": "question",
            "dur": 30,
            "genre": "Méthode",
            "objet": "reprend: balance",
        }  # fmt: skip
    )
    assert (item.genre, item.objet) == ("methode", "reprend:balance")
    bad = PlanItem.model_validate(
        {"id": "s2", "title": "a", "kind": "question", "dur": 30, "genre": "x", "objet": "1"}
    )
    assert (bad.genre, bad.objet) == (None, None)


def test_an_exercise_gets_its_method_question_and_its_missing_sub_questions() -> None:
    h = header("exercise", plan("Le problème", "1) Quantité", "2) Concentration", "À retenir"))
    out, notes = structure.structured(h, EXO, mode="interactif", mock=False)
    titles = [p.title for p in out.plan]
    assert titles[1] == "1) À ton avis, on fait quoi ?"
    assert out.plan[1].genre == "methode"
    assert any(t.startswith("3) Quel volume") for t in titles)
    assert titles[-1] == "À retenir"
    assert len(notes) == 2
    assert len({p.id for p in out.plan}) == len(out.plan)


def test_a_declared_method_is_followed_by_the_students_calculation() -> None:
    items = plan("Énoncé", "1) Méthode", "2) Concentration", "À retenir", genre={2: "methode"})
    h = header("exercise", items)
    out, notes = structure.structured(h, "1) a 2) b", mode="interactif", mock=False)
    titles = [p.title for p in out.plan]
    assert titles[2] == "1) À toi le calcul" and out.plan[2].genre == "calcul"
    assert sum(p.genre == "methode" for p in out.plan) == 1


def test_a_notion_has_three_questions_four_in_higher_education() -> None:
    items = plan("Intro", "Un exemple", "La règle", "À retenir")
    out, _ = structure.structured(header("notion", items), "", mode="interactif", mock=False)
    assert len(structure._askable(out.plan, True)) == 3
    assert out.plan[2].title.startswith("À toi : Un exemple")  # right after the example
    sup, _ = structure.structured(
        header("notion", items, "licence"), "", mode="interactif", mock=False
    )
    assert len(structure._askable(sup.plan, True)) == 4
    assert sup.plan[-1].title == "À retenir"


def test_the_listening_mode_and_the_mock_exam_keep_their_plan() -> None:
    h = header("exercise", plan("Énoncé", "1) a", "À retenir"))
    assert structure.structured(h, EXO, mode="expose", mock=False) == (h, [])
    assert structure.structured(h, EXO, mode="interactif", mock=True) == (h, [])


# --- the questions ---------------------------------------------------------------------------


def test_genre_rules_rewritten_without_contradiction() -> None:
    calcul = q(answer={"type": "number", "value": 4}, genre="calcul")
    assert question_problems(calcul, "calcul") == []  # two `calcul` in a row
    choice = {"type": "choice", "index": 0}
    qcm = q(answer=choice, choices=["un a", "un b", "un c"], genre="qcm")
    assert any("never two `qcm`" in e for e in question_problems(qcm, "qcm"))
    guess = q(answer={"type": "number", "value": 4}, genre="predire")
    assert any("is a `calcul`" in e for e in question_problems(guess, None))
    short = q(answer=choice, choices=["isoler x", "développer"], genre="methode")
    assert any("3 approaches" in e for e in question_problems(short, None))


def test_a_step_declared_method_needs_a_method_question() -> None:
    items = plan("Énoncé", "1) On fait quoi ?", "À retenir", genre={2: "methode"})
    step = Step.model_validate(
        {
            "id": "s2",
            "kind": "question",
            "beats": [{"say": "Regarde l'équation."}],
            "question": q(answer={"type": "number", "value": 4}, genre="calcul").model_dump(
                exclude_none=True
            ),
        }
    )
    assert "question of method" in question_error(items, [], step)


# --- the controls ----------------------------------------------------------------------------


def _step(beats: list[dict], answer: dict, solution: list[dict] | None = None) -> dict:
    return {
        "id": "s3",
        "kind": "question",
        "beats": beats,
        "question": {
            "ask": "Combien vaut $U_R$ ?",
            "answer": answer,
            "hints": ["h"],
            "solution": solution or [{"say": "Voilà."}],
        },
    }


def _text(el_id: str, text: str) -> dict:
    return {"do": "draw", "el": {"type": "text", "id": el_id, "text": text}}


def test_an_answer_one_operation_away_is_refused() -> None:
    step = _step(
        [
            {
                "say": "Les tensions.",
                "do": [_text("ug", "U_G = 9,0 V"), _text("ul", "U_LED = 2,1 V")],
            }
        ],
        {"type": "number", "value": 6.9, "unit": "V", "tol": 0.1},
    )
    found = controls.one_op_problems(step)
    assert found and found[0].type == "one_op" and "9 − 2,1" in found[0].msg
    alone = _step(
        [{"say": "x", "do": [_text("ug", "U_G = 9,0 V")]}], {"type": "number", "value": 6.9}
    )
    assert controls.one_op_problems(alone) == []


def test_a_bare_value_written_before_its_question_is_refused() -> None:
    step = _step(
        [{"say": "Sur le schéma.", "do": [_text("lab", "6,9 V")]}],
        {"type": "number", "value": 6.9, "unit": "V"},
    )
    assert [p.type for p in controls.problems(step)] == ["given"]


def test_strike_only_on_an_error_written_in_the_same_step() -> None:
    struck = {"do": "strike", "ids": ["old"]}
    step = _step([{"say": "On continue.", "do": [struck]}], {"type": "number", "value": 3})
    assert controls.strike_problems(step) == []  # the earlier steps unknown: not judged
    found = controls.strike_problems(step, earlier={"old": "La pente vaut 2."})
    assert found and found[0].ids == ("old",)
    guess = {"old": "La vitesse reste la même ?"}  # a guess written earlier may be struck
    assert controls.strike_problems(step, earlier=guess) == []
    assert controls.without_strikes(step, found)["beats"][0]["do"] == []
    ok = _step(
        [{"say": "On pourrait penser…", "do": [_text("err", "On pourrait penser 5")]}],
        {"type": "number", "value": 3},
        [{"say": "Non.", "do": [{"do": "strike", "ids": ["err"]}]}],
    )
    assert controls.strike_problems(ok) == []


def test_two_beats_that_say_the_same_are_refused_then_cut() -> None:
    step = _step(
        [{"say": "On pose le problème."}, {"say": "Voici x."}, {"say": "On pose le problème."}],
        {"type": "number", "value": 3},
    )
    found = controls.repeat_problems(step)
    assert found and found[0].beat == "beats[2]"
    cut = controls.cut(step, found)
    assert cut is not None and len(cut[0]["beats"]) == 2


# --- the final result, the situation, the object --------------------------------------------


def test_the_last_step_of_a_sub_question_boxes_its_result() -> None:
    items = plan("Énoncé", "1) Quantité", "2) Concentration", "À retenir")
    assert structure.final_steps(items, EXO) == {"s2": "1", "s3": "2"}
    step = _step([{"say": "Le calcul.", "do": [_text("res", "n = 0,0125 mol")]}], {})
    step["id"] = "s2"
    del step["question"]
    assert "final_result" in structure.result_error(items, EXO, step)
    boxed = structure.boxed_result(step)
    assert boxed["beats"][0]["do"][-1] == {"do": "box", "id": "res"}
    assert structure.result_error(items, EXO, boxed) == ""
    code = "NSI : 1) écrire en Python une fonction maximum(liste) 2) compter"
    assert "return" in structure.result_error(items, code, boxed)


def test_an_exercise_draws_its_situation_at_step_1() -> None:
    h = header("exercise", plan("Énoncé", "1) a", "À retenir"))
    step = Step.model_validate({"id": "s1", "kind": "explain", "beats": [{"say": "On lit."}]})
    assert "situation_missing" in situation_error(h, [], step, strict=True)
    assert situation_error(h, [], step, strict=False) == ""


def test_the_running_image_is_taken_up_by_two_steps() -> None:
    items = plan("Intro", "Exemple", "Règle", "Cas", "Encore", "À retenir")
    items[0] = items[0].model_copy(update={"objet": "nouveau:balance"})
    found = structure.objets(items, [])
    assert [k for k, v in found.items() if v == "reprend:balance"] == ["s2", "s3"]
    assert "nouveau dessin" in structure.objet_note(found["s2"])
    flat = {
        "id": "s2",
        "kind": "explain",
        "beats": [{"say": "x", "do": [{"do": "circle", "id": "balance"}]}],
    }
    assert "no new drawing" in structure.objet_warning("reprend:balance", flat)
    drawn = {
        "id": "s2",
        "kind": "explain",
        "beats": [{"say": "x", "do": [{"do": "draw", "el": {"type": "text", "id": "w", "text": "1",
                                                           "in": "balance"}}]}],
    }  # fmt: skip
    assert structure.objet_warning("reprend:balance", drawn) == ""


def test_a_mark_on_what_the_beat_just_wrote_is_signalled() -> None:
    step = {
        "id": "s2",
        "beats": [{"say": "x", "do": [_text("a", "A"), {"do": "circle", "id": "a"}]}],
    }
    assert any(w.startswith("geste_meme_temps") for w in montrer.step_warnings(step))


# --- the next step adapted to the answer -----------------------------------------------------


def test_any_wrong_answer_rewrites_the_prepared_step() -> None:
    first_try = [Event("s2", "reponse", "5", False), Event("s2", "indice")]
    assert matters(first_try) == ("s2:faux:5",)
    assert matters([Event("s2", "reponse", "4", True)]) == ()


def _session(events: list[Event]) -> SimpleNamespace:
    items = plan("Énoncé", "1) On fait quoi ?", "1) Le calcul", "À retenir", genre={2: "methode"})
    asked = Step.model_validate(
        {
            "id": "s2",
            "kind": "question",
            "beats": [{"say": "x"}],
            "question": q(
                answer={"type": "choice", "index": 0},
                choices=["isoler x", "développer", "essayer"],
                genre="methode",
            ).model_dump(exclude_none=True),
        }
    )
    return SimpleNamespace(
        header=header("exercise", items),
        steps=[asked],
        events=events,
        mode="interactif",
        request=LessonRequest("1) a 2) b", "exercise"),
    )


def test_the_gap_is_named_with_the_students_words_and_the_right_answer() -> None:
    wrong = [Event("s2", "reponse", "développer", False), Event("s2", "indice"),
             Event("s2", "reponse", "isoler x", True)]  # fmt: skip
    note = adapt_note(_session(wrong), "s2", "s3")
    assert FIL_COMPUTE_STEP in note
    # Q5: the error recognised by the code (a distractor), the right answer, the take-up
    assert '"développer"' in note and "« isoler x »" in note and "erreur prévue" in note
    assert "Tout à l'heure" in note and "en entier" in note
    quick = adapt_note(_session([Event("s2", "reponse", "isoler x", True)]), "s2", "s3")
    assert "**acquis**" in quick
    method = adapt_note(_session([]), "s1", "s2")
    assert FIL_METHOD_STEP in method


# --- the bench: the simulated student who errs -----------------------------------------------


def test_the_wrong_answer_comes_from_the_lesson_itself() -> None:
    choice = {"answer": {"type": "choice", "index": 1}, "choices": ["a", "b", "c"]}
    assert bc.wrong_answer(choice) == "a"
    number = {
        "answer": {"type": "number", "value": 6.9},
        "solution": [
            {"do": [_text("err", "On pourrait penser 11,1 V"), {"do": "strike", "ids": ["err"]}]}
        ],
    }
    assert bc.wrong_answer(number) == "11,1"
    assert bc.wrong_answer({"answer": {"type": "number", "value": 3}}) == "-3"


def test_the_eight_lessons_of_the_erring_student() -> None:
    ids = bc.error_ids()
    known = {s.id for s in bc.read_statements()}
    assert len(ids) == 8 and set(ids) <= known
    assert {i.split("-")[0] for i in ids} >= {"maths", "physique", "chimie", "svt", "info", "inge"}


def test_the_erring_student_shows_the_rewritten_step(tmp_path) -> None:
    from app.scenario.cli import _llm_for

    statements = bc.chosen(bc.read_statements(), "maths-college")[:1]
    asyncio.run(bc.run(statements, tmp_path, _llm_for(True), say=lambda _: None,
                       student="erreurs"))  # fmt: skip
    text = (tmp_path / "maths-college.md").read_text(encoding="utf-8")
    assert "**Statut** : valide" in text
    assert "**Élève simulé (erreur)**" in text and "**reprise ajoutée en tête**" in text
    assert "(methode)" in text  # the question of method of the plan
