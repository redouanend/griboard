"""R46: corrections of the review V5 (`docs/revue/V5-relecture-1512.md`), outside `fil.py`.

- point 4: `unprefixed` no longer eats the start of a real title (« 30° et 60° », « x - 3 = 0 »);
  the cases are shared with the browser's twin (`tests/fixtures/titres_cas.json`);
- point 10: a question of method named « la formule », « la loi », « l'équation », « la
  relation », « le théorème » is no result: the plan in the right order is not refused;
- minors: `propres.error` never raises, « 5 cents » is not 5100.
Point 9 (the reprise asked at the verdict) is tested in the browser
(`web/src/lib/lesson/r46.test.ts`, e2e `reponses`). No real call.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from types import SimpleNamespace as NS

import pytest

from app.generation import ordre, propres
from app.scenario.answers import read_number, student_math
from app.scenario.titres import list_prefix, unprefixed
from app.voice.tutors import next_text

CASES = json.loads(
    (Path(__file__).parent / "fixtures" / "titres_cas.json").read_text(encoding="utf-8")
)["cases"]

# --- point 4: the list prefixes ----------------------------------------------------------------


@pytest.mark.parametrize(("title", "clean"), CASES)
def test_unprefixed_shared_cases(title: str, clean: str) -> None:
    assert unprefixed(title) == clean
    assert bool(list_prefix(title)) == (clean != title)


@pytest.mark.parametrize(
    "title",
    [
        # the outputs of the review's proof (`docs/revue/v5-preuves/t_titres.py`)
        "30° et 60° : valeurs remarquables",
        "x - 3 = 0 : on résout",
        "10 - 3x = 1",
        "a - b au carré",
        "(a) + (b) : somme",
    ],
)
def test_a_real_title_keeps_its_start_in_the_passage(title: str) -> None:
    assert unprefixed(title) == title
    assert title.rstrip(" .") in next_text(title)  # « Étape suivante : … » says it whole


def test_a_prefix_needs_a_space_then_a_letter_and_no_equal_sign() -> None:
    assert unprefixed("2 - Calcul du temps") == "Calcul du temps"
    assert unprefixed("2 - 3 fois plus vite") == "2 - 3 fois plus vite"  # a digit follows
    assert unprefixed("2) « Chute » libre") == "2) « Chute » libre"  # a sign follows
    assert unprefixed("1) Calcul de v = d / t") == "1) Calcul de v = d / t"  # « = »
    # several prefixes: the longest run followed by a word is removed
    assert unprefixed("3. 1) Temps de chute") == "Temps de chute"
    assert unprefixed("3. a - b au carré") == "a - b au carré"


# --- point 10: the order of the plan ------------------------------------------------------------


def _plan(*items: tuple[str, str, str | None]) -> list[NS]:
    return [NS(id=f"e{i + 1}", title=t, kind=k, genre=g) for i, (t, k, g) in enumerate(items)]


# the plans of the review's proof (`docs/revue/v5-preuves/t_ordre.py`): roles, pairs out of order
PLANS = {
    "chute": (
        _plan(
            ("Situation", "explain", None),
            ("À ton avis, plus long ?", "question", "predire"),
            ("Temps de chute", "question", None),
            ("Méthode : quelle équation ?", "question", "methode"),
            ("Calcul du temps", "question", "calcul"),
        ),
        ["autre", "prediction", "resultat", "methode", "calcul"],
        [(2, 4)],
    ),
    "calcul puis vérification": (
        _plan(
            ("La situation", "explain", None),
            ("Quelle loi utiliser ?", "question", "methode"),
            ("Vitesse à l'arrivée", "question", "calcul"),
            ("Calcul de l'énergie cinétique", "question", "calcul"),
            ("À retenir", "explain", None),
        ),
        ["autre", "methode", "calcul", "calcul", "autre"],
        [],
    ),
    "deux sous-questions": (
        _plan(
            ("L'énoncé", "explain", None),
            ("Méthode pour la vitesse", "question", "methode"),
            ("Calcul de la vitesse", "question", "calcul"),
            ("Vitesse : vérification du calcul", "question", None),
            ("Méthode pour l'énergie", "question", "methode"),
            ("Énergie cinétique", "question", "calcul"),
        ),
        ["autre", "methode", "calcul", "calcul", "methode", "calcul"],
        [],
    ),
    "la sous-question 2 reprend la 1": (
        _plan(
            ("Énoncé", "explain", None),
            ("Dérivée de f : combien ?", "question", None),
            ("Méthode : signe de la dérivée", "question", "methode"),
            ("Tableau de variations", "explain", None),
        ),
        ["autre", "resultat", "methode", "autre"],
        [],
    ),
    # the false refusal of the review: « la formule » asks the method, the order is right
    "aire": (
        _plan(
            ("Le triangle", "explain", None),
            ("Aire du triangle : la formule", "question", None),
            ("Calcul de l'aire", "question", "calcul"),
            ("Aire du triangle", "explain", None),
        ),
        ["autre", "methode", "calcul", "autre"],
        [],
    ),
}


@pytest.mark.parametrize("name", list(PLANS))
def test_plans_of_the_review(name: str) -> None:
    plan, roles, pairs = PLANS[name]
    assert [ordre.role(p) for p in plan] == roles
    assert ordre.disorders(plan) == pairs
    assert bool(ordre.order_error(NS(plan=plan), "exercise")) == bool(pairs)


@pytest.mark.parametrize(
    "title",
    [
        "Aire du triangle : la formule",
        "La loi d'Ohm pour l'intensité",
        "L'équation de la trajectoire",
        "L’équation de la trajectoire",
        "Vitesse et distance : la relation",
        "Le théorème de Pythagore pour l'hypoténuse",
    ],
)
def test_a_question_that_names_the_method_is_no_result(title: str) -> None:
    assert ordre.role(NS(title=title, kind="question", genre=None)) == "methode"
    words = " ".join(sorted(ordre._words(title))) or "valeur"
    plan = _plan(
        ("La situation", "explain", None),
        (title, "question", None),
        (f"Calcul : {words}", "question", "calcul"),
    )
    assert ordre.disorders(plan) == []


def test_no_archived_exercise_plan_is_refused() -> None:
    from tests.test_r43_verdict_ordre import _headers

    headers = _headers()
    assert len(headers) >= 39
    for header in headers:
        plan = [
            NS(id=p["id"], title=p["title"], kind=p.get("kind"), genre=p.get("genre"))
            for p in header["plan"]
        ]
        assert ordre.disorders(plan) == [], [p.title for p in plan]


# --- minors -------------------------------------------------------------------------------------


def test_propres_error_never_raises(monkeypatch, caplog) -> None:
    def boom(*_a, **_k):
        raise ZeroDivisionError("geometry")

    monkeypatch.setattr(propres, "_error", boom)
    with caplog.at_level(logging.ERROR, logger=propres.__name__):
        assert propres.error({}, [], {"id": "s1", "beats": []}) == ""
    assert "propres.error failed" in caplog.text
    assert propres.held({}, [], {"id": "s1", "beats": []}) is False


def test_five_cents_is_not_five_thousand_one_hundred() -> None:
    assert student_math("5 cents") == "5 cents"
    assert read_number("5 cents")[0] == 5.0
    assert read_number("20 cents")[0] == 20.0
    # numbers in words are read as before
    assert read_number("cinq cents")[0] == 500.0
    assert read_number("deux cent vingt")[0] == 220.0
    assert read_number("cent")[0] == 100.0
