"""S13d: the tutor reacts like a teacher to an intervention (a welcome never said just before,
the answer, a check, a transition back to the lesson); Gribou no longer reacts (test_s12b);
« Tu as une question ? » cached for a raised hand. Simulated and scripted models only."""

import asyncio

from app.generation.judge import INTERVENE_SYSTEM, JUDGE_SYSTEM, decide, intervene_message
from app.generation.prompts import FIL_ASK
from app.providers.simulated import ScriptedLLM
from app.voice.tutors import SITUATIONS, get_tutors
from tests.contract import decided
from tests.test_judge import SPEC, STATEMENT, client, start  # noqa: F401 - fixture

run = asyncio.run


def _decide(reply: dict, openings: list[str] | None = None):
    llm = ScriptedLLM(replies=[decided(reply)])
    out = run(
        decide(
            "Pourquoi on dérive ?",
            statement=STATEMENT,
            plan=["Le débit"],
            step_title="Le débit",
            sentence="On dérive le volume.",
            spec=SPEC,
            llm=llm,
            openings=openings,
        )
    )
    return out, llm.requests[0].messages[0].content


def test_the_prompts_ask_for_a_teacher() -> None:
    # I2: no welcome nor restated question any more: the answer, a check, a transition
    for word in ("`verifie`", "`transition`", "<ouvertures>", "pas d'introduction"):
        assert word in INTERVENE_SYSTEM
    assert "`accueil`" not in INTERVENE_SYSTEM and "`reformule`" not in INTERVENE_SYSTEM
    assert "précis sur ce qui ne va pas" in JUDGE_SYSTEM
    assert "C'est plus clair ?" in FIL_ASK and "{" not in FIL_ASK.replace("{{", "").replace(
        "}}", ""
    ).replace("{after}", "").replace("{text}", "").replace("{hint}", "").replace("{expect}", "")


def test_answer_check_and_transition() -> None:
    reply = {
        "forme": "orale",
        "dit": "On dérive pour avoir la vitesse.",
        "verifie": "C'est plus clair ?",
        "reprise": "attendre",  # I3: a question asked waits for the answer
        "transition": "Bon, je reprends : on parlait du débit.",
    }
    out, message = _decide(reply, openings=["Le débit se lit sur la courbe."])
    # R49: an answer to his question never ends on a check: taken out, the lesson goes on
    assert out.said() == "On dérive pour avoir la vitesse."
    assert out.ok and out.resume == "auto" and out.reprise.startswith("Bon, je reprends")
    told, _ = _decide({"forme": "orale", "dit": "On dérive.", "transition": "Bon, je reprends."})
    assert told.reprise == "Bon, je reprends."
    assert "<ouvertures>\n- Le débit se lit sur la courbe.\n</ouvertures>" in message


def test_no_check_on_the_board_and_no_transition_when_the_lesson_waits() -> None:
    reply = {"forme": "tableau", "dit": "Je te montre.", "verifie": "Ça va ?", "ecrire": "x"}
    out, _ = _decide(reply | {"transition": "Je reprends."})
    assert out.verifie == "" and out.said() == "Je te montre."
    held, _ = _decide(
        {"forme": "orale", "dit": "Oui.", "transition": "Je reprends."},
    )
    assert held.reprise == "Je reprends."
    wait, _ = _decide(
        {
            "forme": "orale",
            "dit": "Prends ton temps : tu veux que je le redise ?",
            "reprise": "attendre",
            "transition": "Je reprends.",
        }
    )
    assert wait.ok and wait.resume == "attendre" and wait.reprise == ""
    # R10 (feedback 65): « attendre » with no question to the student: the lesson goes on
    went, _ = _decide({"forme": "orale", "dit": "Prends ton temps.", "reprise": "attendre"})
    assert went.ok and went.resume == "auto"


def test_the_last_openings_are_kept_in_the_message() -> None:
    m = intervene_message(
        "x",
        statement="s",
        plan=[],
        step_title="",
        sentence="",
        openings=[f"w{i}" for i in range(9)],
    )
    assert "- w5" in m and "- w4" not in m  # the last four


def test_route_says_the_answer_check_and_transition(client) -> None:  # noqa: F811
    sid = start(client)
    url = f"/generation/fil/{sid}/intervention"
    first = client.post(url, json={"after": "s1", "text": "Ah d'accord", "sentence": "On voit"})
    body = first.json()
    assert body["verifie"] == "C'est plus clair ?" and body["dit"].endswith("C'est plus clair ?")
    assert not body["dit"].startswith("Bonne question")  # I2: no generic opening
    # I3: a check asked: the lesson waits for the answer, no « je reprends »
    assert body["reprise"] == "" and "reprise_voice" in body
    assert body["decision"]["reprise"] == "attendre" and body["decision"]["reponse"] == "repondre"


def test_the_raised_hand_question_is_cached_for_the_four_tutors() -> None:
    assert "question" in SITUATIONS
    for t in get_tutors().tutors.values():
        assert len(t.relances["question"]) >= 3
