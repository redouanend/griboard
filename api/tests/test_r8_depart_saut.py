"""R8: a reliable start and a smart skip (test of 10/12, points 55 to 57), and two rules
decided after R7 (« Où en es-tu ? » only after a wrong answer: browser; another notion starts
with an explanation). Everything simulated (no paid API)."""

from __future__ import annotations

import asyncio
import copy
import json
import logging
import time

import pytest

from app.generation.fil import FilGenerator, FilSession
from app.generation.judge import INTERVENE_SYSTEM, _decision, speed_asked
from app.generation.known import covers, known_said, useful
from app.generation.plan_fit import PLAN_MAX_LENGTH, clip_raw_plan, fit_plan
from app.generation.presented import PresentationState
from app.generation.prompts import fil_next_message, plan_count
from app.providers.registry import Usage
from app.scenario.models import STEPS_MAX, Header
from tests.test_judge import client, start  # noqa: F401 - fixture

# --- 1. the start (55): a plan of the wrong length fitted by the code ----------------------------


def _header(n: int, length: str | None = "long", **more) -> Header:
    plan = [
        {"id": f"s{i + 1}", "title": f"Étape numéro {i + 1}", "kind": "explain", "dur": 40}
        for i in range(n)
    ]
    plan[-1]["title"] = "À retenir"
    raw = {
        "version": 1,
        "lang": "fr",
        "title": "Les forêts aléatoires",
        "mode": "notion",
        "length": length,
        "plan": plan,
    } | more
    return Header.model_validate(raw)


def test_a_plan_too_short_for_its_length_is_kept_and_its_length_lowered() -> None:
    fitted, note = fit_plan(_header(5, "long"))  # « long » asks 7
    assert fitted is not None and fitted.length == "moyen" and plan_count(fitted.plan) == 5
    assert "length long -> moyen" in note
    fitted, _ = fit_plan(_header(4, None))  # no length: a notion asks 6
    assert fitted is not None and fitted.length == "court"


def test_a_plan_shorter_than_any_lesson_is_still_asked_again() -> None:
    fitted, why = fit_plan(_header(3, "court"))
    assert fitted is None and "at least 4" in why


def test_a_plan_too_long_is_merged_or_cut_at_its_end_the_last_step_kept() -> None:
    header = _header(16, "court")
    fitted, note = fit_plan(header)
    assert fitted is not None and plan_count(fitted.plan) == PLAN_MAX_LENGTH["court"]
    titles = [p.title for p in fitted.plan]
    assert titles[0] == "Étape numéro 1" and titles[-1] == "À retenir"  # first and last kept
    assert any(" et " in t for t in titles)  # two steps merged where both titles fit
    assert all(len(t) <= 80 for t in titles) and "cut to 7" in note
    # a right length: nothing done
    assert fit_plan(_header(7, "long")) == (_header(7, "long"), "")


def test_a_plan_longer_than_the_schema_is_cut_before_validation() -> None:
    raw = json.loads(_header(5).model_dump_json())
    raw["plan"] = [{**raw["plan"][0], "id": f"s{i}"} for i in range(60)]
    clipped = clip_raw_plan(raw)
    assert len(clipped["plan"]) == STEPS_MAX and clipped["plan"][-1]["id"] == "s59"
    assert clip_raw_plan({"plan": "x"}) == {"plan": "x"}


async def test_a_plan_too_long_at_the_start_costs_no_new_call() -> None:
    from tests.test_s08o import HAIKU, RAW, REQUEST, ScriptedLLM, dumps, limited

    header = copy.deepcopy(RAW["header"])
    # Q4: the details are not questions of method (the simulated plan declares one at s2)
    extra = [
        {**header["plan"][1], "id": f"s{20 + i}", "title": f"Détail {i}", "genre": None}
        for i in range(10)
    ]
    header["plan"] = [*header["plan"][:-1], *extra, header["plan"][-1]]
    script = ScriptedLLM(replies=[dumps({"header": header, "steps": [RAW["steps"][0]]})])
    llm = limited(script)
    g = FilGenerator(HAIKU, llm_for=lambda s: llm, system="SYSTEM")
    session = FilSession(REQUEST)
    events = [e async for e in g.start(session)]
    assert [e["type"] for e in events] == ["header", "step", "end"]
    assert len(script.requests) == 1  # before: a plan refused was asked again
    assert plan_count(session.header.plan) <= 12 and "cut to" in session.plan_fit


def test_the_feed_sends_a_waiting_event_never_counted() -> None:
    from app.routes.generation import _Feed

    async def scenario() -> list[str]:
        feed = _Feed()
        feed.add({"type": "session", "id": "abc"})
        got: list[str] = []

        async def read() -> None:
            async for chunk in feed.follow(heartbeat=0.05):
                got.append(chunk)

        task = asyncio.create_task(read())
        await asyncio.sleep(0.12)
        feed.add({"type": "end", "status": "valide"})
        await task
        return got

    got = asyncio.run(scenario())
    assert sum("event: attente" in c for c in got) >= 1
    # never kept: a stream followed again (`depuis`) counts only the real events
    data = [c for c in got if c.startswith("event:")]
    assert [json.loads(c.split("data: ", 1)[1])["type"] for c in data] == ["session", "end"]


def test_the_start_logs_the_first_step_from_the_click_and_the_generation(
    client,  # noqa: F811
    caplog,
) -> None:
    caplog.set_level(logging.INFO, logger="app")
    body = {"statement": "Un réservoir conique se remplit.", "delai_ms": 45000}
    with client.stream("POST", "/generation/fil", json=body) as res:
        text = "".join(res.iter_text())
    sid = next(json.loads(x[5:]) for x in text.splitlines() if x.startswith("data:"))["id"]
    times = client.get(f"/generation/fil/{sid}/cout").json()["start_times"]
    assert times["browser_delay_s"] == 45.0
    assert 0 <= times["first_step_generation_s"] <= times["first_step_s"]
    lines = [r.getMessage() for r in caplog.records if "first_step_s" in r.getMessage()]
    assert lines and "from the generation" in lines[0] and "browser delay 45 s" in lines[0]
    said = [r.getMessage() for r in caplog.records]
    stages = [m for m in said if f"start {sid}: génération" in m]
    assert stages  # the real start of the generation is a stage of its own


# --- 2. « on avance » never changes the speed (56) ------------------------------------------------


@pytest.mark.parametrize(
    "said",
    [
        "on avance",
        "On avance, je connais déjà les arbres",
        "avance",
        "allez on continue",
        "plus vite",  # ambiguous: a step can be skipped
        "Tu peux aller plus vite ?",
    ],
)
def test_going_on_is_never_a_faster_voice(said: str) -> None:
    assert speed_asked(said, can_skip=True) == ""


@pytest.mark.parametrize(
    ("said", "can_skip", "speed"),
    [
        ("parle plus vite", True, "accelerer"),
        ("Tu peux parler plus vite ?", True, "accelerer"),
        ("accélère", True, "accelerer"),
        ("plus lentement", True, "ralentir"),
        ("tu parles trop vite", True, "ralentir"),
        ("moins vite s'il te plaît", False, "ralentir"),
        ("plus vite", False, "accelerer"),  # nothing left to skip: the voice is meant
    ],
)
def test_only_a_request_about_the_voice_changes_the_speed(
    said: str, can_skip: bool, speed: str
) -> None:
    assert speed_asked(said, can_skip) == speed


def _decided_text(**more) -> str:
    base = {
        "intentions": ["demande_action"],
        "reponse": "repondre",
        "pedagogie": "aucune",
        "reprise": "auto",
        "actions": ["accelerer"],
        "forme": "orale",
        "dit": "D'accord, on avance.",
    }
    return json.dumps(base | more, ensure_ascii=False)


def _decide(text: str, heard: str, step: int = 2, steps: int = 6):
    from tests.test_s08o import HAIKU

    state = PresentationState(etape=step, etapes=steps)
    return _decision(text, Usage(), HAIKU, time.monotonic(), state, heard)


@pytest.mark.parametrize("heard", ["on avance", "avance", "allez on continue", "plus vite"])
def test_the_model_s_faster_is_dropped_and_the_step_skipped(heard: str) -> None:
    found = _decide(_decided_text(), heard)
    assert found.ok and "accelerer" not in found.actions
    assert found.skip  # what « on avance » means: the rest of the step is skipped
    assert "accelerer" not in found.public()["actions"]


def test_a_faster_voice_asked_is_kept() -> None:
    found = _decide(_decided_text(dit="J'accélère."), "parle plus vite")
    assert found.ok and found.actions == ["accelerer"] and not found.skip
    found = _decide(_decided_text(), "plus vite", step=6, steps=6)  # the last step
    assert found.actions == ["accelerer"]
    slower = _decide(_decided_text(actions=["ralentir"], dit="Je ralentis."), "plus lentement")
    assert slower.actions == ["ralentir"]
    # « ralentir » the student did not ask for (« attends »): no lasting change of speed
    paused = _decide(
        _decided_text(actions=["pause", "ralentir"], reprise="hold", reponse="taire", dit=""),
        "attends",
    )
    assert paused.actions == ["pause"]


def test_the_decision_prompt_says_going_on_is_not_speaking_faster() -> None:
    assert "« On avance »" in INTERVENE_SYSTEM and "jamais parler plus vite" in INTERVENE_SYSTEM


# --- 3. the smart skip (57) ----------------------------------------------------------------------


@pytest.mark.parametrize(
    ("said", "known"),
    [
        ("on avance, je connais déjà les arbres", "les arbres"),
        ("Je sais déjà faire un arbre de décision.", "un arbre de décision"),
        ("les arbres je connais", "les arbres"),
        ("je maîtrise bien le bagging et passe", "le bagging"),
        ("je connais déjà", ""),
        ("on avance", ""),
        ("ok merci", ""),
    ],
)
def test_what_the_student_says_he_knows_is_found(said: str, known: str) -> None:
    assert known_said(said) == known


def test_the_steps_covering_what_he_knows_are_left_out() -> None:
    titles = [
        "Construire l'arbre pas à pas",
        "Les arbres de décision",
        "Le bagging",
        "La forêt aléatoire",
        "À retenir",
    ]
    assert useful(titles, ["les arbres"]) == ["Le bagging", "La forêt aléatoire", "À retenir"]
    assert covers("Forêts aléatoires (random forests)", "les forêts")
    assert not covers("Le bagging", "les arbres") and not covers("x", "")


TREE_PLAN = [
    "Construire l'arbre pas à pas",
    "Élaguer un arbre",
    "Le bagging",
    "La forêt aléatoire",
    "À retenir",
]


def _treed(session: FilSession, after: str) -> None:
    """The plan after `after` about the trees, then the random forest (the lesson of 10/12)."""
    ids = [p.id for p in session.header.plan]
    at = ids.index(after) + 1
    plan = list(session.header.plan)
    for k, i in enumerate(range(at, min(len(plan), at + len(TREE_PLAN)))):
        plan[i] = plan[i].model_copy(update={"title": TREE_PLAN[k]})
    session.header = session.header.model_copy(update={"plan": plan})


def test_on_avance_i_know_the_trees_skips_to_the_first_useful_step(client) -> None:  # noqa: F811
    from app.routes.generation import _fil

    sid = start(client)
    session, _ = _fil(sid)
    out = client.post(f"/generation/fil/{sid}/suite", json={"after": "s1"}).json()
    assert out["type"] == "step"
    _treed(session, "s1")
    body = {"after": "s1", "text": "On avance, je connais déjà les arbres", "beat": 0}
    out = client.post(f"/generation/fil/{sid}/intervention", json=body).json()
    assert "accelerer" not in out["decision"]["actions"]  # (56) never faster
    plan = out["plan"]["plan"]
    after = [p["title"] for p in plan[[p["id"] for p in plan].index("s1") + 1 :]]
    assert after[0] == "Le bagging" and not any("arbre" in t.casefold() for t in after)
    assert out["plan"]["struck"]  # the steps about the trees struck on the board
    # the model writing the next step is told what the student knows (a datum, quoted)
    nxt = session.plan_after("s1")
    message = fil_next_message(session, "s1", nxt.id)
    assert "L'élève a dit savoir déjà" in message and "« les arbres »" in message
    got = client.post(f"/generation/fil/{sid}/suite", json={"after": "s1"}).json()
    assert got["type"] == "step" and got["step"]["id"] == nxt.id


def test_the_plan_of_the_decision_is_checked_too() -> None:
    from tests.test_s08o import HAIKU

    session = FilSession(None)  # type: ignore[arg-type]
    session.header = _header(6, "long")
    g = FilGenerator(HAIKU)
    decided = ["Construire l'arbre pas à pas", "Le bagging", "À retenir"]
    assert g.without_known(session, "s1", "les arbres", decided) == ["Le bagging", "À retenir"]
    assert session.known == ["les arbres"]
    # nothing of the rest covers it, no plan given: the plan stays
    assert g.without_known(session, "s1", "les intégrales", []) is None
    # the decision's own `connu` is read
    found = _decide(
        _decided_text(
            actions=[], reprise="replanifier", plan=decided, connu="les arbres", inutile=True
        ),
        "c'est bon pour cette partie",
    )
    assert found.ok and found.known == "les arbres"
    assert "`connu`" in INTERVENE_SYSTEM


# --- 6. another notion starts with an explanation -----------------------------------------------


def test_the_first_step_of_another_notion_is_an_explanation(client) -> None:  # noqa: F811
    from app.generation.questions import question_error
    from app.routes.generation import _fil

    sid = start(client)
    session, generator = _fil(sid)
    client.post(f"/generation/fil/{sid}/suite", json={"after": "s1"})
    titles = ["L'idée du boosting", "Le boosting pas à pas", "Les poids des erreurs", "Bilan"]
    out = asyncio.run(generator.replan(session, "s1", titles, "Le boosting"))
    assert out is not None and out["titre"] == "Le boosting"
    kinds = {p.title: p.kind for p in session.header.plan}
    assert kinds["L'idée du boosting"] == "explain"
    assert kinds["Le boosting pas à pas"] == "question"  # the questions start again
    assert kinds["Bilan"] == "explain"
    session.set_mode("expose")
    session.set_mode("interactif")  # a change of mode keeps it
    first = next(p for p in session.header.plan if p.title == "L'idée du boosting")
    assert first.kind == "explain"
    # a step written without a question is accepted there (never refused, never repaired)
    step = session.steps[0].model_copy(update={"id": first.id, "question": None})
    assert question_error(session.header.plan, session.steps, step) == ""
    # the next step is written as an explanation
    got = client.post(f"/generation/fil/{sid}/suite", json={"after": "s1"}).json()
    assert got["type"] == "step" and got["step"]["id"] == first.id
    assert got["step"].get("question") is None


def test_a_replan_in_the_same_notion_keeps_its_questions(client) -> None:  # noqa: F811
    from app.routes.generation import _fil

    sid = start(client)
    session, generator = _fil(sid)
    client.post(f"/generation/fil/{sid}/suite", json={"after": "s1"})
    titles = ["La suite directe", "Un exemple", "Bilan"]
    asyncio.run(generator.replan(session, "s1", titles))
    kinds = {p.title: p.kind for p in session.header.plan}
    assert kinds["La suite directe"] == "question" and not session.openers
