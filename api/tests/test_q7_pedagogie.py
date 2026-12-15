"""Q7 (DECISIONS 13/12 19 h 15, trial of 13/12 19 h, points 2, 3, 8, 10): bases first imposed by
the plan of a notion, the plan of a notion by ROLE_PLAN_NOTION in parallel with the start, one
schema per explanation step, the board as the skeleton of the speech, transitions announced.
Simulated models only: no real call."""

from __future__ import annotations

import asyncio
import json
from dataclasses import dataclass, replace

from app.generation import pedagogie as pg
from app.generation import structure
from app.generation.fil import FilGenerator, FilSession
from app.generation.prompts import (
    FIL_NOTION,
    PLAN_NOTION_MARK,
    LessonRequest,
    adapt_note,
    fil_plan_notion_message,
    fil_start_message,
)
from app.generation.questions import example_index, exempt, with_questions
from app.providers.simulated import SimulatedLLM
from app.scenario import recette
from app.scenario.models import Header, PlanItem
from app.scenario.prompt import EXAMPLES_DIR
from tests.test_generation import HAIKU, SONNET, limited

NOTION = LessonRequest("fonctionnement général du RAG", mode="notion")


def plan(*titles: str) -> list[PlanItem]:
    return [
        PlanItem.model_validate({"id": f"s{k}", "title": t, "kind": "explain", "dur": 40})
        for k, t in enumerate(titles, start=1)
    ]


def header(items: list[PlanItem], mode: str = "notion") -> Header:
    return Header.model_validate(
        {
            "version": 1,
            "lang": "fr",
            "layout": "cahier",
            "title": "Le RAG",
            "mode": mode,
            "plan": [p.model_dump(exclude_none=True) for p in items],
        }
    )


LONG = plan("Les bases", "Le schéma", "Un exemple", "Les limites", "Variantes", "À retenir")


# --- 1. bases first, imposed by the plan -----------------------------------------------------


def test_the_roles_of_a_notion_plan_by_position() -> None:
    assert pg.roles(LONG) == {"s1": "bases", "s2": "schema", "s3": "exemple"}
    short = plan("Les bases", "Schéma et exemple", "À toi", "À retenir")
    assert pg.roles(short) == {"s1": "bases", "s2": "exemple"}
    assert "schéma du fonctionnement construit pas à pas" in pg.role_note(short, "s2")
    assert "prérequis en mots simples" in pg.role_note(LONG, "s1")
    assert "suivi de bout en bout" in pg.role_note(LONG, "s3")
    assert pg.role_note(LONG, "s4") == ""


def test_the_first_question_comes_after_the_example() -> None:
    assert (example_index(6), example_index(5)) == (2, 1)
    asked = with_questions(LONG, set(), example_first=True)
    # Q12: the schema (step 2) asks, the example (step 3) explains
    assert [p.kind for p in asked] == ["explain", "question", "explain", "question", "question",
                                       "explain"]  # fmt: skip
    # a short plan: schema and example in step 2, which asks (Q12)
    assert not exempt(plan("a", "b", "c", "d", "e"), "s2", example_first=True)
    assert not exempt(plan("a", "b", "c", "d", "e"), "s3", example_first=True)
    # Q12: 3 questions already (steps 2, 4, 5): Q4 adds no « À toi » step
    h, notes = structure.structured(header(LONG), "le RAG", mode="interactif", mock=False)
    assert [p.id for p in h.plan] == [p.id for p in LONG] and not notes
    # a short plan, 2 questions: the « À toi » added by Q4 goes right after the example (step 2)
    short = plan("Les bases", "Schéma et exemple", "Les limites", "À retenir")
    h, notes = structure.structured(header(short), "le RAG", mode="interactif", mock=False)
    ids = [p.id for p in h.plan]
    assert ids[2].startswith("s2") and h.plan[2].title.startswith("À toi"), (ids, notes)


def test_the_schema_is_declared_at_step_2_and_taken_up() -> None:
    items = plan("Les bases", "Le schéma", "Un exemple", "Les limites", "Variantes", "À retenir")
    items[0] = items[0].model_copy(update={"objet": "nouveau:image"})
    h, notes = structure.notion_schema(header(items))
    assert h.plan[1].objet == "nouveau:schema" and h.plan[0].objet is None and notes
    assert structure.objets(h.plan, []) == {
        "s2": "nouveau:schema",
        "s3": "reprend:schema",
        "s4": "reprend:schema",
    }
    same, none = structure.notion_schema(header(LONG, mode="exercise"))
    assert none == [] and same.plan[1].objet is None


def test_the_prompts_say_it() -> None:
    start = fil_start_message(NOTION, "interactif")
    assert FIL_NOTION in start and "squelette de l'oral" in start and "Transitions" in start
    exo = fil_start_message(LessonRequest("Résoudre 2x = 4", mode="exercise"), "interactif")
    assert FIL_NOTION not in exo
    plan_msg = fil_plan_notion_message(NOTION, "interactif")
    assert PLAN_NOTION_MARK in plan_msg and "Leçon au fil" not in plan_msg
    session = FilSession(NOTION, "interactif")
    session.header = header(LONG)
    note = adapt_note(session, "s1", "s2")
    assert "le schéma du fonctionnement" in note
    assert "annonce l'étape suivante, « Un exemple »" in note
    assert "annonce" not in adapt_note(session, "s5", "s6")  # the last step announces nothing


# --- 2. one schema per explanation step of a notion --------------------------------------------


def _step(sid: str, *beats: dict) -> dict:
    return {"id": sid, "kind": "explain", "beats": list(beats)}


TEXT = {"do": "draw", "el": {"type": "text", "id": "t1", "text": "Le retriever cherche"}}
FIG = {"do": "draw", "el": {"type": "figure", "id": "f", "w": 400, "h": 200, "items": []}}


def test_a_notion_step_without_schema_is_refused_but_not_step_1() -> None:
    h = header(LONG)
    bare = _step("s3", {"say": "Le retriever cherche.", "do": [TEXT]})
    assert pg.schema_error(h, bare).startswith("schema_missing: step `s3`")
    assert pg.schema_error(h, _step("s1", {"say": "x", "do": [TEXT]})) == ""  # F2
    assert pg.schema_error(h, _step("s6", {"say": "x", "do": [TEXT]})) == ""  # « À retenir »
    assert pg.schema_error(h, _step("q1", {"say": "x", "do": [TEXT]})) == ""  # a mini-step
    a_toi = header(plan("Bases", "Schéma", "Exemple", "À toi : Exemple", "Limites", "À retenir"))
    assert pg.schema_error(a_toi, _step("s4", {"say": "x", "do": [TEXT]})) == ""
    assert pg.schema_error(header(LONG, "exercise"), bare) == ""
    for ok in (
        FIG,
        {"do": "reveal", "id": "fl", "parts": ["a0"]},
        {"do": "draw", "el": {"type": "arrow", "id": "a", "in": "f", "from": [0, 0], "to": [1, 1]}},
        {"do": "circle", "id": "eff.r1c1"},
    ):
        assert pg.schema_error(h, _step("s3", {"say": "Regarde.", "do": [ok]})) == "", ok


# --- 3. the board is the skeleton of the speech -------------------------------------------------


def test_a_text_off_its_sentence_is_signalled_then_refused_when_repeated() -> None:
    off = {"say": "On découpe les documents.", "do": [TEXT]}
    on = {"say": "Le retriever cherche les passages proches.", "do": [TEXT]}
    assert pg.beat_off_speech(off) and not pg.beat_off_speech(on)
    one = _step("s3", off, on)
    assert pg.skeleton_beats(one) == [0] and pg.skeleton_problems(one) == []
    assert "ecrit_oral" in pg.skeleton_warning(one)
    two = _step("s3", off, on, off)
    found = pg.skeleton_problems(two)
    assert [p.beat for p in found] == ["beats[0]", "beats[2]"] and found[0].type == "skeleton"
    assert pg.skeleton_problems(two, played=1) == []  # a beat already played is never asked
    # a heading, a label near a drawing, a formula or a number: never compared
    for el in (
        {"type": "text", "id": "h", "text": "Le pipeline complet", "bold": True},
        {"type": "text", "id": "l", "text": "Base vectorielle", "at": {"near": "f"}},
        {"type": "text", "id": "m", "text": "$p = 0{,}5$ et 20"},
    ):
        assert not pg.beat_off_speech({"say": "On découpe.", "do": [{"do": "draw", "el": el}]})


def test_no_refusal_on_the_scenarios_of_the_repo() -> None:
    files = [*EXAMPLES_DIR.glob("*.json"), *recette.scenario_files(recette.SCENARIOS_DIR).values()]
    for path in files:
        raw = json.loads(path.read_text(encoding="utf-8"))
        for step in raw.get("steps", []):
            assert pg.skeleton_problems(step) == [], (path.name, step.get("id"))
        h = raw.get("header", {})
        if h.get("mode") == "notion" and h.get("layout") == "cahier":
            hh = Header.model_validate(h)
            assert all(pg.schema_error(hh, s) == "" for s in raw["steps"]), path.name


# --- 4. transitions ----------------------------------------------------------------------------


def test_announces_the_next_step() -> None:
    step = _step("s1", {"say": "Maintenant, voyons le schéma du pipeline."})
    assert pg.announces(step, "2) Le schéma du RAG") and not pg.announces(step, "Les limites")


# --- 5. the plan of a notion by ROLE_PLAN_NOTION ------------------------------------------------


def test_the_merged_plan_keeps_step_1_and_takes_the_rest() -> None:
    mine = header(plan("Les bases", "Un exemple", "À retenir", "x"))
    theirs = header(LONG).model_copy(update={"length": "long"})
    merged = pg.merged_plan(mine, theirs)
    assert [p.title for p in merged.plan] == ["Les bases", *[p.title for p in LONG[1:]]]
    assert merged.length == "long" and len({p.id for p in merged.plan}) == len(merged.plan)
    clash = header([LONG[0].model_copy(update={"id": "s0"}), *LONG[1:]])
    clash = clash.model_copy(
        update={
            "plan": [clash.plan[0], clash.plan[1].model_copy(update={"id": "s1"}), *clash.plan[2:]]
        }
    )
    ids = [p.id for p in pg.merged_plan(mine, clash).plan]
    assert len(set(ids)) == len(ids)
    assert pg.merged_plan(mine, header(plan("a", "b", "c"))) is None  # too short to use


@dataclass
class SlowPlan(SimulatedLLM):
    """The simulated model; the plan of the notion comes after `late` seconds."""

    late: float = 0.0
    plans: int = 0

    async def complete(self, request):
        first = request.messages[0].content if request.messages else ""
        if PLAN_NOTION_MARK in first:
            self.plans += 1
            await asyncio.sleep(self.late)
        return await super().complete(request)


def _start(llm: SlowPlan, wait: float = 5.0, req: LessonRequest = NOTION) -> FilSession:
    plan_spec = replace(SONNET, name="sonnet-bas", forced=False)
    g = FilGenerator(
        replace(HAIKU, forced=False),
        None,
        llm_for=lambda spec: limited(llm),
        plan_spec=plan_spec,
        plan_wait_s=wait,
    )
    session = FilSession(req, "interactif")

    async def go():
        events = [e async for e in g.start(session)]
        await g.drain()
        return events

    events = asyncio.run(go())
    assert events[-1]["status"] == "valide", events[-1]
    session.records = g.records  # type: ignore[attr-defined]
    return session


def test_the_plan_of_a_notion_is_asked_and_used() -> None:
    llm = SlowPlan()
    session = _start(llm)
    assert llm.plans == 1
    info = session.plan_notion
    assert info["utilise"] is True and info["modele"] == "sonnet-bas", info
    assert "attente_s" in info and "fin_s" in info
    roles = [r.role for r in session.records]  # type: ignore[attr-defined]
    assert "plan_notion" in roles
    assert session.header.plan[1].objet == "nouveau:schema"


def test_a_late_plan_is_not_waited_for() -> None:
    llm = SlowPlan(late=3.0)
    session = _start(llm, wait=0.3)
    info = session.plan_notion
    assert info["utilise"] is False and "pas prêt" in info["raison"], info
    assert session.steps and session.steps[0].id == session.header.plan[0].id


def test_an_exercise_never_asks_the_plan() -> None:
    llm = SlowPlan()
    session = _start(llm, req=LessonRequest("Résoudre 2x + 3 = 7", mode="exercise"))
    assert llm.plans == 0 and session.plan_notion == {}
