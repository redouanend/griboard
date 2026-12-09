"""S13ze: an answer that fails after the question was restated is asked once more and logged
with its cause; each sentence of an answer is said once; words possibly misrecognised. Simulated
models only: no paid call."""

import asyncio
import json

from app.generation.judge import (
    INTERVENE_SYSTEM,
    decide,
    decide_stream,
    intervene_message,
    read_decided_why,
    unsaid,
)
from app.providers.llm import LLMResponse, Usage
from app.providers.registry import get_registry
from tests.contract import decided
from tests.test_judge import client  # noqa: F401 - fixture

GOOD = decided(
    forme="orale",
    dit="Oui, sans angle droit le théorème ne marche pas. Il ne vaut que pour un triangle "
    "rectangle.",
    transition="Bon, je reprends.",
)
CUT = GOOD[: GOOD.index("Il ne vaut")]  # the answer stops in the middle of `dit`
ARGS = {
    "statement": "Le théorème de Pythagore",
    "plan": ["Le triangle rectangle"],
    "step_title": "Le triangle rectangle",
    "sentence": "Dans un triangle rectangle…",
}


class _Model:
    """Streams `first` (or raises it); a second call (the retry, whole) gives `second`."""

    def __init__(self, first, second=None) -> None:
        self.first, self.second, self.calls = first, second, 0

    async def stream(self, request):
        self.calls += 1
        if isinstance(self.first, Exception):
            raise self.first
        for i in range(0, len(self.first), 9):
            yield self.first[i : i + 9]
        yield LLMResponse(text=self.first, model="haiku", usage=Usage())

    async def complete(self, request):
        self.calls += 1
        if isinstance(self.second, Exception):
            raise self.second
        return LLMResponse(text=self.second, model="haiku", usage=Usage())


def _stream(llm) -> list:
    async def run() -> list:
        out = []
        async for item in decide_stream(
            "c'est obligatoire l'angle à 90 degrés ?",
            spec=get_registry().get("haiku"),
            llm=llm,
            **ARGS,
        ):
            out.append(item)
        return out

    return asyncio.run(run())


def test_an_answer_cut_after_its_first_sentence_is_asked_once_more() -> None:
    llm = _Model(CUT, GOOD)
    got = _stream(llm)
    kinds = [k for k, _ in got]
    assert kinds.count("debut") == 1  # said once, never again by the retry
    found = got[-1][1]
    assert llm.calls == 2 and found.ok and found.dit.startswith("Oui, sans angle droit")
    assert found.failed is not None and not found.failed.ok
    assert found.failed.cause.startswith("format:")


def test_a_timeout_is_logged_with_its_cause_and_fails_after_two_attempts() -> None:
    llm = _Model(TimeoutError("30 s"), TimeoutError("30 s"))
    found = _stream(llm)[-1][1]
    assert llm.calls == 2 and not found.ok and not found.dit
    assert found.cause == "erreur: TimeoutError: 30 s" and found.failed.cause == found.cause


def test_decide_without_stream_retries_once_too() -> None:
    class Twice:
        calls = 0

        async def complete(self, request):
            Twice.calls += 1
            text = "pas du JSON" if Twice.calls == 1 else GOOD
            return LLMResponse(text=text, model="haiku", usage=Usage())

    found = asyncio.run(decide("x ?", spec=get_registry().get("haiku"), llm=Twice(), **ARGS))
    assert Twice.calls == 2 and found.ok and found.failed.cause.startswith("format:")


def test_a_field_too_long_is_cut_not_refused() -> None:
    long = "Une phrase assez longue pour dépasser. " * 20  # 780 characters
    out, why = read_decided_why(decided(forme="orale", dit=long, raison="x" * 60))
    assert out is not None and why == ""
    assert len(out.dit) <= 600 and out.dit.endswith(".") and len(out.raison) == 40
    out, why = read_decided_why(decided(forme="chantée", dit="la la"))
    assert out is None and why.startswith("format: forme")


def test_each_sentence_is_said_once() -> None:
    said = "Bonne question ! Oui, c'est obligatoire. Sans lui, rien ne marche."
    # the first sentence streamed (with the welcome): only the rest is left
    assert unsaid(said, ["Bonne question ! Oui, c'est obligatoire."]) == "Sans lui, rien ne marche."
    # the welcome was left out of the decision (said just before): the first sentence still goes
    assert unsaid(
        "Oui, c'est obligatoire. Sans lui, rien.", ["Ah ! Oui, c'est   obligatoire."]
    ) == ("Sans lui, rien.")
    # the restated question written again in the answer, a sentence written twice
    assert unsaid("Tu demandes si c'est ça ? Oui. Oui.", ["Tu demandes si c'est ça ?"]) == "Oui."
    assert unsaid("Oui.", []) == "Oui."


def test_the_first_sentence_is_streamed_without_a_welcome() -> None:
    async def run() -> list:
        out = []
        async for item in decide_stream(
            "x ?",
            spec=get_registry().get("haiku"),
            llm=_Model(GOOD),
            openings=["Oui, c'est bien ça."],
            **ARGS,
        ):
            out.append(item)
        return out

    got = dict(asyncio.run(run()))
    assert got["debut"] == "Oui, sans angle droit le théorème ne marche pas."
    assert got["decision"].ok and got["decision"].resume == "auto"


def _lines(client, sid: str, text: str) -> list[dict]:  # noqa: F811
    url = f"/generation/fil/{sid}/intervention/flux"
    with client.stream("POST", url, json={"after": "s1", "text": text}) as res:
        return [json.loads(x) for x in "".join(res.iter_text()).splitlines() if x.strip()]


def test_route_retries_logs_the_cause_and_says_each_sentence_once(
    client,  # noqa: F811
    monkeypatch,
) -> None:
    from app.routes import generation as routes
    from tests.test_judge import start

    sid = start(client)
    spec = get_registry().get("haiku")
    voiced: list[str] = []

    async def spoken(session_id: str, key: str, text: str):
        voiced.append(text)
        return {"url": f"/v/{len(voiced)}", "duration": 1.0, "words": None}

    monkeypatch.setattr(routes, "_spoken", spoken)
    monkeypatch.setattr(routes, "_exchange_model", lambda settings: (spec, _Model(CUT, GOOD)))
    lines = _lines(client, sid, "c'est obligatoire l'angle à 90 degrés ?")
    last = lines[-1]
    assert last["type"] == "intervention" and last["dit"].startswith("Oui, sans angle droit")
    assert last["dit"] != routes.HAND_FAILED
    # the first sentence was streamed by the failed attempt: it is not in the rest's voice
    assert [x["type"] for x in lines].count("debut") == 1
    assert sum("sans angle droit" in t for t in voiced) == 1
    session, generator = routes._fil(sid)
    logged = [(r.attempt, r.outcome, r.escalation_reason) for r in generator.records]
    assert ("intervention:essai_2", "valide", "") in logged
    failed = [x for x in logged if x[0] == "intervention" and x[1] == "echec"]
    assert len(failed) == 1 and failed[0][2].startswith("format:")
    assert session.exchanges == 1

    # two failures: a technical sentence, both logged with their cause; I2: no resume
    broken = _Model(TimeoutError("30 s"), TimeoutError("30 s"))
    monkeypatch.setattr(routes, "_exchange_model", lambda settings: (spec, broken))
    last = _lines(client, sid, "et sinon ?")[-1]
    assert last["dit"] == routes.HAND_FAILED and broken.calls == 2
    assert last["decision"] == {
        "intentions": [],
        "reponse": "",
        "pedagogie": "directe",
        "reprise": "attendre",
        "actions": [],
        "effacer": [],
        "verdict": "",
    }
    assert last["reprise"] == "" and last["suite"] == "garder" and last["plan"] is None
    causes = [r.escalation_reason for r in generator.records if r.outcome == "echec"]
    assert causes.count("erreur: TimeoutError: 30 s") == 2


def test_route_tells_the_browser_when_the_answer_breaks(client, monkeypatch) -> None:  # noqa: F811
    from app.routes import generation as routes
    from tests.test_judge import start

    sid = start(client)

    async def broken(*args, **kwargs):
        raise RuntimeError("boom")

    monkeypatch.setattr(routes, "_answered", broken)
    lines = _lines(client, sid, "Pourquoi on garde ça en tête ?")
    assert lines[-1] == {"type": "error", "reason": "erreur RuntimeError"}
    session, _ = routes._fil(sid)
    assert session.exchanges == 0  # not one of the student's exchanges


def test_misrecognised_words_are_read_as_the_word_of_the_lesson() -> None:
    assert "possiblement mal reconnu" in INTERVENE_SYSTEM
    assert "ressemble au son" in INTERVENE_SYSTEM and "« thé »" not in INTERVENE_SYSTEM
    assert "le thé" in INTERVENE_SYSTEM and "taux" in INTERVENE_SYSTEM
    # what the model needs to read « thé » as « taux »: the sentence being said and the board
    message = intervene_message(
        "c'est quoi le thé ?",
        statement="La dérivée",
        plan=["Le taux d'accroissement"],
        step_title="Le taux d'accroissement",
        sentence="On calcule le taux d'accroissement entre a et a plus h.",
        board=[("t1", "taux d'accroissement", "texte")],
    )
    assert "Phrase que tu disais : On calcule le taux d'accroissement" in message
    assert "taux d'accroissement" in message.split("<eleve>")[0].split("<tableau>")[1]
    assert message.rstrip().endswith("<eleve>\nc'est quoi le thé ?\n</eleve>")
