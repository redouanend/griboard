"""I2: one path of understanding. The contract of the intervention call (the decision first,
checked by the code), silence and pause without resume, the step really begun, no cached
opening, and the latency to the first sentence. Simulated and scripted models only."""

import asyncio
import time

import pytest

from app.generation.judge import (
    INTENTS,
    INTERVENE_SYSTEM,
    contradiction,
    decide,
    decide_stream,
    intervene_message,
    read_decided,
    simulated_decision,
)
from app.generation.presented import PresentationState
from app.providers.registry import get_registry
from app.providers.simulated import ScriptedLLM
from tests.contract import decided
from tests.test_judge import client, start  # noqa: F401 - fixture

ARGS = {"statement": "Le second degré", "plan": ["A", "B"], "step_title": "A", "sentence": "x"}


def _decide(reply: str, text: str = "x"):
    llm = ScriptedLLM(replies=[reply, reply])
    found = asyncio.run(decide(text, spec=get_registry().get("haiku"), llm=llm, **ARGS))
    return found, llm


def test_the_prompt_names_the_whole_contract_and_no_keyword_rule() -> None:
    for word in ("`intentions`", "`reponse`", "`pedagogie`", "`reprise`", "`actions`"):
        assert word in INTERVENE_SYSTEM
    for intent in INTENTS:
        assert f'"{intent}"' in INTERVENE_SYSTEM
    # the decision is asked before the answer
    example = INTERVENE_SYSTEM[INTERVENE_SYSTEM.index('{"intentions"') :]
    assert example.index('"actions"') < example.index('"forme"') < example.index('"dit"')
    # the semantic rules of I1 are gone from the prompt (S10 to S13)
    for gone in ("je suis perdu", "c'est flou", "montre-moi", "Je saurais le refaire", "D'accord"):
        assert gone not in INTERVENE_SYSTEM


@pytest.mark.parametrize(
    "fields, why",
    [
        ({"reponse": "taire", "forme": "tableau", "dit": ""}, "taire avec la forme tableau"),
        ({"dit": ""}, "dit vide"),
        ({"actions": ["pause"], "dit": "Oui."}, "pause avec la reprise auto"),
        ({"actions": ["pause", "continuer"], "reprise": "hold", "dit": "x"}, "actions contraires"),
        ({"actions": ["continuer"], "reprise": "hold", "dit": "x"}, "continuer avec la reprise"),
        ({"actions": ["ralentir", "accelerer"], "dit": "x"}, "actions contraires"),
    ],
)
def test_an_inconsistent_decision_is_refused_by_the_code(fields: dict, why: str) -> None:
    reply = decided(**({"forme": "orale"} | fields))
    out = read_decided(reply)
    assert out is not None and contradiction(out).startswith(why)
    found, llm = _decide(reply)
    # asked twice, then nothing: no action, no resume, nothing said
    assert len(llm.requests) == 2 and not found.ok and found.cause.startswith("contrat:")
    assert found.public() == {
        "intentions": found.intentions,
        "reponse": "",
        "pedagogie": "directe",
        "reprise": "attendre",
        "actions": [],
        "effacer": [],
        "verdict": "",
    }


def test_an_unknown_value_is_refused() -> None:
    assert read_decided(decided(forme="orale", dit="x", actions=["danser"])) is None
    assert read_decided(decided(forme="orale", dit="x", reprise="plus_tard")) is None
    assert read_decided(decided(forme="orale", dit="x", intentions=[])) is None


def test_attends_je_note_is_silent_and_holds_the_lesson() -> None:
    reply = decided(
        intentions=["demande_action"],
        reponse="taire",
        pedagogie="aucune",
        reprise="hold",
        actions=["pause"],
        forme="orale",
        dit="Je t'attends.",
        transition="Je reprends.",
    )
    found, _ = _decide(reply, "Attends, je note.")
    assert found.ok and found.said() == "" and found.reprise == ""
    assert (found.resume, found.actions) == ("hold", ["pause"])
    # the simulated model of the tests does the same
    out = read_decided(simulated_decision("<eleve>\nattends, je note\n</eleve>"))
    assert (out.reponse, out.reprise, out.actions) == ("taire", "hold", ["pause"])


def test_several_intents_in_one_intervention() -> None:
    reply = decided(
        intentions=["question_cours", "demande_action"],
        reprise="attendre",
        actions=["pause", "ralentir"],
        forme="orale",
        dit="Le moins vient du coefficient b.",
    )
    found, _ = _decide(reply, "Attends, pourquoi le moins ? Et parle moins vite.")
    assert found.ok and found.intentions == ["question_cours", "demande_action"]
    assert found.actions == ["pause", "ralentir"] and found.resume == "attendre"
    assert found.reprise == ""  # no « je reprends » while the lesson waits


def test_the_step_asked_is_the_step_really_begun() -> None:
    state = PresentationState(etape=2, etapes=5, titre="Calculer le discriminant")
    message = intervene_message("On est à quelle étape ?", state=state, **ARGS)
    assert "Étape commencée : 2 sur 5 : Calculer le discriminant" in message
    out = read_decided(simulated_decision(message))
    assert out.intentions == ["avancement"] and "étape 2 sur 5" in out.dit


def test_the_first_sentence_waits_for_the_decision() -> None:
    """The first sentence is streamed only once the decision says to answer and resume."""

    async def run(reply: str) -> list:
        llm = ScriptedLLM(replies=[reply])
        spec = get_registry().get("haiku")
        return [k async for k, _ in decide_stream("x", spec=spec, llm=llm, **ARGS)]

    said = decided(forme="orale", dit="On est à la deuxième étape. Elle porte sur delta.")
    assert asyncio.run(run(said)) == ["forme", "debut", "decision"]
    held = decided(reprise="hold", actions=["pause"], reponse="taire", forme="orale", dit="")
    assert asyncio.run(run(held)) == ["forme", "decision"]


def test_latency_to_the_first_sentence_is_not_worse() -> None:
    """Simulated, paced like a fast model: the first informative sentence comes sooner than
    with the contract before I2 (its restated question and welcome came before `dit`)."""
    before = (
        '{"reformule": "Tu te demandes pourquoi on divise par deux, c\'est ça ?", '
        '"forme": "orale", "accueil": "Bonne question !", "dit": "On divise par deux parce '
        'que le triangle est la moitié du rectangle. Regarde.", "montrer": [], "verifie": "", '
        '"reprise": "Je reprends.", "suite": "garder", "plan": [], "raison": ""}'
    )
    after = decided(
        forme="orale",
        dit="On divise par deux parce que le triangle est la moitié du rectangle. Regarde.",
        transition="Je reprends.",
    )
    chars = {
        "before": before.index("rectangle.") + 1,  # characters written up to the 1st sentence
        "after": after.index("rectangle.") + 1,
    }
    assert chars["after"] <= chars["before"]

    async def first(reply: str) -> float:
        llm = ScriptedLLM(ttft_s=0.01, tokens_per_s=4000, replies=[reply])
        t0 = time.monotonic()
        spec = get_registry().get("haiku")
        async for kind, _ in decide_stream("x", spec=spec, llm=llm, **ARGS):
            if kind == "debut":
                return time.monotonic() - t0
        return 99.0

    assert asyncio.run(first(after)) < 1.0


def test_the_route_sends_the_decision_and_says_nothing_for_a_silence(client) -> None:  # noqa: F811
    sid = start(client)
    url = f"/generation/fil/{sid}/intervention"
    body = client.post(url, json={"after": "s1", "text": "Attends, je note."}).json()
    assert body["type"] == "intervention" and body["dit"] == "" and body["voice"] is None
    assert body["reprise"] == "" and body["reprise_voice"] is None
    assert body["decision"]["reprise"] == "hold" and body["decision"]["actions"] == ["pause"]
    assert body["exchanges"] == 0  # a silence is not one of the student's exchanges
    slower = client.post(url, json={"after": "s1", "text": "Plus lentement"}).json()
    assert slower["decision"]["actions"] == ["ralentir"] and slower["dit"] == "Je ralentis."


def test_the_openings_said_are_sent_to_vary_them(client) -> None:  # noqa: F811
    from app.routes import generation as routes

    sid = start(client)
    url = f"/generation/fil/{sid}/intervention"
    client.post(url, json={"after": "s1", "text": "Pourquoi on garde ça en tête ?"})
    session, _ = routes._fil(sid)
    assert session.openings == ["Tu as bien vu : garde-le en tête, ça va servir juste après."]
    client.post(url, json={"after": "s1", "text": "Ok merci"})  # silent: no opening kept
    assert len(session.openings) == 1


def test_the_outputs_unreadable_at_the_measure_of_departure_are_repaired_or_refused() -> None:
    """Measure « départ » (09/12): `forme` left out, `dit` empty for « autrement »."""
    found, _ = _decide(decided(dit="Le discriminant dit combien de solutions il y a."))
    assert found.ok and found.forme == "orale"  # no `forme`: oral, the default
    head = {"intentions": ["incomprehension"], "pedagogie": "autrement"}
    found, _ = _decide(decided(forme="autrement", dit="", **head), "je comprends rien")
    assert found.ok and found.forme == "autrement"  # the mini-step explains
    found, _ = _decide(decided(forme="chantée", dit="la la"))
    assert not found.ok and found.resume == "attendre"  # an unknown form: refused, waits


def test_the_prompt_answers_the_failures_of_the_measure_of_departure() -> None:
    for rule in (
        '`reponse` "taire", `dit` vide',  # acknowledgements
        '"ralentir"',  # the action asked inside a question
        "8 mots au plus",  # lengths
        "confirme sans réserve",  # a right answer confirmed (I3: never « presque »)
        "sans jamais redire ni citer le mot mal reconnu",  # the, paire, saison
        "jamais de toi-même ni pour une réponse courte",  # board chosen too often (R10)
        "ou un simple hors sujet, n'est jamais un refus",
    ):
        assert rule in INTERVENE_SYSTEM
