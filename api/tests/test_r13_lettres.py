"""R13 (test of 10/12 20 h 25, point 81): the question of a step never names a point, a line or a
figure by a letter written nowhere on the board (« la sécante AB », A and B drawn, not named)."""

from __future__ import annotations

import pytest

from app.generation.fil import FilGenerator, FilSession
from app.generation.prompts import LessonRequest
from app.providers.simulated import ScriptedLLM
from app.scenario.letters import board_letters, letters_of, unnamed_letters, without_letters
from app.scenario.models import PlanItem, Question
from tests.test_generation import HAIKU, dumps, limited

SECANT = "Combien de points communs ont la courbe et la sécante AB ?"


@pytest.mark.parametrize(
    ("text", "board", "out"),
    [
        # the case of the test: A and B drawn, never named
        (SECANT, set(), "Combien de points communs ont la courbe et la sécante ?"),
        (
            "Les points A et B sont-ils sur la courbe ?",
            set(),
            "Les points sont-ils sur la courbe ?",
        ),
        (
            "Quelle est la pente de la tangente en A ?",
            set(),
            "Quelle est la pente de la tangente ?",
        ),
        ("Quel est le milieu du segment [AB] ?", set(), "Quel est le milieu du segment ?"),
        ("La droite (AB) monte-t-elle ?", set(), "La droite monte-t-elle ?"),
        ("Le triangle ABC est-il rectangle en A ?", set(), "Le triangle est-il rectangle ?"),
        ("Les points A, B et C sont-ils alignés ?", set(), "Les points sont-ils alignés ?"),
        # written on the board: kept
        (SECANT, {"A", "B"}, SECANT),
        ("La droite (AB) monte-t-elle ?", {"A", "B"}, "La droite (AB) monte-t-elle ?"),
        # only one of the two letters written: the name goes
        (SECANT, {"A"}, "Combien de points communs ont la courbe et la sécante ?"),
        # never a name: acronyms, notations, words
        ("La courbe ROC monte-t-elle ?", set(), "La courbe ROC monte-t-elle ?"),
        ("La courbe C_f coupe-t-elle l'axe ?", set(), "La courbe C_f coupe-t-elle l'axe ?"),
        ("Quel est le point de vue de l'auteur ?", set(), "Quel est le point de vue de l'auteur ?"),
        ("Que vaut f(2) ?", set(), "Que vaut f(2) ?"),
        ("Combien vaut $R$ si $U = 6$ V ?", set(), "Combien vaut $R$ si $U = 6$ V ?"),
    ],
)
def test_names_not_on_the_board_are_taken_out(text: str, board: set[str], out: str) -> None:
    assert without_letters(text, board)[0] == out


def test_a_name_the_code_cannot_take_out_is_left_to_a_repair() -> None:
    out, removed, left = without_letters("Dans ce triangle, que vaut [AB] ?", set())
    assert out == "Dans ce triangle, que vaut [AB] ?" and not removed and left == ["[AB]"]
    # outside a figure, a bracketed acronym is never a name
    assert without_letters("Que fait l'apprentissage automatique (ML) ?", set())[2] == []


def test_the_letters_of_the_board() -> None:
    steps = [
        {
            "id": "s1",
            "beats": [
                {
                    "say": "…",
                    "do": [
                        {"do": "draw", "el": {"type": "text", "id": "t1", "text": "Point A"}},
                        {"do": "draw", "el": {"type": "math", "id": "m1", "tex": r"\vec{BC}"}},
                        {"do": "draw", "el": {"type": "text", "id": "Zz", "text": "Idée"}},
                    ],
                }
            ],
            "question": {"ask": "La sécante DE ?"},
        }
    ]
    assert board_letters(steps) == {"A", "B", "C"}  # never the question, ids, nor TeX commands
    assert letters_of("$\\overrightarrow{AB}$ et M'") == {"A", "B", "M"}


def test_choices_and_hints_too() -> None:
    q = Question.model_validate(
        {
            "ask": SECANT,
            "answer": {"type": "choice", "index": 0},
            "choices": ["La droite (AB)", "La courbe"],
            "hints": ["Regarde les points A et B."],
            "solution": [{"say": "Deux points communs."}],
        }
    )
    fixed, lines, left = unnamed_letters(q, set())
    assert fixed.ask == "Combien de points communs ont la courbe et la sécante ?"
    assert fixed.choices == ["La droite", "La courbe"]
    assert fixed.hints == ["Regarde les points."]
    assert len(lines) == 3 and not left


# --- in the lesson ------------------------------------------------------------------------------


def _beats(sid: str, written: str) -> list[dict]:
    # Q8: the sentence says what the beat writes
    say = f"{written} : on regarde ça ensemble pour comprendre la suite."
    text = {"type": "text", "id": f"t_{sid}", "text": written}
    # Q4: two beats never say the same (refused by the code)
    return [
        {"say": say, "do": [{"do": "draw", "el": text}]},
        {"say": "Garde cette ligne en tête."},
        {"say": "On va s'en servir tout de suite."},
    ]


def _question(ask: str) -> dict:
    return {
        "ask": ask,
        "answer": {"type": "number", "value": 2},
        "hints": ["Compte les croisements."],
        "solution": [{"say": "La sécante coupe la courbe en deux points."}],
        "genre": "calcul",
    }


def _header() -> dict:
    plan = [
        # Q4: the question of method declared at s3 (the code adds none before s2)
        PlanItem(id=f"s{k}", title=t, kind="explain", dur=40, genre=g).model_dump()
        for k, (t, g) in enumerate(
            [("Sujet", None), ("Sécante", None), ("Tangente", "methode"), ("À retenir", None)], 1
        )
    ]
    return {
        "version": 1,
        "lang": "fr",
        "layout": "cahier",
        "title": "La dérivée",
        "mode": "exercise",  # Q3: a notion asks nothing before its example (step 2)
        "length": "court",
        "plan": plan,
    }


async def _lesson(replies: list[str]) -> tuple[FilGenerator, FilSession, ScriptedLLM]:
    llm = ScriptedLLM(replies=replies)
    g = FilGenerator(HAIKU, llm_for=lambda s: limited(llm), system="SYSTEM")
    session = FilSession(LessonRequest("C'est quoi une dérivée ?"), "interactif")
    _ = [e async for e in g.start(session)]
    return g, session, llm


async def test_the_case_of_the_test_is_mended_by_the_code_without_a_call() -> None:
    s1 = {"id": "s1", "kind": "explain", "beats": _beats("s1", "La pente d'une courbe")}
    s2 = {
        "id": "s2",
        "kind": "question",
        "beats": _beats("s2", "Une droite qui coupe la courbe en deux points"),
        "question": _question(SECANT),
    }
    g, session, llm = await _lesson(
        [dumps({"header": _header(), "steps": [s1]}), dumps({"step": s2})]
    )
    out = await g.next_step(session, "s1", [])
    assert out["step"]["question"]["ask"] == (
        "Combien de points communs ont la courbe et la sécante ?"
    )
    assert [r.outcome for r in g.records if r.step == "s2"] == ["valide"]  # no repair
    assert len(llm.requests) == 2


async def test_letters_written_on_the_board_are_kept() -> None:
    s1 = {"id": "s1", "kind": "explain", "beats": _beats("s1", "Deux points A et B de la courbe")}
    s2 = {
        "id": "s2",
        "kind": "question",
        "beats": _beats("s2", "La sécante passe par A et B"),
        "question": _question(SECANT),
    }
    g, session, _ = await _lesson(
        [dumps({"header": _header(), "steps": [s1]}), dumps({"step": s2})]
    )
    out = await g.next_step(session, "s1", [])
    assert out["step"]["question"]["ask"] == SECANT


async def test_a_name_left_asks_a_short_repair_of_the_question_alone() -> None:
    s1 = {"id": "s1", "kind": "explain", "beats": _beats("s1", "La pente d'une courbe")}
    s2 = {
        "id": "s2",
        "kind": "question",
        "beats": _beats("s2", "Une droite qui coupe la courbe en deux points"),
        "question": _question("Dans cette figure, combien de fois [AB] coupe la courbe ?"),
    }
    fixed = _question("Combien de fois la sécante coupe-t-elle la courbe ?")
    g, session, llm = await _lesson(
        [
            dumps({"header": _header(), "steps": [s1]}),
            dumps({"step": s2}),
            dumps({"question": fixed}),
        ]
    )
    out = await g.next_step(session, "s1", [])
    assert out["step"]["question"]["ask"] == fixed["ask"]
    assert out["step"]["beats"] == s2["beats"]  # the rest of the step kept
    s2_records = [r for r in g.records if r.step == "s2"]
    assert [r.outcome for r in s2_records] == ["invalide", "valide"]
    assert "question_letters" in s2_records[0].error_messages[0]
    asked = llm.requests[-1].messages[-1].content
    assert "sa question" in asked and "[AB]" in asked


async def test_never_a_lost_step_for_a_letter() -> None:
    s1 = {"id": "s1", "kind": "explain", "beats": _beats("s1", "La pente d'une courbe")}
    ask = "Dans cette figure, combien de fois [AB] coupe la courbe ?"
    s2 = {
        "id": "s2",
        "kind": "question",
        "beats": _beats("s2", "Une droite qui coupe la courbe"),
        "question": _question(ask),
    }
    still = dumps({"question": _question(ask)})
    g, session, _ = await _lesson(
        [dumps({"header": _header(), "steps": [s1]}), dumps({"step": s2}), *[still] * 6]
    )
    out = await g.next_step(session, "s1", [])
    assert out["step"]["question"]["ask"] == ask  # kept as is after the last repair
    assert [r.outcome for r in g.records if r.step == "s2"][-1] == "valide"
