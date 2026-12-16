"""R10: the lesson after the tutor's answer (feedback 65), going back to a step (66), the whole
board erased (67), another notion asked (68), the student manages the board (point 7: a bench of
his commands) and the decision's new actions (point 8). Simulated and scripted models only."""

from __future__ import annotations

import asyncio
import json

import pytest

from app.generation.judge import INTERVENE_SYSTEM, decide
from app.generation.presented import PresentationState, Visible
from app.generation.settle import (
    exam_target,
    for_decision,
    other_notion_asked,
    step_asked,
    wait_asked,
    wipe_all_asked,
)
from app.providers.simulated import ScriptedLLM
from tests.contract import decided
from tests.test_judge import SPEC, STATEMENT, client, start  # noqa: F401 - fixture

run = asyncio.run

BOARD = [
    Visible(id="g_prog", type="liste", sens="Au programme : 1. Le débit 2. Le volume"),
    Visible(id="s1_t", type="texte", sens="Le débit est constant"),
    Visible(id="s1_fig", type="figure", sens="Schéma du cône"),
    Visible(id="s2_eq", type="formule", sens="V = (1/3) π r² h"),
]


def _state(step: int = 2, steps: int = 4) -> PresentationState:
    return PresentationState(etape=step, etapes=steps, titre="Le volume", tableau=BOARD)


def _decide(text: str, *replies: dict, state: PresentationState | None = None):
    llm = ScriptedLLM(replies=[decided(r) for r in replies])
    out = run(
        decide(
            text,
            statement=STATEMENT,
            plan=["Le débit", "Le volume", "La dérivée", "À retenir"],
            step_title="Le volume",
            sentence="On écrit le volume du cône.",
            spec=SPEC,
            llm=llm,
            state=state or _state(),
        )
    )
    return out, llm


# --- 65: the resume ------------------------------------------------------------------------------


def test_an_answer_resumes_unless_a_question_or_a_wait() -> None:
    went, _ = _decide(
        "pourquoi un cône ?", {"dit": "Parce qu'il s'élargit.", "reprise": "attendre"}
    )
    assert went.ok and went.resume == "auto"
    # R49: an answer to his question never ends on a question: taken out, the lesson goes on
    answered, _ = _decide(
        "pourquoi un cône ?", {"dit": "Il s'élargit. Tu vois pourquoi ?", "reprise": "attendre"}
    )
    assert answered.ok and answered.resume == "auto" and "?" not in answered.dit
    # a question asked when he asked nothing: it waits for his answer
    asked, _ = _decide("j'ai fini", {"dit": "Bien. Tu veux vérifier ?", "reprise": "attendre"})
    assert asked.ok and asked.resume == "attendre"
    waits, _ = _decide(
        "attends, je note",
        {"reponse": "taire", "dit": "", "reprise": "hold", "actions": ["pause"]},
    )
    assert waits.ok and waits.resume == "hold"
    # a pause the student never asked for: the lesson goes on
    held, _ = _decide("pourquoi un cône ?", {"dit": "Parce qu'il s'élargit.", "reprise": "hold"})
    assert held.ok and held.resume == "auto"
    # « attends » decided as « auto »: it waits
    auto, _ = _decide("attends deux secondes", {"dit": "D'accord.", "reprise": "auto"})
    assert auto.ok and auto.resume == "hold" and "pause" in auto.actions


@pytest.mark.parametrize(
    ("text", "waits"),
    [("attends", True), ("pause stp", True), ("je note", True), ("pourquoi le cône ?", False)],
)
def test_wait_words(text: str, waits: bool) -> None:
    assert wait_asked(text) is waits


# --- 66: back to a step --------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("text", "step"),
    [
        ("recommence à l'étape 1", 1),
        ("Reprends depuis le début", 1),
        ("reviens à l'étape 2", 2),
        ("on reprend la première étape", 1),
        ("recommence tout", 1),
        ("recommence cette étape", 3),
        ("reviens à la deuxième partie", 2),
        ("reprends l'étape 4", None),  # ahead: the model's change of plan
        ("je comprends pas", None),
        ("reprends", None),
    ],
)
def test_the_step_asked(text: str, step: int | None) -> None:
    assert step_asked(text, 3, 6) == step


def test_going_back_is_said_at_once_never_a_replan_nor_a_question() -> None:
    # the model did as in the test of 10/12: a change of plan after the step (its question asked)
    out, _ = _decide(
        "recommence à l'étape 1",
        {
            "dit": "OK, on reprend la partie 1.",
            "reprise": "replanifier",
            "plan": ["Le débit", "Le volume", "À retenir"],
            "verifie": "",
        },
    )
    assert out.ok and out.back_to == 1 and out.resume == "auto"
    assert out.plan == [] and out.suite == "garder" and not out.skip
    assert out.forme == "orale" and out.said() == "OK, on reprend la partie 1."


def test_the_route_sends_the_step_to_play_again(client) -> None:  # noqa: F811
    from app.routes.generation import _fil

    sid = start(client)
    session, _ = _fil(sid)
    for after in ("s1", "s2"):
        assert client.post(f"/generation/fil/{sid}/suite", json={"after": after}).json()["type"]
    plan = [p.id for p in session.header.plan]
    body = {"after": plan[1], "text": "recommence à l'étape 1", "beat": 0}
    out = client.post(f"/generation/fil/{sid}/intervention", json=body).json()
    assert out["revenir"] == plan[0] and out["plan"] is None
    assert out["decision"]["reprise"] == "auto" and out["verifie"] == ""


# --- 67: the whole board erased ------------------------------------------------------------------


@pytest.mark.parametrize(
    ("text", "all_"),
    [
        ("efface le tableau", True),
        ("efface tout", True),
        ("nettoie le tableau stp", True),
        ("efface le schéma", False),
        ("efface le schéma du tableau", False),
        ("efface le tableau de valeurs", False),
        ("efface tout sauf la formule", False),
    ],
)
def test_wipe_words(text: str, all_: bool) -> None:
    assert wipe_all_asked(text) is all_


def test_erase_the_board_erases_everything_shown_but_the_programme() -> None:
    # the model erased only the figure (as in the test of 10/12)
    one = {"intentions": ["demande_action"], "dit": "J'efface.", "geste": "effacer"}
    out, _ = _decide("efface le tableau", one | {"effacer": ["s1_fig"]})
    assert out.ok and out.wipe and out.erase == ["s1_t", "s1_fig", "s2_eq"]
    assert out.resume == "auto"
    only, _ = _decide("efface le schéma", one | {"effacer": ["s1_fig"]})
    assert only.ok and not only.wipe and only.erase == ["s1_fig"]


# --- 68: another notion -------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("text", "other"),
    [
        ("laisse tomber, passe plutôt à la deuxième loi de Newton", True),
        ("explique plutôt le boosting", True),
        ("explique plutôt avec un schéma", False),
        ("plutôt plus lentement", False),
        ("pourquoi la première loi ?", False),
    ],
)
def test_another_notion_words(text: str, other: bool) -> None:
    assert other_notion_asked(text) is other


def test_another_notion_is_never_put_off_to_another_board() -> None:
    put_off = {
        "intentions": ["hors_sujet"],
        "forme": "recentrer",
        "dit": "Ici c'est la loi 1, la loi 2 sera dans un autre tableau.",
    }
    replan = {
        "intentions": ["demande_action"],
        "reprise": "replanifier",
        "dit": "D'accord, on passe à la deuxième loi de Newton.",
        "plan": ["L'énoncé de la loi 2", "Un exemple", "À retenir"],
        "titre": "La deuxième loi de Newton",
    }
    out, llm = _decide("laisse tomber, passe plutôt à la deuxième loi de Newton", put_off, replan)
    assert out.ok and out.resume == "replanifier" and out.title == "La deuxième loi de Newton"
    assert "autre notion demandée" in llm.requests[1].messages[-1].content  # asked again


def test_the_decision_never_sees_the_rule_of_one_notion() -> None:
    from app.routes.generation import NOTION_STATEMENT

    seen = for_decision(NOTION_STATEMENT.format(notion="La première loi de Newton"))
    assert "seulement elle" not in seen and "ne sont pas expliquées" not in seen
    assert "La première loi de Newton" in seen
    assert "jamais recentrée ni remise à un autre" in INTERVENE_SYSTEM.replace("\n", "")


NOTIONS = ["Première loi de Newton", "Deuxième loi de Newton", "Troisième loi de Newton"]


def test_exam_target_names_another_notion_of_the_page() -> None:
    said = "laisse tomber, passe plutôt à la deuxième loi de Newton"
    assert exam_target("", said, NOTIONS, 0) == 1
    assert exam_target("La deuxième loi de Newton", said, NOTIONS, 0) == 1
    assert exam_target("", "passe plutôt aux lois de Newton", NOTIONS, 0) is None  # unclear
    assert exam_target("", "passe plutôt à la première loi de Newton", NOTIONS, 0) is None


def _exam_start(client, notions: list[str]) -> str:  # noqa: F811
    body = {
        "statement": NOTIONS[0],
        "fil_mode": "interactif",
        "examen": "notion",
        "sujet": "Mécanique",
        "notions": notions,
    }
    with client.stream("POST", "/generation/fil", json=body) as res:
        text = "".join(res.iter_text())
    events = [json.loads(line[5:]) for line in text.splitlines() if line.startswith("data:")]
    return events[0]["id"]


def test_normal_board_another_notion_rewrites_the_same_board(client) -> None:  # noqa: F811
    sid = start(client)
    client.post(f"/generation/fil/{sid}/suite", json={"after": "s1"})
    body = {"after": "s2", "text": "explique plutôt le boosting", "beat": 0}
    out = client.post(f"/generation/fil/{sid}/intervention", json=body).json()
    assert out["decision"]["reprise"] == "replanifier" and out["examen_rang"] is None
    assert out["plan"] and out["plan"].get("titre")


def test_exam_board_another_notion_of_the_page_opens_its_board(client) -> None:  # noqa: F811
    from app.routes.generation import _fil

    sid = _exam_start(client, NOTIONS)
    session, _ = _fil(sid)
    assert session.exam_notions == NOTIONS and session.exam_rank == 0
    client.post(f"/generation/fil/{sid}/suite", json={"after": "s1"})
    text = "laisse tomber, passe plutôt à la deuxième loi de Newton"
    out = client.post(
        f"/generation/fil/{sid}/intervention", json={"after": "s2", "text": text, "beat": 0}
    ).json()
    assert out["examen_rang"] == 1 and out["plan"] is None
    assert out["dit"] == "D'accord, on passe à Deuxième loi de Newton."


# --- 7: the bench of the student's commands -------------------------------------------------------
# Each command, through the simulated model then the code's rules: what the decision carries
# and what the code then does (the browser carries out the fields of the answer).

BENCH = [
    ("efface le tableau", lambda d: d.wipe and "s2_eq" in d.erase and "g_prog" not in d.erase),
    ("efface le schéma", lambda d: not d.wipe),
    ("explique plutôt le boosting", lambda d: d.resume == "replanifier" and d.title),
    ("recommence à l'étape 1", lambda d: d.back_to == 1 and d.resume == "auto"),
    ("reviens en arrière à l'étape 1", lambda d: d.back_to == 1),
    ("montre-moi un schéma du cône", lambda d: d.forme == "tableau"),
    ("plus lentement", lambda d: "ralentir" in d.actions and d.resume == "auto"),
    ("on avance", lambda d: d.skip and d.resume == "auto"),
    ("attends", lambda d: d.resume == "hold"),
]


@pytest.mark.parametrize(("text", "done"), BENCH, ids=[b[0] for b in BENCH])
def test_bench_of_the_students_commands(text: str, done) -> None:
    from app.providers.simulated import SimulatedLLM

    out = run(
        decide(
            text,
            statement=STATEMENT,
            plan=["Le débit", "Le volume", "La dérivée", "À retenir"],
            step_title="Le volume",
            sentence="On écrit le volume du cône.",
            spec=SPEC,
            llm=SimulatedLLM(),
            board=[(v.id, v.sens, v.type) for v in BOARD],
            state=_state(),
        )
    )
    assert out.ok, out.cause
    assert done(out), out


def test_the_decision_carries_the_new_actions() -> None:
    back, _ = _decide("on refait le début", {"dit": "D'accord.", "revenir": 1})
    assert back.ok and back.back_to == 1
    wipe, _ = _decide("tu peux tout enlever", {"dit": "Voilà.", "effacer_tout": True})
    assert wipe.ok and wipe.wipe and wipe.erase == ["s1_t", "s1_fig", "s2_eq"]
    put, _ = _decide("remets-le", {"dit": "Je le remets.", "remettre": True})
    assert put.ok and put.restore
    big, _ = _decide("écris plus gros", {"dit": "Je grossis.", "taille": "plus"})
    assert big.ok and big.size == "plus"
    long, _ = _decide(
        "explique plutôt le boosting",
        {
            "reprise": "replanifier",
            "dit": "D'accord.",
            "plan": [f"Étape {i}" for i in range(1, 9)],
            "titre": "Le boosting",
        },
    )
    assert long.ok and len(long.plan) == 8  # 2 to 8 steps (was 6)
