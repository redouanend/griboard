"""R43 (trial of 15/12, « chute libre 45 m », Terminale, « Je participe »).

1. the plan of an exercise in a logical order: a step that asks the result before the method
   and the calculation that lead to it is refused once with the header (the plan reordered),
   then only signalled; the hand-made examples and the archived benches pass;
2. the list prefixes copied from the statement (« 1) », « a. », « 2- ») are removed from the
   section titles, the programme and the passage: only the number of the programme is shown;
3. never « ?. »: one function ends the sentences the code builds.
The verdict on the card (point 1 of the session) is tested in the browser
(`web/src/lib/lesson/r43-verdict.test.ts`, e2e `reponses`).
No real call: scripted models only.
"""

from __future__ import annotations

import asyncio
import copy
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from app.generation import ecrit_oral, ordre
from app.generation.fil import FilGenerator, FilSession, renumbered
from app.generation.prompts import (
    PLAN_REORDERED,
    LessonRequest,
    fil_header_fix_message,
    fil_start_message,
)
from app.scenario.models import PlanItem, Step
from app.scenario.ponctuation import ponctue
from app.scenario.prompt import EXAMPLES_DIR
from app.scenario.report import Problem
from app.scenario.titres import list_prefix, unprefixed
from app.voice.tutors import next_text, plan_texts, start_texts
from tests.test_generation import HAIKU, ScriptedLLM, dumps, limited

ROOT = Path(__file__).parents[2]
RESERVOIR = json.loads((EXAMPLES_DIR / "reservoir.json").read_text(encoding="utf-8"))

# the plan of the trial (titles as the model wrote them)
TRIAL = [
    ("s1", "La situation", "explain"),
    ("s2", "1) À ton avis, on fait quoi ?", "question"),
    ("s3", "1) Temps de chute", "question"),
    ("s4", "Méthode : quelle équation ?", "question"),
    ("s5", "Calcul du temps", "question"),
    ("s6", "2) Vitesse à l'arrivée", "question"),
]


def _plan(rows) -> list[PlanItem]:
    return [PlanItem(id=i, title=t, kind=k, dur=20) for i, t, k in rows]


# --- 1. the order of the plan --------------------------------------------------------------------


def test_the_plan_of_the_trial_is_refused_with_what_to_move() -> None:
    plan = _plan(TRIAL)
    assert [ordre.role(p) for p in plan] == [
        "autre", "methode", "resultat", "methode", "calcul", "resultat",
    ]  # fmt: skip
    message = ordre.order_error(SimpleNamespace(plan=plan), "exercise")
    assert message.startswith("plan_order")
    assert "« 1) Temps de chute » (`s3`, step 3)" in message and "`s5`" in message
    # in order: accepted
    good = _plan([TRIAL[0], TRIAL[1], TRIAL[3], TRIAL[4], TRIAL[2], TRIAL[5]])
    assert ordre.order_error(SimpleNamespace(plan=good), "exercise") == ""
    # a notion is never checked
    assert ordre.order_error(SimpleNamespace(plan=plan), "notion") == ""


def test_a_prediction_and_an_explanation_before_the_calculation_pass() -> None:
    rows = [
        ("s1", "La voiture freine", "explain"),
        ("s2", "À ton avis : la distance de freinage double-t-elle ?", "question"),
        ("s3", "Pourquoi l'aire donne la distance", "question"),
        ("s4", "Calculer la distance", "question"),
    ]
    assert ordre.disorders(_plan(rows)) == []
    # a calculation before the method of the same quantity
    rows = [
        ("s1", "Le circuit", "explain"),
        ("s2", "Calcul de l'intensité", "question"),
        ("s3", "Méthode : quelle loi pour l'intensité ?", "question"),
    ]
    assert ordre.disorders(_plan(rows)) == [(1, 2)]


def _headers() -> list[dict]:
    """The exercise headers of the hand-made examples, the recipe and the archived benches."""
    files = [
        *EXAMPLES_DIR.glob("*.json"),
        *(ROOT / "docs" / "recette" / "scenarios").glob("*.json"),
        *(ROOT / "docs" / "recette" / "contenu" / "archives").rglob("*.json"),
    ]
    out = []
    for f in files:
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
        except (ValueError, UnicodeDecodeError):
            continue
        header = data.get("header") if isinstance(data, dict) else None
        if isinstance(header, dict) and header.get("mode") == "exercise":
            out.append(header)
    return out


def test_no_hand_made_example_nor_archived_plan_is_refused() -> None:
    headers = _headers()
    assert len(headers) >= 20
    for header in headers:
        plan = [
            SimpleNamespace(id=p["id"], title=p["title"], kind=p.get("kind"), genre=p.get("genre"))
            for p in header["plan"]
        ]
        assert ordre.disorders(plan) == [], [p.title for p in plan]


def _disordered() -> dict:
    header = copy.deepcopy(RESERVOIR["header"])
    titles = {"s3": "Vitesse du niveau", "s5": "Calcul de la vitesse du niveau"}
    for p in header["plan"]:
        p["title"] = titles.get(p["id"], p["title"])
    return header


def _lesson(fix_header: dict) -> tuple[FilGenerator, FilSession, ScriptedLLM]:
    s1 = RESERVOIR["steps"][0]
    llm = ScriptedLLM(
        replies=[dumps({"header": _disordered(), "steps": [s1]}), dumps({"header": fix_header})]
    )

    async def go():
        g = FilGenerator(HAIKU, llm_for=lambda s: limited(llm), system="SYSTEM")
        session = FilSession(LessonRequest("Un réservoir conique se remplit.", "exercise"),
                             "expose")  # fmt: skip
        events = [e async for e in g.start(session)]
        await g.drain()
        return g, session, events

    g, session, events = asyncio.run(go())
    assert events[-1]["status"] == "valide", events[-1]
    return g, session, llm


def test_a_disordered_plan_is_refused_once_then_reordered() -> None:
    g, session, llm = _lesson(RESERVOIR["header"])
    refused = [r for r in g.records if r.outcome != "valide"]
    assert len(refused) == 1 and refused[0].attempt == "debut"
    assert "plan_order" in refused[0].error_messages[0]
    asked = llm.requests[1].messages[-1].content
    assert "plan_order" in asked and PLAN_REORDERED in asked
    assert [p.title for p in session.header.plan][2] == "Plus vite ou moins vite ?"
    assert len(llm.requests) == 2


def test_still_disordered_after_the_ask_it_is_kept_and_signalled(caplog) -> None:
    with caplog.at_level("WARNING"):
        g, session, llm = _lesson(_disordered())
    assert len(llm.requests) == 2  # never asked twice
    assert session.header.plan[2].title == "Vitesse du niveau"
    assert "signalled (plan_order" in caplog.text


def test_the_start_prompt_says_the_order_of_an_exercise() -> None:
    exo = fil_start_message(LessonRequest("Une balle tombe de 45 m.", "exercise"), "interactif")
    assert ordre.FIL_ORDRE in exo
    notion = fil_start_message(LessonRequest("La circulation du sang", "notion"), "interactif")
    assert ordre.FIL_ORDRE not in notion
    # the header fix of another error keeps « même plan »
    other = fil_header_fix_message([Problem("schema", "", "", (), "level_missing: …")])
    assert PLAN_REORDERED not in other and "même plan" in other


# --- 2. the list prefixes ------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("title", "clean"),
    [
        ("1) À ton avis, on fait quoi ?", "À ton avis, on fait quoi ?"),
        ("3. 1) Temps de chute", "Temps de chute"),
        ("a. Calcul de v", "Calcul de v"),
        ("b) Énergie", "Énergie"),
        ("2- Méthode", "Méthode"),
        ("2 – Méthode", "Méthode"),
        ("(2) Vitesse", "Vitesse"),
        ("II. Rappel", "Rappel"),
        ("1.2) Sous-question", "Sous-question"),
        ("Q1 : la vitesse", "la vitesse"),
        # never a word, a quantity or a formula
        ("À ton avis", "À ton avis"),
        ("A est vrai", "A est vrai"),
        ("3,5 m de chute", "3,5 m de chute"),
        ("y(t) = H − ½ g t²", "y(t) = H − ½ g t²"),
        ("Question 2 : la vitesse", "Question 2 : la vitesse"),
        ("1)", "1)"),
    ],
)
def test_list_prefixes_are_removed(title: str, clean: str) -> None:
    assert unprefixed(title) == clean
    assert bool(list_prefix(title)) == (clean != title and title.strip() != "1)")


def _sections(step: Step) -> list[str]:
    return [a.title for b in step.beats for a in b.do if getattr(a, "do", "") == "section"]


def test_a_section_shows_the_number_of_the_programme_only() -> None:
    step = Step.model_validate(
        {
            "id": "s2",
            "kind": "explain",
            "beats": [
                {"say": "À ton avis ?", "do": [{"do": "section", "title": "1) À ton avis…"}]},
                {"say": "Puis.", "do": [{"do": "section", "title": "a. Ensuite"}]},
            ],
        }
    )
    assert _sections(ecrit_oral.numbered(step, 2)) == ["2. À ton avis…", "Ensuite"]
    assert _sections(renumbered(step, 3)) == ["3. À ton avis…", "3. Ensuite"]


def test_the_programme_and_the_passage_never_say_the_prefix() -> None:
    assert next_text("1) À ton avis, on fait quoi ?") == (
        "Étape suivante : à ton avis, on fait quoi ?"
    )
    assert plan_texts(["La situation", "1) Temps de chute", "2) Vitesse"]) == [
        "On va voir trois choses : la situation, temps de chute et vitesse."
    ]


# --- 3. the end of a sentence --------------------------------------------------------------------


@pytest.mark.parametrize(
    ("text", "out"),
    [
        ("Étape suivante : on fait quoi ?", "Étape suivante : on fait quoi ?"),
        ("Bravo !", "Bravo !"),
        ("Voici la méthode :", "Voici la méthode :"),
        ("Et ensuite…", "Et ensuite…"),
        ("Et ensuite...", "Et ensuite..."),
        ("C'est fini.", "C'est fini."),
        ("Il dit « pourquoi ? »", "Il dit « pourquoi ? »"),
        ("Le calcul", "Le calcul."),
        ("Le calcul  ", "Le calcul."),
        ("", ""),
    ],
)
def test_a_sentence_is_ended_once(text: str, out: str) -> None:
    assert ponctue(text) == out


def test_the_case_of_the_trial_and_the_start() -> None:
    assert not next_text("1) À ton avis, on fait quoi ?").endswith("?.")
    said = start_texts("Pourquoi la balle tombe-t-elle ?", ["Pourquoi ?"])
    assert all(not s.endswith(("?.", "!.")) for s in said)
