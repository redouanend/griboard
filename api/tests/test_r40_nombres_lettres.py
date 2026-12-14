"""R40: numbers written or said in words in an answer, read by the code (« racine de cinq fois
cinq » for 11,18): a verdict from the code, safe and free. Restricted parser only; no paid
call."""

import inspect

import pytest

from app.generation import ecrit_oral
from app.generation.judge import by_code
from app.scenario import answers, number_words
from app.scenario.answers import check_answer, read_number, student_math, words_to_digits
from app.scenario.models import ExprAnswer, Question
from app.scenario.number_words import number_spans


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


@pytest.mark.parametrize(
    "given,value",
    [
        ("cinq", 5),
        ("vingt-cinq", 25),
        ("vingt cinq", 25),
        ("soixante-quinze", 75),
        ("quatre-vingt-dix-sept", 97),
        ("soixante et onze", 71),
        ("vingt et un", 21),
        ("cent vingt-cinq", 125),
        ("deux cents", 200),
        ("deux mille", 2000),
        ("mille deux cent cinquante", 1250),
        ("onze virgule dix-huit", 11.18),
        ("zéro virgule cinq", 0.5),
        ("zéro virgule zéro cinq", 0.05),
        ("trois virgule un quatre", 3.14),
        ("11 virgule dix-huit", 11.18),
        ("moins trois", -3),
        ("Moins trois", -3),
        ("un demi", 0.5),
        ("un tiers", 1 / 3),
        ("trois quarts", 0.75),
        ("deux et demi", 2.5),
        ("un", 1),
        ("Un.", 1),
        ("un plus deux", 3),
        ("cinq fois moins trois", -15),
    ],
)
def test_numbers_in_words(given: str, value: float) -> None:
    read = read_number(given)
    assert read is not None, given
    assert read[0] == pytest.approx(value), given
    assert read[1].strip(" .") == "", given


@pytest.mark.parametrize(
    "given",
    [
        "racine de cinq fois cinq",
        "cinq racine de cinq",
        "onze virgule dix-huit",
        "vingt-cinq sur racine de cinq",
        "la racine carrée de cent vingt-cinq",
        "cinq fois racine de cinq",
        "Racine de cinq fois cinq",
    ],
)
def test_right_by_the_code(given: str) -> None:
    found = by_code(AB, given)
    assert found is not None and found.verdict == "juste" and found.by == "code", given


@pytest.mark.parametrize("given", ["racine de cinq", "cinq fois cinq", "cinq racine de quatre"])
def test_wrong_by_the_code(given: str) -> None:
    found = by_code(AB, given)
    assert found is not None and found.verdict == "faux", given


def test_words_that_are_not_numbers_are_never_touched() -> None:
    for text in [
        "un triangle",
        "c'est un triangle rectangle",
        "une droite",
        "le cinquième",
        "pourcentage",
        "cinquantaine",
        "neuvaine",
    ]:
        assert words_to_digits(text) == text, text
    assert read_number("un triangle") is None
    assert by_code(AB, "un triangle") is None  # free words: the model
    # « un » next to an operation is a number
    assert student_math("x plus un") == "x + 1"
    assert student_math("racine de un") == "sqrt(1)"
    assert student_math("un + 2") == "1 + 2"
    # « pour cent » keeps its words
    assert "cent" in words_to_digits("cinquante pour cent")
    # two numbers one after the other are not added up
    assert student_math("cinq cinq") == "5 5"


def test_expressions_in_words() -> None:
    def right(value: str, given: str) -> bool:
        return bool(check_answer(ExprAnswer(type="expr", value=value), given).correct)

    assert right("x^2+1", "x au carré plus un")
    assert right("2*x+3", "deux x plus trois")
    assert right("x/2", "x sur deux")
    assert right("5*sqrt(5)", "cinq racine de cinq")
    assert not right("x^2+1", "x au carré plus deux")


def test_one_reading_shared_with_q8() -> None:
    """The reading of `ecrit_oral` (Q8) is the shared one: no second reading."""
    assert ecrit_oral._said_numbers(["onze", "virgule", "dix", "huit"]) == (["11,18"], {0, 1, 2, 3})
    assert "number_spans" in inspect.getsource(ecrit_oral._said_numbers)
    assert not hasattr(ecrit_oral, "_UNITS")
    assert number_spans(["trente", "deux", "centimetres"]) == [(0, 2, "32")]
    assert number_spans(["quatre", "vingt", "douze"]) == [(0, 3, "92")]


def test_no_eval() -> None:
    for module in (answers, number_words):
        source = inspect.getsource(module)
        for word in ("eval(", "exec(", "sympify("):
            assert f" {word}" not in source and f"={word}" not in source, word
