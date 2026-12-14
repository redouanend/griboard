"""Q9: the level always given, short reminders, the intuition, « À retenir » (simulated only)."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path

from app.generation import banc_contenu as bc
from app.generation import rappels
from app.generation.fil import FilSession
from app.generation.prompts import LessonRequest, fil_next_message, fil_start_message
from app.providers import simulated as sim
from app.providers.llm import get_llm
from app.scenario.check import validate_header
from app.scenario.prompt import EXAMPLES_DIR

RESERVOIR = json.loads((EXAMPLES_DIR / "reservoir.json").read_text(encoding="utf-8"))
BENCH = Path(__file__).parents[2] / "docs" / "recette" / "contenu" / "archives"
HAIKU_M2 = BENCH / "visuel-2026-12-14" / "haiku-m2"
CONE = "Un réservoir conique se remplit à 1 m³/min. À quelle vitesse monte l'eau à h = 2 m ?"


def _header(**update):
    return validate_header({**RESERVOIR["header"], **update})


# --- 1. the level ------------------------------------------------------------------------------


def test_the_cause_the_bench_headers_and_the_examples_have_no_level() -> None:
    # 5 lessons out of 5 « non donné » after M2: the header has no `niveau`…
    for path in sorted(HAIKU_M2.glob("*.scenario.json")):
        assert "niveau" not in json.loads(path.read_text(encoding="utf-8"))["header"]
    # … like the hand-made examples of the prompt, whose shape Haiku copies; the start au fil
    # now asks for it in so many words
    assert "niveau" not in RESERVOIR["header"]
    start = fil_start_message(LessonRequest(CONE, "exercise"), "interactif")
    assert 'porte **toujours** `"niveau"`' in start


def test_the_level_given_wins_then_the_class_then_the_model_then_a_guess() -> None:
    header = _header()
    # the student's level (free text of the request)
    given = LessonRequest(CONE, "exercise", "L3")
    out, source, line = rappels.leveled(_header(niveau="lycee"), given)
    assert (out.niveau, source) == ("licence", "eleve") and "niveau de l'élève" in line
    # the class the statement states (Q6)
    out, source, _ = rappels.leveled(header, LessonRequest("Exercice de 4e : " + CONE, "exercise"))
    assert (out.niveau, source) == ("college", "enonce")
    # the model's
    out, source, line = rappels.leveled(_header(niveau="master"), LessonRequest(CONE, "exercise"))
    assert (out.niveau, source, line) == ("master", "modele", "")
    # none: the statement's words, else the default (logged)
    out, source, _ = rappels.leveled(header, LessonRequest("En BTS : " + CONE, "exercise"))
    assert (out.niveau, source) == ("prepa_bts_but", "devine")
    out, source, line = rappels.leveled(header, LessonRequest(CONE, "exercise"))
    assert (out.niveau, source) == ("lycee", "defaut") and "par défaut" in line
    # a short code in a statement is never a level (« la bobine L1 »)
    assert rappels.guessed_level("la bobine L1 et le point M2") is None


def test_the_student_level_words() -> None:
    for text, level in (
        ("Terminale", "lycee"),
        ("L3", "licence"),
        ("bac+3", "licence"),
        ("M1", "master"),
        ("BTS", "prepa_bts_but"),
        ("5e", "college"),
        ("licence", "licence"),
        ("", None),
        ("adulte", None),
    ):
        assert rappels.level_of(text) == level, text


def test_a_notion_plan_gives_its_level_only_when_the_start_guessed() -> None:
    planned = _header(niveau="licence")
    assert rappels.planned_level(_header(niveau="lycee"), planned, "defaut").niveau == "licence"
    assert rappels.planned_level(_header(niveau="lycee"), planned, "modele").niveau == "lycee"
    assert rappels.planned_level(_header(niveau="lycee"), planned, "eleve").niveau == "lycee"


# --- 2. the prompt -----------------------------------------------------------------------------


def test_the_start_tells_the_reminders_the_intuition_and_retenir_once() -> None:
    start = fil_start_message(LessonRequest(CONE, "exercise"), "interactif")
    assert rappels.FIL_RAPPELS in start
    for words in (
        "une phrase dite",
        "une ligne",
        "volume du cône",
        "dérivée d'une",
        "rien pour ce qui est",
        "pourquoi",
        "surface s'élargit",
        "À retenir",
        "1 à 3 lignes",
        "relier les grandeurs",
    ):
        assert words in rappels.FIL_RAPPELS, words
    # a mock exam asks questions only: no block
    mock = LessonRequest(CONE, "notion", exam="blanc")
    assert rappels.FIL_RAPPELS not in fil_start_message(mock, "interactif")


def _session(niveau: str | None = "lycee") -> FilSession:
    session = FilSession(LessonRequest(CONE, "exercise"), "interactif")
    session.header = _header(niveau=niveau)
    return session


def test_each_step_tells_the_level_and_the_last_one_retenir() -> None:
    session = _session()
    middle = fil_next_message(session, "s1", "s2")
    assert "Niveau lycée : un outil pas forcément acquis" in middle
    assert rappels.RETENIR_MARK not in middle
    last = fil_next_message(session, "s6", "s7")
    assert rappels.RETENIR_MARK in last and "intuition" in last and "À retenir" in last
    # a notion has no « À retenir » imposed here (Q7 has its own), the level line stays
    notion = _session()
    notion.header = notion.header.model_copy(update={"mode": "notion"})
    assert rappels.RETENIR_MARK not in rappels.step_note(notion, "s7")
    assert "Niveau lycée" in rappels.step_note(notion, "s7")
    assert rappels.step_note(session, "q1") == ""  # a mini-step


# --- 3. « À retenir » --------------------------------------------------------------------------


def test_the_last_step_of_an_exercise_without_retenir_is_refused() -> None:
    header = _header()
    last = RESERVOIR["steps"][-1]
    error = rappels.retenir_error(header, last)
    assert error.startswith("retenir_missing: step `s7`") and "general method" in error
    kept = sim._with_retenir(last)
    assert rappels.writes_retenir(kept) and rappels.retenir_error(header, kept) == ""
    # only the last step of an exercise, the voice never counts
    assert rappels.retenir_error(header, RESERVOIR["steps"][1]) == ""
    said = {"id": "s7", "beats": [{"say": "À retenir : la méthode.", "do": []}]}
    assert rappels.retenir_error(header, said)
    assert rappels.retenir_error(header.model_copy(update={"mode": "notion"}), last) == ""
    # a section title counts
    titled = {"id": "s7", "beats": [{"say": "x", "do": [{"do": "section", "title": "A retenir"}]}]}
    assert rappels.writes_retenir(titled)


def test_the_hand_made_examples_are_unchanged() -> None:
    # no « À retenir » in the hand-made exercises: the control is au fil only (the simulator
    # follows the step's note), the files and the prompt's examples stay as they are
    for name in ("reservoir", "cone", "cone-cahier", "pont"):
        data = json.loads((EXAMPLES_DIR / f"{name}.json").read_text(encoding="utf-8"))
        assert not rappels.writes_retenir(data["steps"][-1]), name


def _one(tmp_path: Path) -> list:
    path = tmp_path / "ENONCES.md"
    path.write_text(
        "# Essai\n\n| id | domaine | niveau | mode | énoncé |\n|---|---|---|---|---|\n"
        f"| maths-lycee-exo | Maths | lycée | Mon exercice | {CONE} |\n",
        encoding="utf-8",
    )
    return bc.read_statements(path)


def _simulated(spec):
    return get_llm(provider="simule")


def test_a_lesson_au_fil_has_a_level_and_ends_with_retenir(tmp_path) -> None:
    out = tmp_path / "out"
    assert asyncio.run(bc.run(_one(tmp_path), out, _simulated, say=lambda _: None))
    summary = (out / "SYNTHESE.md").read_text(encoding="utf-8")
    assert "| lycee (attendu) |" in summary and "non donné" not in summary
    text = (out / "maths-lycee-exo.md").read_text(encoding="utf-8")
    assert "À retenir" in text
    state = json.loads((out / "etat.json").read_text(encoding="utf-8"))
    assert state["maths-lycee-exo"]["refusals"] == 0


def test_refused_once_then_written(tmp_path, monkeypatch) -> None:
    real = sim._with_retenir
    calls: list[int] = []

    def forgets_once(step):
        calls.append(1)
        return step if len(calls) == 1 else real(step)

    monkeypatch.setattr(sim, "_with_retenir", forgets_once)
    out = tmp_path / "out"
    assert asyncio.run(bc.run(_one(tmp_path), out, _simulated, say=lambda _: None))
    text = (out / "maths-lycee-exo.md").read_text(encoding="utf-8")
    assert "retenir_missing" in text and "À retenir" in text
    state = json.loads((out / "etat.json").read_text(encoding="utf-8"))
    assert state["maths-lycee-exo"]["refusals"] == 1
