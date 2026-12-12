"""R29 (banc réel R28 du 12/12 à 2 h): a request with two meanings is not a misheard word,
decisions repaired by the code instead of asked again, « On attend. » taken out of a real
answer, and the control behind each decision asked again named. No real call (scripted)."""

from __future__ import annotations

import asyncio
import io

from app.generation import banc_interventions as banc
from app.generation import demandes, traces
from app.generation.judge import (
    REPAIR_WAIT_SAID,
    REPAIR_WAITS,
    contradiction,
    decide,
    decide_stream,
    mended,
    misheard,
    read_decided,
)
from app.providers.simulated import ScriptedLLM
from tests.contract import decided
from tests.test_judge import SPEC, STATEMENT, client, start  # noqa: F401 - fixture

run = asyncio.run
DIVIDE = "attends j'ai pas compris pourquoi on divise par h"
ARGS = dict(
    statement=STATEMENT,
    plan=banc.PLAN,
    step_title=banc.PLAN[1],
    sentence=banc.SAID[-1],
    spec=SPEC,
)


# --- 1. « la dérivée double »: asked back, never taken for a misheard word ---------------------


def test_a_question_of_precision_may_name_the_students_words() -> None:
    out = read_decided(
        decided(
            reponse="preciser",
            reprise="attendre",
            compris="explique-moi la dérivée seconde",
            dit="Tu veux la dérivée seconde, ou la dérivée de la fonction double ?",
            reponses_rapides=["La dérivée seconde", "La fonction double"],
        )
    )
    assert misheard("explique-moi la dérivée double", out.compris) == ["double"]
    assert demandes.asks_back(out)
    assert contradiction(out, banc.base_state(), "explique-moi la dérivée double") == ""
    # an answer that guesses and repeats the misheard word is still refused
    guess = out.model_copy(
        update={"reponse": "repondre", "reponses_rapides": [], "dit": "La dérivée double, c'est…"}
    )
    assert "mot mal reconnu" in contradiction(guess, banc.base_state(), "la dérivée double")


def test_misheard_needs_a_word_put_in_its_place() -> None:
    # `compris` that only drops words, or another form of the same word: nothing misheard
    assert misheard(DIVIDE, "Pourquoi on divise par h ?") == []
    assert misheard("je sais pas", "il ne sait pas") == []
    assert misheard("attends c'est quoi le thé", "attend c'est quoi le taux") == ["the"]
    assert misheard("C'est quoi le thé ?", "C'est quoi le taux ?") == ["the"]


def test_the_real_double_derivative_is_decided_at_the_first_call() -> None:
    results = run(banc.run(only="r29-", out=io.StringIO()))
    assert len(results) == 5
    assert all(not bad for _, bad, _ in results), [(c.name, bad) for c, bad, _ in results if bad]


# --- 2. repaired by the code instead of asked again -----------------------------------------


def test_a_question_with_resume_auto_waits_without_a_second_call() -> None:
    llm = ScriptedLLM(
        replies=[
            decided(
                intentions=["reponse_eleve"],
                dit="Pas de souci. Commence par f(3) et f(1) : combien vaut leur écart ?",
                reprise="auto",
                transition="On reprend.",
                verdict="faux",
            )
        ]
    )
    state = banc.base_state(question=banc.QUESTION)
    found = run(decide("je sais pas", llm=llm, state=state, **ARGS))
    assert found.ok and found.failed is None and len(llm.requests) == 1
    assert found.resume == "attendre" and found.reprise == ""
    assert found.repairs == [REPAIR_WAITS]


def test_what_is_never_repaired() -> None:
    # a step cut (« inutile ») or « continuer » with a question: still refused
    out = read_decided(decided(dit="On saute. Tu vois ?", inutile=True))
    assert mended(out)[1] == [] and contradiction(out).startswith("question posée")
    plain = read_decided(decided(dit="Le taux, c'est la pente."))
    assert mended(plain) == (plain, [])


def test_an_open_question_of_precision_needs_no_quick_answers() -> None:
    open_ask = read_decided(
        decided(reponse="preciser", reprise="attendre", dit="Qu'est-ce qui te bloque ?")
    )
    assert demandes.quick_ask_error(open_ask) == ""
    choice = open_ask.model_copy(update={"dit": "Le calcul, ou la formule ?"})
    assert demandes.quick_ask_error(choice).startswith("question de précision sans ses 2")


def test_a_pause_never_silences_a_question() -> None:
    out = read_decided(
        decided(
            intentions=["incomprehension"],
            reponse="taire",
            dit="",
            actions=["pause"],
            reprise="hold",
        )
    )
    assert contradiction(out, None, DIVIDE).startswith("taire pour une vraie phrase")
    for alone in ("attends", "attends, je note", "pause"):
        assert contradiction(out, None, alone) == ""
    assert demandes.asks_something("stop, c'est quoi h ?")
    assert not demandes.asks_something("attends deux secondes")


# --- 3. « On attend. » before a real answer ---------------------------------------------------


def test_on_attend_is_taken_out_of_a_real_answer() -> None:
    for said in ("On attend.", "D'accord, j'attends.", "Ok, on fait une pause !"):
        assert demandes.wait_said(said), said
    assert not demandes.wait_said("On attend que h tende vers zéro.")
    out = read_decided(
        decided(
            intentions=["incomprehension"],
            reprise="attendre",
            dit="On attend. Diviser par h, c'est calculer une pente.",
        )
    )
    fixed, repairs = mended(out, DIVIDE)
    assert fixed.dit == "Diviser par h, c'est calculer une pente." and repairs == [REPAIR_WAIT_SAID]
    alone = out.model_copy(update={"dit": "On attend."})  # only the wait: kept
    assert mended(alone, "attends")[0].dit == "On attend."


def test_on_attend_is_never_said_early() -> None:
    reply = decided(
        intentions=["incomprehension"],
        reprise="attendre",
        dit="On attend. Diviser par h, c'est calculer une pente.",
        cible="Pourquoi on divise par h ?",
    )

    async def items() -> list:
        llm = ScriptedLLM(replies=[reply])
        return [x async for x in decide_stream(DIVIDE, llm=llm, state=banc.base_state(), **ARGS)]

    seen = run(items())
    early = [v for k, v in seen if k == "debut"]
    assert all("attend" not in v.casefold() for v in early)
    final = seen[-1][1]
    assert final.ok and final.dit.startswith("Diviser par h")


# --- 4. the control behind each decision asked again ------------------------------------------


def test_the_control_is_named() -> None:
    assert traces.control_of("contrat: taire pour une vraie phrase : réponds-lui") == (
        "demandes.silence_error"
    )
    assert traces.control_of(
        "contrat: dit redit le mot mal reconnu que `compris` corrige : nomme le mot de la leçon"
    ) == ("judge.misheard")
    assert traces.control_of("format: reprise inconnue") == "format"
    assert traces.control_of("contrat: autre chose : détail") == "autre chose"


def test_the_bench_and_the_cost_say_which_control(client) -> None:  # noqa: F811
    out = io.StringIO()
    run(banc.run(only="r28-jamais-taire", out=out))
    text = out.getvalue()
    assert "(redemandée : demandes.silence_error)" in text
    assert "r28-jamais-taire redemandée par demandes.silence_error" in text

    from app.routes.generation import _fil

    sid = start(client)
    session, _ = _fil(sid)
    retry = {"controle": "demandes.silence_error", "cause": "contrat: taire…"}
    session.interventions.append({"step": "s1", "redemande": retry, "reparations": []})
    session.interventions.append({"step": "s1", "redemande": None, "reparations": [REPAIR_WAITS]})
    session.interventions.append({"step": "s1", "redemande": retry})
    cost = client.get(f"/generation/fil/{sid}/cout").json()
    assert cost["redemandes"] == {"demandes.silence_error": 2}
    assert cost["interventions"][-3]["redemande"]["controle"] == "demandes.silence_error"
