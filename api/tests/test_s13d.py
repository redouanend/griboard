"""S13d: the tutor reacts like a teacher to an intervention (a welcome never said just before,
the answer, a check, a transition back to the lesson); Gribou no longer reacts (test_s12b);
« Tu as une question ? » cached for a raised hand. Simulated and scripted models only."""

import asyncio
import json

from app.generation.judge import INTERVENE_SYSTEM, JUDGE_SYSTEM, decide, intervene_message
from app.generation.prompts import FIL_ASK
from app.providers.simulated import ScriptedLLM
from app.voice.tutors import SITUATIONS, get_tutors
from tests.test_judge import SPEC, STATEMENT, client, start  # noqa: F401 - fixture

run = asyncio.run


def _decide(reply: dict, welcomes: list[str] | None = None):
    llm = ScriptedLLM(replies=[json.dumps(reply, ensure_ascii=False)])
    out = run(
        decide(
            "Pourquoi on dérive ?",
            statement=STATEMENT,
            plan=["Le débit"],
            step_title="Le débit",
            sentence="On dérive le volume.",
            spec=SPEC,
            llm=llm,
            welcomes=welcomes,
        )
    )
    return out, llm.requests[0].messages[0].content


def test_the_prompts_ask_for_a_teacher() -> None:
    for word in ("`accueil`", "`verifie`", "`reprise`", "reprenant ses mots", "<accueils>"):
        assert word in INTERVENE_SYSTEM
    assert "précis sur ce qui ne va pas" in JUDGE_SYSTEM
    assert "C'est plus clair ?" in FIL_ASK and "{" not in FIL_ASK.replace("{{", "").replace(
        "}}", ""
    ).replace("{after}", "").replace("{text}", "").replace("{hint}", "").replace("{expect}", "")


def test_welcome_answer_check_and_transition() -> None:
    reply = {
        "forme": "orale",
        "accueil": "Bonne question !",
        "dit": "Tu demandes pourquoi on dérive : pour avoir la vitesse.",
        "verifie": "C'est plus clair ?",
        "reprise": "Bon, je reprends : on parlait du débit.",
        "suite": "garder",
    }
    out, message = _decide(reply, welcomes=["Ah, je vois."])
    assert out.said() == (
        "Bonne question ! Tu demandes pourquoi on dérive : pour avoir la vitesse. "
        "C'est plus clair ?"
    )
    assert out.reprise == "Bon, je reprends : on parlait du débit."
    assert "<accueils>\n- Ah, je vois.\n</accueils>" in message


def test_never_the_same_welcome_twice_in_a_row_and_no_check_on_the_board() -> None:
    reply = {
        "forme": "tableau",
        "accueil": "Bonne question !",
        "dit": "Je te montre.",
        "verifie": "Ça va ?",
        "reprise": "Je reprends.",
        "suite": "garder",
    }
    out, _ = _decide(reply, welcomes=["Bonne question !"])
    assert out.accueil == "" and out.verifie == "" and out.said() == "Je te montre."
    # an old answer without the new fields is still read
    old, _ = _decide({"forme": "orale", "dit": "Oui.", "suite": "garder"})
    assert old.ok and old.said() == "Oui." and old.reprise == ""


def test_the_welcomes_are_kept_in_the_message() -> None:
    m = intervene_message(
        "x",
        statement="s",
        plan=[],
        step_title="",
        sentence="",
        welcomes=[f"w{i}" for i in range(9)],
    )
    assert "- w3" in m and "- w2" not in m  # the last six


def test_route_says_the_welcome_check_and_transition(client) -> None:  # noqa: F811
    sid = start(client)
    url = f"/generation/fil/{sid}/intervention"
    first = client.post(url, json={"after": "s1", "text": "Ah d'accord", "sentence": "On voit"})
    body = first.json()
    assert body["dit"].startswith("Bonne question !") and body["verifie"] == "C'est plus clair ?"
    assert body["dit"].endswith("C'est plus clair ?")
    assert body["reprise"].startswith("Bon, je reprends") and "reprise_voice" in body
    second = client.post(url, json={"after": "s1", "text": "Ah oui", "sentence": "On voit"})
    assert not second.json()["dit"].startswith("Bonne question !")  # varied


def test_the_raised_hand_question_is_cached_for_the_four_tutors() -> None:
    assert "question" in SITUATIONS
    for t in get_tutors().tutors.values():
        assert len(t.relances["question"]) >= 3
