"""Q12 (essai de Claude du 15/12, point 12: « La circulation du sang (5e) », « Je participe »,
no question in 4 steps): in a notion, the first question at step 2 at the latest, then one
every 2 steps at least; the plan refused once, then the stops put by the code. « J'écoute »
and the exercises unchanged. No real call."""

from __future__ import annotations

import asyncio
import copy
import json

from app.generation import questions
from app.generation.fil import FilGenerator, FilSession
from app.generation.prompts import LessonRequest
from app.generation.questions import (
    FIL_QUESTIONS_PLAN,
    FIRST_GENRE,
    stops_error,
    with_questions,
    with_stops,
)
from app.scenario.models import PlanItem
from app.scenario.prompt import EXAMPLES_DIR
from tests.test_generation import HAIKU, ScriptedLLM, dumps, limited

RESERVOIR = json.loads((EXAMPLES_DIR / "reservoir.json").read_text(encoding="utf-8"))
NOTION = LessonRequest("La circulation du sang (5e)", "notion")
EXERCISE = LessonRequest("Une cuve se remplit : vitesse du niveau.", "exercise")
# the plan of the trial (7 steps): bases, schema, example, then deeper, « À retenir »
TRIAL = (
    "Le sang et son rôle",
    "La double circulation",
    "Le trajet d'un globule rouge",
    "Le cœur, une double pompe",
    "Les vaisseaux",
    "Quand le cœur s'emballe",
    "À retenir",
)
# a plan whose « À retenir » in the middle leaves steps 1 to 3 without a question
NO_STOP = (
    "Le sang et son rôle",
    "À retenir : le sang transporte",
    "Le trajet d'un globule rouge",
    "Le cœur, une double pompe",
    "Les vaisseaux",
    "À retenir",
)


def _plan(*titles: str, kind: str = "explain") -> list[PlanItem]:
    return [PlanItem(id=f"s{k}", title=t, kind=kind, dur=40) for k, t in enumerate(titles, 1)]


def _kinds(plan: list[PlanItem]) -> list[str]:
    return [p.kind for p in plan]


# --- 1. the cause: the plan of the notion asked only from step 4 --------------------------------


def test_the_trial_plan_asks_at_step_2_and_every_2_steps() -> None:
    asked = with_questions(_plan(*TRIAL), set(), example_first=True)
    # before Q12: explain × 3 (bases, schema, example), the first question at step 4
    assert _kinds(asked) == ["explain", "question", "explain", "question", "question",
                             "question", "explain"]  # fmt: skip
    assert stops_error(asked) == ""
    # a short plan (schema and example together in step 2): step 2 asks too
    short = with_questions(_plan("Bases", "Schéma et exemple", "Le piège", "À retenir"), set(),
                           example_first=True)  # fmt: skip
    assert _kinds(short) == ["explain", "question", "question", "explain"]
    assert stops_error(short) == ""


# --- 2. the rule, deterministic on the plan -----------------------------------------------------


def test_a_plan_without_stops_is_refused_with_the_steps_at_fault() -> None:
    err = stops_error(_plan(*TRIAL))  # every step explains
    assert err.startswith("stops_missing")
    assert "`s2`" in err and "`s3`" in err and "`s1`" not in err and "`s7`" not in err
    assert "predict, choose, complete a box" in err
    # the first question at step 3 is too late, even with every step after it asking
    late = _plan(*TRIAL)
    late = [p.model_copy(update={"kind": "question"}) if k >= 2 and k < 6 else p
            for k, p in enumerate(late)]  # fmt: skip
    assert "`s2`" in stops_error(late) and "`s4`" not in stops_error(late)
    # one question every 2 steps is enough; « À retenir » and the last step are not counted
    every_2 = _plan(*TRIAL)
    every_2 = [p.model_copy(update={"kind": "question"}) if k in (1, 3, 5) else p
               for k, p in enumerate(every_2)]  # fmt: skip
    assert stops_error(every_2) == ""
    closing = _plan("Bases", "Schéma", "Exemple", "Piège", "À retenir", "Pour aller plus loin")
    closing = [p.model_copy(update={"kind": "question"}) if k in (1, 3) else p
               for k, p in enumerate(closing)]  # fmt: skip
    assert stops_error(closing) == ""
    assert stops_error(_plan("a", "b")) == ""  # too short to say


def test_steps_written_are_never_at_fault_and_another_notion_starts_again() -> None:
    plan = _plan(*TRIAL)
    assert stops_error(plan, done={"s1", "s2", "s3"}).count("`s") == 3  # s4, s5, s6
    asked = with_questions(plan, {"s1", "s2", "s3"}, example_first=True)
    assert stops_error(asked, done={"s1", "s2", "s3"}) == ""
    # R8: s4 opens another notion (it explains), s5 asks
    opened = with_questions(plan, set(), {"s4"}, example_first=True)
    assert opened[3].kind == "explain" and stops_error(opened, openers={"s4"}) == ""


def test_the_last_resort_puts_the_stops_never_on_the_first_step() -> None:
    plan, changed = with_stops(_plan(*TRIAL))
    assert changed == ["s2", "s4", "s6"]
    assert stops_error(plan) == "" and plan[0].kind == "explain" and plan[-1].kind == "explain"
    same, none = with_stops(with_questions(_plan(*TRIAL), set(), example_first=True))
    assert none == [] and _kinds(same) == _kinds(
        with_questions(_plan(*TRIAL), set(), example_first=True)
    )


def test_the_prompt_says_the_rule() -> None:
    assert "au plus tard à l'étape 2" in FIL_QUESTIONS_PLAN
    assert "au moins une toutes les 2 étapes" in FIL_QUESTIONS_PLAN
    assert "jamais avant un exemple" not in FIL_QUESTIONS_PLAN
    for words in ("courte, au niveau de l'élève", "prédire", "compléter une case du schéma"):
        assert words in FIRST_GENRE, words


# --- 3. refused once at the start in « Je participe », accepted in « J'écoute » ------------------


def _header(titles: tuple[str, ...], mode: str = "notion") -> dict:
    header = copy.deepcopy(RESERVOIR["header"])
    header.update(mode=mode, title="La circulation du sang", niveau="college", length="moyen")
    header["plan"] = [p.model_dump() for p in _plan(*titles)]
    return header


def _start(fil_mode: str, request: LessonRequest, first: dict, fix: dict | None = None):
    s1 = RESERVOIR["steps"][0]
    replies = [dumps({"header": first, "steps": [s1]})]
    if fix is not None:
        replies.append(dumps({"header": fix}))
    llm = ScriptedLLM(replies=replies)

    async def go():
        g = FilGenerator(HAIKU, llm_for=lambda s: limited(llm), system="SYSTEM")
        session = FilSession(request, fil_mode)
        events = [e async for e in g.start(session)]
        await g.drain()
        return g, session, events

    g, session, events = asyncio.run(go())
    assert events[-1]["status"] == "valide", events[-1]
    return g, session, llm


def test_a_notion_plan_without_stops_is_refused_once_in_je_participe() -> None:
    g, session, llm = _start("interactif", NOTION, _header(NO_STOP), _header(TRIAL))
    refused = [r for r in g.records if r.outcome != "valide"]
    assert len(refused) == 1 and "stops_missing" in refused[0].error_messages[0]
    assert "stops_missing" in llm.requests[1].messages[-1].content
    assert len(llm.requests) == 2  # the header alone, once
    assert [p.title for p in session.header.plan] == list(TRIAL)
    assert stops_error(session.header.plan) == ""
    assert session.header.plan[1].kind == "question"


def test_still_without_stops_after_the_rewrite_the_code_puts_them() -> None:
    g, session, llm = _start("interactif", NOTION, _header(NO_STOP), _header(NO_STOP))
    assert len(llm.requests) == 2  # never asked twice
    assert stops_error(session.header.plan) == ""
    assert session.header.plan[2].kind == "question"  # the step after « À retenir »


def test_the_same_plan_is_accepted_in_j_ecoute() -> None:
    g, session, llm = _start("expose", NOTION, _header(NO_STOP))
    assert len(llm.requests) == 1 and all(r.outcome == "valide" for r in g.records)
    assert {p.kind for p in session.header.plan} == {"explain"}


def test_an_exercise_plan_is_unchanged() -> None:
    plan = _plan("Le problème", "L'eau monte", "La dérivée", "Le calcul", "À retenir")
    assert _kinds(with_questions(plan, set())) == _kinds(
        with_questions(plan, set(), example_first=False)
    )
    g, session, llm = _start("interactif", EXERCISE, _header(NO_STOP, mode="exercise"))
    assert len(llm.requests) == 1 and all(r.outcome == "valide" for r in g.records)
    # the exercise keeps R7: a question on every step but the first and the last ones
    kinds = {p.id: p.kind for p in session.header.plan}
    assert kinds["s1"] == "explain" and kinds["s3"] == "question"
    assert questions.exempt(session.header.plan, "s2")  # « À retenir » titled: never asks
