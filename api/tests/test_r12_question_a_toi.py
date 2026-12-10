"""R12 (essai du 10/12 19 h 44, point 78): a question typed in the answer box of « À toi » is
answered as a question (never judged), unless it holds the expected answer or an answer of the
expected form (« c'est la A ? », « 55 % ? »). No real call: the code decides before any model."""

from __future__ import annotations

import pytest

from app.generation.judge import holds_answer, typed_question
from app.scenario.models import Question
from tests.test_judge import client, start  # noqa: F401 - fixture


def q(answer: dict, choices: list[str] | None = None, ask: str = "Est-il utile ?") -> Question:
    return Question.model_validate(
        {
            "ask": ask,
            "answer": answer,
            "choices": choices,
            "hints": ["Compare au hasard."],
            "solution": [{"say": "Oui, s'il fait mieux que le hasard."}],
        }
    )


USEFUL = q(
    {"type": "choice", "index": 0},
    ["Oui, s'il fait mieux que le hasard", "Non, il faut au moins 90 %", "On ne peut pas savoir"],
    "Un modèle qui réussit 55 % des cas est-il utile ?",
)
RATE = q({"type": "number", "value": 55, "tol": 0.5, "unit": "%"}, ask="Quel taux de réussite ?")
DERIVATIVE = q({"type": "expr", "value": "2*x"}, ask="Que vaut la dérivée de x^2 ?")
WORD = q({"type": "text", "criteria": ["la variance"]}, ask="Que réduit le bagging ?")


@pytest.mark.parametrize(
    "question, text",
    [
        (USEFUL, "pourquoi un modèle à 55 % suffit ?"),  # the case of the test (point 78)
        (USEFUL, "Pourquoi un modèle à 55 % suffit"),  # an interrogative opening, no « ? »
        (USEFUL, "c'est quoi le hasard ici ?"),
        (USEFUL, "comment on compare au hasard"),
        (RATE, "pourquoi on divise par le nombre total ?"),
        (RATE, "il y a combien de cas en tout ?"),  # ends on « ? », no answer of the form
        (DERIVATIVE, "tu peux rappeler la règle de la puissance ?"),
        (WORD, "ça veut dire quoi variance ?"),
        (WORD, "est-ce que ça marche aussi pour les forêts ?"),
        (RATE, "pourquoi 30 % ne suffit pas ?"),  # a number, but not the one expected
    ],
)
def test_questions_are_not_judged(question: Question, text: str) -> None:
    assert typed_question(question, text)


@pytest.mark.parametrize(
    "question, text",
    [
        (USEFUL, "c'est la A ?"),  # the right choice, with a « ? » of doubt
        (USEFUL, "c'est la B ?"),  # a wrong choice: still an answer, judged
        (USEFUL, "est-ce que c'est la C ?"),
        (USEFUL, "Oui, s'il fait mieux que le hasard ?"),
        (USEFUL, "pourquoi oui, s'il fait mieux que le hasard ?"),  # holds the right choice
        (RATE, "55 % ?"),
        (RATE, "c'est 54 ?"),  # a wrong number, of the expected form
        (RATE, "pourquoi c'est 55 % ?"),  # holds the expected number
        (DERIVATIVE, "2x ?"),
        (DERIVATIVE, "est-ce que c'est 3x ?"),
        (WORD, "c'est la variance ?"),
        (WORD, "parce qu'on fait la moyenne ?"),  # a doubtful answer
        (USEFUL, "la A"),  # answers without « ? », right or wrong
        (USEFUL, "il est utile car il bat le hasard"),
        (RATE, "30 %"),
        (WORD, "la variance"),
    ],
)
def test_answers_stay_judged(question: Question, text: str) -> None:
    assert not typed_question(question, text)


def test_holds_answer() -> None:
    assert holds_answer(RATE, "pourquoi c'est 55 ?")
    assert holds_answer(DERIVATIVE, "est-ce que c'est 2x ?")
    assert not holds_answer(USEFUL, "pourquoi un modèle à 55 % suffit ?")


def test_route_question_not_counted(client) -> None:  # noqa: F811
    sid = start(client)
    for after in ("s1", "s2"):  # s3 (a choice: augmente / diminue / reste la même) is written
        assert client.post(f"/generation/fil/{sid}/suite", json={"after": after}).json()["type"]
    asked = client.post(
        f"/generation/fil/{sid}/reponse", json={"step": "s3", "text": "pourquoi ça baisse ?"}
    ).json()
    assert asked == {"type": "question"}  # no verdict, no exchange
    doubt = client.post(
        f"/generation/fil/{sid}/reponse", json={"step": "s3", "text": "c'est la B ?"}
    ).json()
    assert doubt["type"] == "verdict" and doubt["verdict"] == "juste" and doubt["exchanges"] == 1
    cost = client.get(f"/generation/fil/{sid}/cout").json()
    assert cost["exchanges"] == 1
