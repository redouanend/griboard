"""R38 (trial of 14/12 18 h 48): the maths of a student read as he writes or says them
(« racine de 5 fois 5 » for 11,18). Restricted parser only; no paid call."""

import inspect

import pytest

from app.generation import judge as judge_module
from app.generation.judge import JUDGE_SYSTEM, by_code, judge, judge_message
from app.providers.registry import get_registry
from app.providers.simulated import ScriptedLLM
from app.scenario import answers
from app.scenario.answers import check_answer, read_number, student_math
from app.scenario.models import ExprAnswer, Question


def q(answer: dict) -> Question:
    return Question.model_validate(
        {
            "ask": "Que vaut la longueur AB ?",
            "answer": answer,
            "hints": ["Pythagore."],
            "solution": [{"say": "AB vaut 5 racine de 5, soit 11,18."}],
        }
    )


AB = q({"type": "number", "value": 11.18, "tol": 0.01})
AB_M = q({"type": "number", "value": 11.18, "tol": 0.01, "unit": "m"})

RIGHT = [
    # the table of the session (main: wrong by the code, or unreadable)
    "5√5",
    "5 racine de 5",
    "√5×5",
    "√5*5",
    "√5 x 5",
    "racine de 5 fois 5",
    "racine(5)*5",
    # right already on main
    "sqrt(5)*5",
    "5*sqrt(5)",
    "11,18",
    # more forms
    "√125",
    "5*5^(1/2)",
    "25/√5",
    "racine carrée de 125",
    "la racine de 125",
    "5 fois racine de 5",
    "5 multiplié par √5",
    "√(125)",
    "5√ 5",
    "11 virgule 18",
]


@pytest.mark.parametrize("given", RIGHT)
def test_exact_forms_are_right(given: str) -> None:
    found = by_code(AB, given)
    assert found is not None and found.verdict == "juste", given


@pytest.mark.parametrize("given", ["5√4", "racine de 5", "√5", "5 fois 5", "√5 + 5"])
def test_wrong_stays_wrong(given: str) -> None:
    found = by_code(AB, given)
    assert found is not None and found.verdict == "faux", given


def test_units_still_work() -> None:
    assert by_code(AB_M, "11,18 m").verdict == "juste"
    unit = by_code(AB_M, "11,18 kg")
    assert unit.verdict == "presque" and "unité" in unit.missing
    assert by_code(AB_M, "5√5 m").verdict == "juste"
    assert by_code(AB_M, "3 m").verdict == "faux"


def test_partial_reading_is_never_wrong_by_the_code() -> None:
    """A number followed by words with an operation or a function: the model, never « faux »."""
    for given in ["5 racine de machin", "5 √ machin", "5 fois truc", "3 sur quatre trucs"]:
        assert by_code(AB, given) is None, given
    # words without any operation: a wrong number stays wrong (as before)
    assert by_code(AB, "12 bananes").verdict == "faux"


def test_translator() -> None:
    cases = {
        "√(x+1)": "sqrt(x+1)",
        "racine de 5 fois 5": "sqrt(5) * 5",
        "2π": "2*pi",
        "3(x+1)": "3*(x+1)",
        "5 au carré": "5^2",
        "x au cube": "x^3",
        "2 puissance 3": "2^3",
        "2 à la puissance moins 1": "2^(-1)",
        "10 divisé par 4": "10 / 4",
        "x sur 2": "x / 2",
        "2 pi": "2*pi",
        "∛8": "cbrt(8)",
        "√√16": "sqrt(sqrt(16))",
        "2,5 x 3": "2.5*3",
    }
    for given, want in cases.items():
        assert student_math(given) == want, given
    # « x » is a letter of the answer: never a product sign
    assert student_math("2 x 3", {"x"}) == "2 x 3"
    assert read_number("10 sur 4") == (2.5, "")
    assert read_number("2 pi")[0] == pytest.approx(6.2832, abs=1e-4)


def test_expressions() -> None:
    def right(value: str, given: str) -> bool:
        return bool(check_answer(ExprAnswer(type="expr", value=value), given).correct)

    assert right("5*sqrt(5)", "5√5")
    assert right("5*sqrt(5)", "racine de 125")
    assert right("sqrt(x+1)", "√(x+1)")
    assert right("2*pi*r", "2πr")
    assert right("x^2", "x au carré")
    assert right("3*(x+1)", "3(x+1)")
    assert right("x/2", "x sur 2")
    assert not right("x^2", "x au cube")


def test_spoken_answer() -> None:
    """The microphone: Chrome writes the numbers in digits; R40: numbers in words are read by
    the code too (`test_r40_nombres_lettres.py`)."""
    assert by_code(AB, "racine de 5 fois 5").verdict == "juste"
    assert by_code(AB, "Racine carrée de 5 fois 5").verdict == "juste"
    said = by_code(AB, "c'est 5 racine de 5")
    assert said is None or said.verdict != "faux"
    assert by_code(AB, "racine de cinq fois cinq").verdict == "juste"  # R40


def test_the_judge_knows_exact_forms() -> None:
    assert "forme exacte équivalente" in JUDGE_SYSTEM
    message = judge_message("Triangle rectangle.", AB, "racine de cinq fois cinq")
    assert "Valeur attendue : 11.18, tolérance ± 0.01" in message
    assert "« 5√5 », « √125 »" in message and "`faux`" in message
    assert "Valeur attendue" not in judge_message("x", q({"type": "expr", "value": "x"}), "x")


def test_spoken_words_go_to_the_model() -> None:
    import asyncio

    llm = ScriptedLLM(
        replies=['{"verdict": "juste", "ce_qui_manque": "", "relance": "Bravo, c\'est bien ça."}']
    )
    found = asyncio.run(
        judge(
            AB,
            "cinq racine de machin",  # R40: numbers in words are read; an unknown word is not
            statement="Triangle.",
            spec=get_registry().get("haiku"),
            llm=llm,
        )
    )
    assert found.by == "modele" and found.verdict == "juste"


def test_no_eval() -> None:
    for module in (answers, judge_module):
        source = inspect.getsource(module)
        for word in ("eval(", "exec(", "sympify("):
            assert f" {word}" not in source and f"={word}" not in source, word
