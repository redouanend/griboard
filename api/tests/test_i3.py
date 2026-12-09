"""I3: what is announced is done, counted right, said right. The state presented gives what
the code computes (steps left with their titles, the element being written apart from the
last one finished, the code's verdict); the contract refuses an action announced and not
carried, a question asked followed by a resume, and a verdict contrary to the code's.
Simulated and scripted models only."""

import asyncio

import pytest

from app.generation.judge import (
    INTERVENE_SYSTEM,
    asks,
    contradiction,
    decide,
    read_decided,
)
from app.generation.presented import PresentationState, Shown, Visible, present, render
from app.providers.registry import get_registry
from app.providers.simulated import ScriptedLLM
from tests.contract import decided
from tests.test_judge import client, start  # noqa: F401 - fixture

PLAN = [("s1", "Identifier a, b et c"), ("s2", "Calculer le discriminant"), ("s3", "Conclure")]
BOARD = [
    Visible(id="b13", type="formule", sens="\\Delta = b^2 - 4ac"),
    Visible(id="b14", type="formule", sens="\\Delta = (-5)^2 - 4 \\times 1 \\times 6"),
]
STATE = PresentationState(etape=2, etapes=3, titre="Calculer le discriminant", tableau=BOARD)
ARGS = {"statement": "Le second degré", "plan": ["A", "B"], "step_title": "A", "sentence": "x"}


# --- 2. counted right, nothing invented ---------------------------------------------------


def test_the_state_gives_the_steps_left_with_their_titles_and_the_element_being_written():
    state = present(
        plan=PLAN,
        after="s2",
        shown=Shown(en_cours="b14", fini="b13"),
        board=[(v.id, v.sens, v.type) for v in BOARD],
        events=[],
        attempts=[],
        verdict="juste",
    )
    assert state.restantes == ["Conclure"] and state.fini == "b13" and state.verdict == "juste"
    text = render(state)
    assert "Étape commencée : 2 sur 3 : Calculer le discriminant" in text
    assert "Étapes restantes après celle-ci : 1 (« Conclure »)" in text
    assert "Élément en cours d'écriture au tableau : b14 (\\Delta = (-5)^2" in text
    assert "Dernier élément fini au tableau : b13 (\\Delta = b^2 - 4ac)" in text
    assert "Verdict de sa réponse, déjà établi par le code : juste" in text
    last = render(present(plan=PLAN, after="s3", shown=None, board=[], events=[], attempts=[]))
    assert "Étapes restantes après celle-ci : aucune (c'est la dernière)" in last
    # an unknown verdict is dropped, an old browser (no `fini`) still works
    assert present(plan=PLAN, after="s1", shown=None, board=[], events=[], attempts=[],
                   verdict="bof").verdict == ""  # fmt: skip
    assert Shown.model_validate({"en_cours": "b14"}).fini == ""


def test_the_prompt_asks_to_take_the_computed_state_and_answer_course_questions():
    for rule in (
        "étapes restantes avec leurs titres",
        "sans les recompter",
        "ni couleur",
        "même si la notion vient plus tard",
        "jamais le silence",
        "ne qualifie jamais sa question",
    ):
        assert rule in INTERVENE_SYSTEM


# --- 1. what is announced is done ---------------------------------------------------------


@pytest.mark.parametrize(
    "fields, why",
    [
        ({"geste": "effacer", "dit": "Je l'efface."}, "effacer annoncé sans élément"),
        ({"effacer": ["b14"], "dit": "Voilà."}, "éléments à effacer avec le geste aucun"),
        ({"geste": "effacer", "effacer": ["zz"], "dit": "Je l'efface."}, "effacer un élément"),
        ({"geste": "ecrire", "dit": "Je l'écris."}, "écrire annoncé avec la forme orale"),
        ({"forme": "tableau", "geste": "ecrire", "dit": "Je dessine."}, "tableau sans ce qu"),
        (
            {"forme": "tableau", "geste": "effacer", "effacer": ["b14"], "ecrire": "x", "dit": "x"},
            "effacer avec la forme tableau",
        ),
        ({"reponse": "taire", "dit": "", "geste": "effacer", "effacer": ["b14"]}, "taire avec"),
    ],
)
def test_an_action_announced_and_not_carried_is_refused(fields: dict, why: str) -> None:
    out = read_decided(decided(**({"forme": "orale"} | fields)))
    assert out is not None and contradiction(out, STATE).startswith(why)


def test_an_action_carried_is_accepted_and_given_to_the_browser() -> None:
    erase = read_decided(
        decided(forme="orale", dit="Je l'efface.", geste="effacer", effacer=["b14"])
    )
    draw = read_decided(
        decided(forme="tableau", dit="Je le dessine.", geste="ecrire", ecrire="Le patron du cône.")
    )
    assert contradiction(erase, STATE) == "" and contradiction(draw, STATE) == ""
    llm = ScriptedLLM(
        replies=[decided(forme="orale", dit="Je l'efface.", geste="effacer", effacer=["b14"])]
    )
    found = asyncio.run(
        decide("Efface", spec=get_registry().get("haiku"), llm=llm, state=STATE, **ARGS)
    )
    assert found.ok and found.erase == ["b14"] and found.public()["effacer"] == ["b14"]


def test_a_refused_decision_is_asked_again_once_with_its_reason() -> None:
    bad = decided(forme="orale", dit="Je l'écris au tableau.", geste="ecrire")
    good = decided(forme="tableau", dit="Je l'écris.", geste="ecrire", ecrire="(-5)² = 25")
    llm = ScriptedLLM(replies=[bad, good])
    found = asyncio.run(
        decide("Écris-le", spec=get_registry().get("haiku"), llm=llm, state=STATE, **ARGS)
    )
    assert found.ok and found.forme == "tableau" and found.write == "(-5)² = 25"
    assert found.failed is not None and found.failed.cause.startswith("contrat: écrire annoncé")
    again = llm.requests[1].messages[-1].content
    assert "refusée par le système : écrire annoncé" in again
    assert "refusée" not in llm.requests[0].messages[-1].content


def test_wanting_another_start_rewrites_the_plan_in_the_prompt() -> None:
    assert '`reprise` "replanifier", avec `plan`' in INTERVENE_SYSTEM


# --- 3. said right ------------------------------------------------------------------------


@pytest.mark.parametrize(
    "fields",
    [
        {"dit": "Factoriser marche aussi. Tu vois les deux racines ?"},
        {"dit": "Oui.", "verifie": "C'est plus clair ?"},
        {"reponse": "preciser", "dit": "Tu parles de quel calcul ?"},
    ],
)
def test_a_question_asked_waits_for_the_answer(fields: dict) -> None:
    out = read_decided(decided(forme="orale", **fields))
    assert out is not None and asks(out)
    assert contradiction(out).startswith("question posée avec la reprise auto")
    waits = read_decided(decided(forme="orale", reprise="attendre", **fields))
    assert contradiction(waits) == ""
    # a question in the middle of the answer is not one asked to the student
    mid = read_decided(decided(forme="orale", dit="Pourquoi ? Parce que b vaut moins cinq."))
    assert not asks(mid) and contradiction(mid) == ""


def test_the_verdict_of_the_code_is_kept() -> None:
    known = STATE.model_copy(update={"verdict": "juste"})
    head = {"forme": "orale", "intentions": ["reponse_eleve"]}
    wrong = read_decided(decided(dit="Oui, presque.", verdict="presque", **head))
    missing = read_decided(decided(dit="Oui.", **head))
    right = read_decided(decided(dit="Oui, c'est exact.", verdict="juste", **head))
    assert contradiction(wrong, known) == "verdict presque au lieu de juste (jugement du code)"
    assert contradiction(missing, known).startswith("verdict absent")
    assert contradiction(right, known) == "" and contradiction(wrong, STATE) == ""


def test_route_judges_the_spoken_answer_by_code_and_erases(client) -> None:  # noqa: F811
    from app.routes import generation as routes

    sid = start(client)
    for after in ("s1", "s2"):
        assert client.post(f"/generation/fil/{sid}/suite", json={"after": after}).json()["type"]
    session, _ = routes._fil(sid)
    ask = session.find_step("s3").question.ask
    url = f"/generation/fil/{sid}/intervention"
    body = {"after": "s3", "text": "b", "sentence": "À toi.", "etat": {"question": ask}}
    out = client.post(url, json=body).json()
    assert out["decision"]["verdict"] == "juste" and out["dit"].startswith("Oui, c'est exact")
    # another question pending (a check of the tutor): no verdict of the code
    other = client.post(url, json=body | {"etat": {"question": "C'est plus clair ?"}}).json()
    assert other["decision"]["verdict"] == ""
    board = [{"id": "f1", "texte": "V = \\pi r^2 h / 3", "type": "formule"}]
    gone = client.post(
        url,
        json={
            "after": "s3",
            "text": "Efface la dernière ligne",
            "tableau": board,
            "etat": {"fini": "f1"},
        },  # fmt: skip
    ).json()
    assert gone["effacer"] == ["f1"] and gone["decision"]["effacer"] == ["f1"]
