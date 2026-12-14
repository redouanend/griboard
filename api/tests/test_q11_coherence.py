"""Q11 (bench Haiku of 14/12 18 h, 6 lessons): rules that contradicted each other, the cost of
the refusals, the level, a sentence cut.

1. a short solution and its asides: the transition to the next step (Q7), a reminder, an
   intuition, « À retenir » (Q9, Q3) are not counted in its 2 beats; a solution of 3 real
   beats is still refused; the prompt says where the asides go;
2. typical errors brought in varied ways: the step prompt suggests a way the lesson has not
   taken yet and names the exhausted openings before the model writes;
3. the level asked of the model: a header without `niveau`, which neither the student nor the
   statement gives, is refused once (header alone); then `lycee`, in the journal;
4. a text left out never cuts what is said; a text in a figure without `at` is repaired.
No real call: scripted models only.
"""

from __future__ import annotations

import asyncio
import copy
import json
from pathlib import Path

import pytest

from app.generation import questions, rappels, tournures
from app.generation.fil import FilGenerator, FilSession
from app.generation.prompts import LessonRequest, fil_next_message
from app.scenario.check import validate_header
from app.scenario.drop import trim_says
from app.scenario.models import Question, Scenario, Step
from app.scenario.prompt import EXAMPLES_DIR
from app.scenario.slips import fix_slips
from app.scenario.validate import validate_step
from tests.test_generation import HAIKU, ScriptedLLM, dumps, limited

ROOT = Path(__file__).parents[2]
BENCH = ROOT / "docs" / "recette" / "contenu" / "archives" / "visuel-2026-12-14"
SCENARIOS = ROOT / "docs" / "recette" / "scenarios"
HAND_MADE = [*EXAMPLES_DIR.glob("*.json"), *SCENARIOS.glob("*.json")]
RESERVOIR = json.loads((EXAMPLES_DIR / "reservoir.json").read_text(encoding="utf-8"))
SHORT = "the solution is short"


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _cuve() -> dict:
    return _load(BENCH / "haiku-q10" / "visuel-cuve.scenario.json")


def _step(data: dict, sid: str) -> dict:
    return next(s for s in data["steps"] if s["id"] == sid)


# --- 1. a short solution, its asides apart ------------------------------------------------------


def _s3_solution(*beats: dict) -> tuple[Question, str]:
    """The question of the tank's s3 (bench of 14/12) with the solution given."""
    cuve = _cuve()
    q = copy.deepcopy(_step(cuve, "s3")["question"])
    q["solution"] = list(beats)
    plan = validate_header(cuve["header"]).plan
    return Question.model_validate(q), questions._next_title(plan, "s3")


def _solution_beats() -> list[dict]:
    return copy.deepcopy(_step(_cuve(), "s3")["question"]["solution"])


REMINDER = {"say": "Rappel : la vitesse du niveau, c'est le débit divisé par l'aire de la "
            "surface de l'eau.", "do": []}  # fmt: skip
INTUITION = {"say": "Pourquoi ce sens ? La surface est large au milieu : le même débit s'y "
             "étale, le niveau monte lentement.", "do": []}  # fmt: skip


def test_the_bench_case_a_reminder_and_a_transition_beside_the_solution_pass() -> None:
    error_and_box, result = _solution_beats()
    assert "Il reste" in result["say"]  # the transition Q7 asks in the last beat
    # the solution refused on 14/12: a reminder, the error and its right answer, the result
    # with the transition (4 beats): 2 of them are asides
    q, title = _s3_solution(REMINDER, error_and_box, {"say": "On encadre.", "do": []}, result)
    kinds = [questions.solution_aside(b, i == 3, title) for i, b in enumerate(q.solution)]
    assert kinds == ["rappel", "", "", "transition"]
    assert questions.solution_too_long(q, title) == ""
    assert not [e for e in questions.question_problems(q, None, title) if SHORT in e]
    q, title = _s3_solution(error_and_box, INTUITION, result)
    assert questions.solution_too_long(q, title) == ""
    # the transition found by the words of the next title too (« 2) Vitesse à moitié pleine »)
    q, title = _s3_solution(error_and_box, REMINDER, {"say": "Passons à moitié pleine.", "do": []})
    assert questions.solution_too_long(q, title) == ""


def test_a_real_long_solution_is_still_refused() -> None:
    error_and_box, result = _solution_beats()
    calc = {"say": "On calcule la largeur, puis l'aire de la surface.", "do": []}
    box = {"say": "On trouve donc la vitesse.", "do": []}
    q, title = _s3_solution(error_and_box, calc, box, result)  # 3 real beats + the transition
    msg = questions.solution_too_long(q, title)
    assert msg.startswith(SHORT) and "the beats before the question" in msg
    assert [e for e in questions.question_problems(q, None, title) if SHORT in e]
    # three asides are too many; a transition in the middle is a beat of the solution
    q, title = _s3_solution(REMINDER, error_and_box, INTUITION, REMINDER, result)
    assert questions.solution_too_long(q, title)
    q, title = _s3_solution(error_and_box, result, calc)
    assert questions.solution_too_long(q, title)


def test_hand_made_examples_and_the_bench_keep_their_judgement() -> None:
    paths = [*HAND_MADE, *sorted(BENCH.glob("*/*.scenario.json"))]
    seen = 0
    for path in paths:
        data = _load(path)
        try:
            sc = Scenario.model_validate(data)
        except Exception:  # noqa: BLE001 - a partial bench file: not a scenario to judge
            continue
        for step in sc.steps:
            if step.question is None:
                continue
            seen += 1
            title = questions._next_title(sc.header.plan, step.id)
            long = questions.solution_too_long(step.question, title) != ""
            before = len(step.question.solution) > questions.SOLUTION_MAX
            assert before or not long, (path.name, step.id)  # never stricter than before
            if path.parent.name.startswith("haiku") or path.parent == EXAMPLES_DIR:
                assert not long, (path.name, step.id)  # the bench and the examples pass
    assert seen > 100


def test_the_prompt_says_where_the_asides_go() -> None:
    note = questions.genre_note([])
    assert "rappel d'outil **avant** la question" in note
    assert "« À retenir » : dernière étape" in note


# --- 2. the typical error brought in varied ways ------------------------------------------------


def test_the_step_prompt_suggests_a_way_not_taken_yet() -> None:
    assert "« Beaucoup d'élèves écrivent … »" in questions.ways_note([])
    said = [{"id": "s2", "beats": [{"say": "Beaucoup d'élèves écrivent V = π r² h ici."}]}]
    note = questions.ways_note(said)
    assert "Beaucoup" not in note and "« Le piège ici : … »" in note
    every = (
        " ".join(f"{w}." for w in ("Beaucoup d'élèves", "Le piège", "Et si on", "Si on oublie"))
        + " Qu'est-ce qui cloche ?"
    )
    note = questions.ways_note([{"id": "s2", "beats": [{"say": every}]}])
    assert "la ligne fausse sans l'annoncer" in note  # the last way: always left
    assert "On pourrait penser" not in questions.genre_note([])
    assert len(questions.ways_note([])) < 100  # a few tokens with each question step


def test_the_exhausted_openings_are_named_before_the_model_writes() -> None:
    cone = _load(BENCH / "haiku-m2" / "visuel-cone.scenario.json")["steps"]
    assert tournures.exhausted(cone[:4]) == ["maintenant qu'on a", "on pourrait penser"]
    note = tournures.note(cone[:4])
    assert (
        note.index("épuisées") < note.index("« on pourrait penser »") < note.index("déjà employées")
    )
    assert "×3" not in note  # an exhausted opening is not listed twice
    # in the message of the next step, a question step: the way and the exhausted openings
    header = validate_header(_load(BENCH / "haiku-m2" / "visuel-cone.scenario.json")["header"])
    session = FilSession(LessonRequest("cône", "exercise"), "interactif")
    session.header = header
    session.steps = [Step.model_validate(s) for s in cone[:4]]
    nxt = next(p for p in header.plan[4:] if p.kind == "question")
    message = fil_next_message(session, cone[3]["id"], nxt.id)
    assert "Amène l'erreur autrement" in message and "Ouvertures **épuisées**" in message


def test_typical_errors_brought_the_new_ways_are_not_results() -> None:
    from app.generation import ecrit_oral

    for say in (
        "Beaucoup d'élèves écrivent que h vaut 3 m.",
        "Le piège ici : on trouve 9 m si on garde r = 3.",
        "Si on oublie le tiers, on trouve 27.",
    ):
        assert ecrit_oral.results(say) == [], say


# --- 3. the level asked of the model ----------------------------------------------------------


@pytest.fixture
def ask_level():
    rappels.ASK_LEVEL = True
    yield
    rappels.ASK_LEVEL = False


def test_the_level_is_missing_only_when_nobody_gives_it(ask_level) -> None:
    header = validate_header(RESERVOIR["header"])
    assert header.niveau is None
    bare = LessonRequest("Une cuve cylindrique couchée se remplit à débit constant.", "exercise")
    assert rappels.level_missing(header, bare).startswith("level_missing")
    for request in (
        LessonRequest(bare.statement, "exercise", level="L2"),  # the student's level
        LessonRequest("Je suis en terminale : " + bare.statement, "exercise"),  # the class
        LessonRequest(bare.statement + " (BTS)", "exercise"),  # the words of the statement
    ):
        assert rappels.level_missing(header, request) == "", request
    given = header.model_copy(update={"niveau": "licence"})
    assert rappels.level_missing(given, bare) == ""
    rappels.ASK_LEVEL = False
    assert rappels.level_missing(header, bare) == ""


def _lesson(fix_header: dict) -> tuple[FilGenerator, FilSession, ScriptedLLM]:
    header, s1 = RESERVOIR["header"], RESERVOIR["steps"][0]
    llm = ScriptedLLM(
        replies=[dumps({"header": header, "steps": [s1]}), dumps({"header": fix_header})]
    )

    async def go():
        g = FilGenerator(HAIKU, llm_for=lambda s: limited(llm), system="SYSTEM")
        session = FilSession(LessonRequest("Une cuve se remplit : vitesse du niveau.", "exercise"),
                             "expose")  # fmt: skip
        events = [e async for e in g.start(session)]
        await g.drain()
        return g, session, events

    g, session, events = asyncio.run(go())
    assert events[-1]["status"] == "valide", events[-1]
    return g, session, llm


def test_a_header_without_level_is_asked_once_then_the_model_gives_it(ask_level) -> None:
    g, session, llm = _lesson({**RESERVOIR["header"], "niveau": "licence"})
    refused = [r for r in g.records if r.outcome != "valide"]
    assert len(refused) == 1 and refused[0].attempt == "debut"
    assert "level_missing" in refused[0].error_messages[0]
    asked = llm.requests[1].messages[-1].content
    assert "level_missing" in asked and "refusé l'en-tête" in asked
    assert session.header.niveau == "licence" and session.niveau_source == "modele"
    assert len(llm.requests) == 2  # the header alone, once


def test_still_no_level_after_the_ask_lycee_by_default_in_the_journal(ask_level) -> None:
    g, session, llm = _lesson(RESERVOIR["header"])
    assert len(llm.requests) == 2  # never asked twice
    assert session.header.niveau == "lycee" and session.niveau_source == "defaut"
    assert any("(par défaut)" in f for f in session.header_fixes)


# --- 4. never a sentence cut with a text left out -----------------------------------------------


def test_a_text_left_out_keeps_its_sentence_a_drawing_still_takes_its_own() -> None:
    # tank s5 of 14/12: `t_intu` left out took « La surface de l'eau est large… » along
    intu = {"type": "text", "id": "t_intu", "text": "La surface de l'eau est large au milieu",
            "in": "fig_cuve"}  # fmt: skip
    say = "Pourquoi si petit ? La surface de l'eau est large au milieu : le débit s'y étale."
    step = {"id": "s5", "kind": "explain", "beats": [{"say": say, "do": []}]}
    assert trim_says(step, {"t_intu": intu}, [0]) == []
    assert step["beats"][0]["say"] == say
    arrow = {"type": "arrow", "id": "fl"}
    step = {"id": "s5", "kind": "explain", "beats": [
        {"say": "On remplit. Regarde la flèche : le débit entre.", "do": []}]}  # fmt: skip
    assert trim_says(step, {"fl": arrow}, [0]) == ["Regarde la flèche : le débit entre."]


def _reservoir_s1(label: dict) -> dict:
    step = copy.deepcopy(RESERVOIR["steps"][0])
    step["beats"][-1].setdefault("do", []).append({"do": "draw", "el": label})
    return step


def test_a_text_in_a_figure_without_at_is_placed_or_taken_out_never_left_out() -> None:
    header = validate_header(RESERVOIR["header"])
    s1 = RESERVOIR["steps"][0]
    fig = next(
        a["el"]["in"]
        for b in s1["beats"]
        for a in b.get("do") or []
        if a.get("do") == "draw" and isinstance(a.get("el"), dict) and a["el"].get("in")
    )
    short = {"type": "text", "id": "lbl_q", "text": "Q constant", "in": fig}
    raw = _reservoir_s1(short)
    fixes = fix_slips(copy.deepcopy(raw))
    assert any(f[1] == "lbl_q" and "below" in f[2] for f in fixes)
    report = validate_step(raw, header, [])
    assert report.ok, report.errors[:2]
    text = "La surface de l'eau est large au milieu : le même débit s'y étale."
    long = {"type": "text", "id": "t_intu", "in": fig, "text": text}
    raw = _reservoir_s1(long)
    fixes = fix_slips(copy.deepcopy(raw))
    assert any(f[1] == "t_intu" and "taken out" in f[2] for f in fixes)
    report = validate_step(raw, header, [])
    assert report.ok, report.errors[:2]
    # a text with its `at` is never touched
    kept = {**short, "at": {"near": "tap", "side": "left"}}
    assert not [f for f in fix_slips(_reservoir_s1(kept)) if f[1] == "lbl_q"]
