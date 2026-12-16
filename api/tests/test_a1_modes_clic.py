"""A1: two modes with our names, a click on an element of the board, quick answers. Simulated
models only: no paid call."""

import asyncio
import json

import pytest

from app.generation.judge import INTERVENE_SYSTEM, decide, quick_answers, read_decided_full
from app.generation.presented import LastExchange
from app.generation.referent import about, objectless
from app.providers.registry import get_registry
from app.providers.simulated import ScriptedLLM
from app.routes.generation import FilBody, SuiteBody, mode_value
from tests.contract import decided
from tests.test_judge import client, start  # noqa: F401 - fixture

SPEC = get_registry().get("haiku")
ARGS = {
    "statement": "Le théorème de Pythagore",
    "plan": ["Le triangle rectangle"],
    "step_title": "Le triangle rectangle",
    "sentence": "Dans un triangle rectangle…",
}


def _decision(**fields) -> str:
    return decided(forme="orale", dit="Le côté opposé à l'angle droit.", **fields)


# --- 3. quick answers: the field of the decision ---------------------------------------------


def test_the_contract_asks_for_quick_answers() -> None:
    assert "`reponses_rapides`" in INTERVENE_SYSTEM
    assert '"reponses_rapides": []' in INTERVENE_SYSTEM


def test_quick_answers_are_kept_under_an_open_question() -> None:
    reply = _decision(
        verifie="Comment s'appelle-t-il ?",
        reprise="attendre",
        reponses_rapides=["L'hypoténuse", "La cathète", "Un autre"],
    )
    found = asyncio.run(decide("c'est quoi ?", spec=SPEC, llm=ScriptedLLM(replies=[reply]), **ARGS))
    assert found.ok and found.quick == ["L'hypoténuse", "La cathète"]  # 2 at most


def test_quick_answers_are_checked_by_the_code() -> None:
    long = "Le plus long côté du triangle rectangle"  # 39 characters: left out, never cut
    assert quick_answers([long, "  L'hypoténuse ", "l'hypoténuse", ""], "Lequel ?") == [
        "L'hypoténuse"
    ]
    assert quick_answers(["Oui", "Non"], "Voilà, c'est le côté opposé.") == []  # no question


def test_no_quick_answers_without_a_question_or_off_the_oral_form() -> None:
    plain = _decision(reponses_rapides=["Oui", "Non"])
    found = asyncio.run(decide("et ça ?", spec=SPEC, llm=ScriptedLLM(replies=[plain]), **ARGS))
    assert found.ok and found.quick == []
    board = decided(
        forme="tableau", dit="Je te le montre au tableau ?", reponses_rapides=["Oui", "Non"]
    )
    found = asyncio.run(decide("montre", spec=SPEC, llm=ScriptedLLM(replies=[board]), **ARGS))
    assert found.quick == []


def test_quick_answers_are_optional_and_typed() -> None:
    out, why, notes = read_decided_full(_decision())
    assert out is not None and out.reponses_rapides == [] and not why and not notes
    out, why, _ = read_decided_full(_decision(reponses_rapides="Oui"))
    assert out is None and why.startswith("format: reponses_rapides")
    out, why, _ = read_decided_full(_decision(reponses_rapides=["a", "b", "c", "d"]))
    assert out is not None and out.reponses_rapides == ["a", "b"]


def test_the_route_sends_the_quick_answers(client) -> None:  # noqa: F811
    sid = start(client)
    assert client.post(f"/generation/fil/{sid}/suite", json={"after": "s1"}).json()["type"]
    out = client.post(
        f"/generation/fil/{sid}/main", json={"after": "s1", "text": "Pourquoi ?"}
    ).json()
    assert out["type"] == "intervention" and isinstance(out["reponses_rapides"], list)


# --- 1. the two modes: our names over the same values ---------------------------------------


@pytest.mark.parametrize(
    ("value", "mode"),
    [
        ("interactif", "interactif"),
        ("expose", "expose"),
        ("participe", "interactif"),
        ("Je participe", "interactif"),
        ("ecoute", "expose"),
        ("J'écoute", "expose"),
    ],
)
def test_the_old_and_new_names_of_the_modes(value: str, mode: str) -> None:
    assert FilBody(statement="x", fil_mode=value).fil_mode == mode
    assert SuiteBody(after="s1", mode=value).mode == mode


def test_an_unknown_mode_is_still_refused() -> None:
    assert mode_value("pas_a_pas") == "pas_a_pas"
    with pytest.raises(ValueError):
        FilBody(statement="x", fil_mode="pas_a_pas")


# --- 2. a click on an element: it is the anchor of the answer --------------------------------


def _drawn(client, sid: str) -> list[str]:  # noqa: F811
    state = client.get(f"/generation/fil/{sid}").json()
    return [
        a["el"]["id"]
        for s in state["steps"]
        for b in s["beats"]
        for a in b.get("do", [])
        if a.get("do") == "draw"
    ]


@pytest.mark.parametrize("action", ["exemple", "simple"])
def test_the_element_clicked_is_the_anchor_of_the_zone(client, action: str) -> None:  # noqa: F811
    from app.routes.generation import _FIL

    sid = start(client)
    drawn = _drawn(client, sid)
    assert client.post(f"/generation/fil/{sid}/suite", json={"after": "s1"}).json()["type"]
    target = drawn[-1]  # the last element written, whatever its words
    body = {
        "after": "s1",
        "action": action,
        "block": target,
        "cible": {"id": target, "texte": "un texte du tableau"},
    }
    out = client.post(f"/generation/fil/{sid}/bloc", json=body).json()
    assert out["forme"] == "tableau" and out["near"] == target
    mini = client.get(f"/generation/fil/{sid}/intervention/etape").json()
    assert mini["type"] == "step"
    titles = {"exemple": "Montre un exemple", "simple": "Encore plus simple"}
    assert titles[action] in [p["title"] for p in mini["plan"]]
    session = _FIL[sid][0]
    assert session.anchors[mini["step"]["id"]] == target
    # an intervention: the student's words name the element (data)
    asked = [e for e in session.events if e.kind == "question"]
    assert asked and "un texte du tableau" in asked[-1].text


def test_explain_this_counts_as_a_turn_of_the_referent(client) -> None:  # noqa: F811
    from app.routes.generation import _FIL

    sid = start(client)
    drawn = _drawn(client, sid)
    assert client.post(f"/generation/fil/{sid}/suite", json={"after": "s1"}).json()["type"]
    body = {"after": "s1", "action": "expliquer", "block": drawn[0]}
    out = client.post(f"/generation/fil/{sid}/bloc", json=body).json()
    assert out["forme"] == "tableau"  # R49: always shown on the board
    assert _FIL[sid][0].referent.get("turns", 0) == 1


# --- 4. the raised hand: three sends about what was just said ---------------------------------


@pytest.mark.parametrize("heard", ["J'ai pas compris", "Va plus loin", "Un exemple ?"])
def test_the_sends_of_the_raised_hand_refer_to_the_last_answer(heard: str) -> None:
    assert objectless(heard)
    last = LastExchange(
        eleve="pourquoi ?", tuteur="Parce que…", objet="l'angle", forme="orale", tours=1
    )
    assert about(heard, "", last) == "reponse"
    assert about(heard, "", None) == "etape"  # nothing said just before: the step (R30)


def test_a_question_with_its_own_object_is_not_a_quick_send() -> None:
    assert not objectless("Un exemple de limite ?")
    assert not objectless("j'ai pas compris la tangente")


def test_the_prompt_json_is_still_valid() -> None:
    start_at = INTERVENE_SYSTEM.rindex('{"intentions"')
    json.loads(INTERVENE_SYSTEM[start_at:])
