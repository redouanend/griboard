"""R49 (trial of 15/12, 17 h 55, the circulation of the blood): an aside asked by the student.

1. « Explique-moi ça » is really shown on the board: its mini-step writes at least one element
   (refused once, then its key sentence written by the code), level with the element clicked.
2. The way back (site, `reprise.ts`, Vitest): a bridge said and shown, a soft camera move, a pause.
3. An answer to a question of the student never ends on a question (prompt, code), never a
   question stop in its mini-step; a question asked to the student waits for his answer.

No real call: the scripted model of the simulated acceptance test (T1) and pure functions.
"""

from __future__ import annotations

import asyncio
import copy

from app.generation import aparte
from app.generation.fil import FilGenerator, FilSession
from app.generation.judge import INTERVENE_SYSTEM
from app.generation.parole import PAROLE_SYSTEM
from app.generation.prompts import FIL_ASK, FIL_BLOCK
from app.scenario.models import Step
from tests.recette import circulation_sang
from tests.recette.base import RecetteLLM
from tests.test_generation import HAIKU, limited
from tests.test_judge import client  # noqa: F401 - fixture

ORAL_ONLY = {
    "id": "q1",
    "kind": "question",
    "beats": [
        {
            "say": "Le globule rouge contient de l'hémoglobine, une molécule qui fixe "
            "l'oxygène dans les poumons et le relâche dans les organes."
        },
        {"say": "C'est elle qui donne sa couleur rouge au sang. C'est plus clair ?"},
    ],
    "question": {"prompt": "C'est plus clair ?", "kind": "qcm", "options": ["oui", "non"]},
}

WRITTEN_WITH_CHECK = {
    "id": "q2",
    "kind": "explain",
    "beats": [
        {
            "say": "Tu demandais pourquoi le sang est rouge : à cause de l'hémoglobine.",
            "do": [
                {
                    "do": "draw",
                    "el": {
                        "type": "text",
                        "id": "q1_hb",
                        "text": "**Hémoglobine** : fixe l'oxygène, colore le sang en rouge.",
                    },
                }
            ],
        },
        {"say": "Elle est dans chaque globule rouge. Tu vois ?"},
    ],
}


def _session_after_step_1(replies: dict) -> tuple[FilGenerator, FilSession, RecetteLLM]:
    case = circulation_sang.CASE_STEP_1_EARLY
    llm = RecetteLLM(replies={**copy.deepcopy(case.replies), **replies}, cap=10)
    g = FilGenerator(HAIKU, llm_for=lambda spec: limited(llm), system="SYSTEM")
    session = FilSession(case.request, case.fil_mode)

    async def go() -> None:
        [_ async for _ in g.start(session)]
        await g.drain()

    asyncio.run(go())
    assert session.steps and session.steps[-1].id == "s1"
    return g, session, llm


def _said(step: dict) -> list[str]:
    return [b["say"] for b in step["beats"]]


def _drawn(step: dict) -> list[dict]:
    return [a["el"] for b in step["beats"] for a in b.get("do", []) if a.get("do") == "draw"]


# --- 1. « Explique-moi ça » on the board ----------------------------------------------------


def test_explain_this_writes_on_the_board_even_when_the_model_only_speaks() -> None:
    """The model answers twice with an oral explanation (and a check « C'est plus clair ? »
    with a question stop): refused once, then the code writes its key sentence."""
    g, session, llm = _session_after_step_1({"q1": [{"step": ORAL_ONLY}, {"step": ORAL_ONLY}]})
    out = asyncio.run(
        g.ask(
            session,
            "s1",
            "Explique-moi ça : « Un globule rouge porte l'oxygène. »",
            [],
            purpose="expliquer",
            block="Un **globule rouge** porte l'oxygène.",
            near="t_globule",
        )
    )
    assert out["type"] == "step", out
    step = out["step"]
    keys = [c.key for c in llm.calls]
    assert keys.count("q1") == 2  # refused once (nothing written), never a third call
    drawn = _drawn(step)
    assert drawn and drawn[0]["id"] == "q1_cle"
    assert "hémoglobine" in drawn[0]["text"]
    assert step["beats"][0]["do"][0]["do"] == "draw"  # written in the beat that says it
    assert step["kind"] == "explain" and "question" not in step  # no stop in an aside
    assert not any(aparte.ends_on_question(s) for s in _said(step))
    assert out.get("ancre")  # A2: the zone level with the element clicked (layout of the code)


def test_an_answer_on_the_board_never_ends_on_a_question() -> None:
    # R35: an explanation asks for a figure, refused once: the same answer given again
    answer = {"step": {**WRITTEN_WITH_CHECK, "id": "q1"}}
    g, session, _ = _session_after_step_1({"q1": [answer, answer]})
    out = asyncio.run(g.ask(session, "s1", "pourquoi le sang est rouge ?", []))
    assert out["type"] == "step", out
    said = _said(out["step"])
    assert said[-1] == "Elle est dans chaque globule rouge."
    assert not any("?" in s for s in said)


def test_the_key_sentence_and_the_closing() -> None:
    step = Step.model_validate(ORAL_ONLY | {"kind": "explain", "question": None})
    index, text = aparte.key_sentence(step)
    assert index == 0 and text.startswith("Le globule rouge contient")
    assert len(text) <= aparte.KEY_MAX + 1
    raw = aparte.with_key_sentence(step)
    assert raw is not None and aparte.writes(Step.model_validate(raw))
    assert aparte.with_key_sentence(Step.model_validate(raw)) is None  # already writes
    only = Step.model_validate(
        {"id": "q9", "kind": "explain", "beats": [{"say": "Bien."}, {"say": "Ça va ?"}]}
    )
    assert _said(aparte.closed(only).model_dump())[-1] == aparte.CLOSING
    assert aparte.without_stop(ORAL_ONLY)["kind"] == "explain"
    assert "question" not in aparte.without_stop(ORAL_ONLY)


def test_refused_once_then_accepted() -> None:
    once = aparte.refused_once(lambda step: "nothing written")
    assert once(None) == "nothing written"  # type: ignore[arg-type]
    assert once(None) == ""  # type: ignore[arg-type]


def test_explain_this_goes_to_a_mini_step_without_a_decision_call(client) -> None:  # noqa: F811
    from tests.test_s13b import _played, start

    sid = start(client)
    state = client.get(f"/generation/fil/{sid}").json()
    drawn = [
        a["el"]["id"]
        for s in state["steps"]
        for b in s["beats"]
        for a in b.get("do", [])
        if a.get("do") == "draw"
    ]
    _played(client, sid)
    body = {"after": "s1", "action": "expliquer", "block": drawn[0]}
    out = client.post(f"/generation/fil/{sid}/bloc", json=body).json()
    assert out["forme"] == "tableau" and out["near"] == drawn[0] and out["dit"] == ""
    mini = client.get(f"/generation/fil/{sid}/intervention/etape").json()
    assert mini["type"] == "step"
    assert aparte.writes(Step.model_validate(mini["step"]))


# --- 3. an answer to a question never ends on a question -------------------------------------


def test_said_without_question() -> None:
    said = ["Le cœur pousse le sang.", "C'est plus clair ?"]
    assert aparte.said_without_question(said, "qui pousse le sang ?") == (
        ["Le cœur pousse le sang."],
        True,
    )
    # a question of precision « X ou Y ? » waits for his choice: kept
    choice = ["Je peux t'aider.", "Tu parles du cœur ou des vaisseaux ?"]
    assert aparte.said_without_question(choice, "c'est quoi ça ?") == (choice, False)
    # he asked nothing: a question asked to him is kept (and waits)
    assert aparte.said_without_question(said, "j'ai fini") == (said, False)
    # only a question: kept
    assert aparte.said_without_question(["Tu veux dire le cœur ?"], "c'est quoi ?")[1] is False


def test_the_prompts_forbid_the_final_question() -> None:
    assert "Aucune question à l'élève" in FIL_ASK
    assert "C'est plus clair ?" not in FIL_ASK.split("Aucune question")[0]
    assert "encart" in FIL_BLOCK and "Aucune question" in FIL_BLOCK
    assert "ne finit jamais par une question" in INTERVENE_SYSTEM
    assert "ne finit jamais par une question" in PAROLE_SYSTEM
