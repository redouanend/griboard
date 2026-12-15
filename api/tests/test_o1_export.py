"""O1: a lesson played exported as a script to be read (`app/generation/scripts.py`, command
`exporter`). The lesson is the simulated one of the acceptance test T1 (« chute libre », a
scripted model: no real call); its state is the one the API keeps (`durable.snapshot`)."""

from __future__ import annotations

import asyncio
import dataclasses
import json
import zipfile
from datetime import UTC, datetime

import pytest

from app.generation import durable, scripts
from app.generation.fil import Event
from tests.recette import chute_libre
from tests.recette.base import play

NAME = "Élodie"
KEY = "sk-ant-api03-" + "A1b2C3d4E5f6G7h8"  # looks like a key: never one
WHEN = datetime(2026, 12, 15, 17, 40, tzinfo=UTC)
SECTIONS = (
    "- **Énoncé** :",
    "- **Mode** : Mon exercice, Je participe",
    "- **Niveau** :",
    "- **Tuteur** : Louise",
    "- **Modèle** : haiku",
    "- **Durée** :",
    "- **Coût estimé** :",
    "- **Appels** :",
    "## Plan (« Au programme »)",
    "## Étape 1 :",
    "**Dit** : «",
    "- Écrit : ",
    "**Question posée**",
    "- Réponse attendue :",
    "- Indice 1 :",
    "**Ce que l'élève a fait** :",
    "**Ce que le code a corrigé ou refusé** :",
    "## Délais",
    "<summary>Scénario brut (JSON",
)


@pytest.fixture(scope="module")
def kept() -> scripts.Kept:
    p = play(chute_libre.CASE)
    assert p.llm.unexpected == [], p.summary()
    session = p.session
    # what the routes keep while the lesson is played (never done by `play`)
    session.events = [
        Event("s2", "reponse", "On divise la hauteur par g", False, "faux"),
        Event("s2", "indice"),
        Event("s3", "intervention", f"moi c'est {NAME}, pourquoi 9,8 ?", reply="C'est g."),
    ]
    session.answers = [
        {
            "step": "s2",
            "text": "On divise la hauteur par g",
            "verdict": "faux",
            "relance": "Et au sol ?",
        },
        {
            "step": "s2",
            "text": f"ma clé {KEY} et eleve@exemple.fr",
            "verdict": "hors_sujet",
            "relance": "",
        },
    ]
    session.interventions = [
        {"step": "s3", "forme": "autrement", "suite": "garder", "ok": True, "cost_usd": 0.0},
        {
            "step": "s4",
            "forme": "orale",
            "suite": "garder",
            "chemin": "redemandee",
            "cost_usd": 0.002,
            "decision": {"reponse": "Parce que la vitesse augmente.", "sauter": True},
            "controles": ["réponse à côté"],
            "temps": {"premiere_phrase": 1400},
            "trace": {"nettoye": "pourquoi un carré"},
        },
    ]
    session.orders = [{"ordre": "suivante", "step": "s5", "tour": 3}]
    session.start_times = {"first_step_s": 6.4, "first_step_generation_s": 5.1}
    session.fluidity = {
        "attentes": [{"kind": "etape", "ms": 0}, {"kind": "etape", "ms": 2300}],
        "gels": 0,
        "pire_gel_ms": 0,
    }
    session.niveau_source = "enonce"
    meta = {
        "hello": {"type": "session", "id": session.id, "hello": f"Bonjour {NAME} !"},
        "tutor": {"id": "louise", "name": "Louise"},
        "voix": "fake",
        "voix_active": True,
        "student": "abc",
    }
    data = json.loads(json.dumps(durable.snapshot(session, meta), ensure_ascii=False))
    return scripts.Kept("t1chute", data, list(p.generator.records), WHEN, ["Elodie Martin"])


def test_the_file_has_every_section(kept) -> None:
    text = scripts.script_markdown(kept)
    for section in SECTIONS:
        assert section in text, section
    header = kept.session["header"]
    assert text.startswith(f"# {header['title']}\n")
    for item in header["plan"]:
        assert item["title"] in text
    # the programme as shown: its own numbers, the model's « 1) » kept aside
    assert "\n2. À ton avis, on fait quoi ? (" in text
    assert "titre écrit par le modèle : « 1) À ton avis, on fait quoi ? »" in text
    # every sentence said is in the script, formulas stay in LaTeX
    for step in kept.session["steps"]:
        assert step["beats"][0]["say"][:40] in text
    assert "$$" in text


def test_what_the_student_did_is_where_it_happened(kept) -> None:
    text = scripts.script_markdown(kept)
    parts = {p.split("`")[1]: p for p in text.split("\n## Étape ")[1:]}
    assert "réponse « On divise la hauteur par g » : fausse" in parts["s2"]
    assert "le tuteur relance « Et au sol ? »" in parts["s2"]
    assert "indice 1 vu" in parts["s2"]
    assert parts["s2"].count("On divise la hauteur par g »") == 1  # judged once, written once
    assert "« Explique-moi autrement »" in parts["s3"]
    assert "pourquoi 9,8 ?" in parts["s3"]
    assert "l'élève dit « pourquoi un carré »" in parts["s4"]
    assert "1er mot après 1,4 s" in parts["s4"]
    assert "redemandée : réponse à côté" in parts["s4"]
    assert "ordre direct « suivante »" in parts["s5"]
    assert "On divise" not in parts["s5"]


def test_refusals_and_delays_are_written(kept) -> None:
    text = scripts.script_markdown(kept)
    assert any(r.outcome != "valide" for r in kept.records)  # the case has a refusal
    assert "- refus (" in text and "plan_order" in text
    assert "1er mot du tableau : 6,4 s après le clic (5,1 s de génération)" in text
    assert "« Je prépare la suite » : 1 de plus de 1 s sur 2 passages d'étape (2,3 s)" in text


def test_no_first_name_no_key_no_address(kept) -> None:
    text = scripts.script_markdown(kept)
    assert NAME not in text and "Elodie" not in text and "Martin" not in text
    assert "moi c'est l'élève, pourquoi 9,8 ?" in text
    assert KEY not in text and "sk-ant" not in text
    assert "eleve@exemple.fr" not in text
    assert "ma clé [clé] et [e-mail]" in text
    assert '"student"' not in text and "student_id" not in text  # the meta is never dumped


def test_the_file_is_stable(kept, tmp_path) -> None:
    assert scripts.script_markdown(kept) == scripts.script_markdown(kept)
    first = scripts.export([kept], tmp_path / "a")
    second = scripts.export([kept], tmp_path / "b")
    assert [p.name for p in first] == [p.name for p in second]
    assert first[0].read_bytes() == second[0].read_bytes()
    assert b"\r\n" not in first[0].read_bytes()
    title = scripts.slug(kept.session["header"]["title"])
    assert first[0].name == f"2026-12-15-t1chute-{title}.md"


def test_the_zip_holds_the_files_and_the_captures(kept, tmp_path) -> None:
    shots = tmp_path / "captures"
    shots.mkdir()
    (shots / "t1chute-etape-2.png").write_bytes(b"\x89PNG")
    (shots / "notes.txt").write_text("x", encoding="utf-8")
    written = scripts.export([kept], tmp_path, zipped=True)
    assert written[-1].name == scripts.ZIP_NAME
    with zipfile.ZipFile(written[-1]) as z:
        assert sorted(z.namelist()) == sorted([written[0].name, "captures/t1chute-etape-2.png"])


def test_a_lesson_without_calls_or_plan_is_still_written() -> None:
    bare = scripts.Kept("vide", {"session": {"request": {"statement": "x", "mode": "notion"}}})
    text = scripts.script_markdown(bare)
    assert "(leçon sans plan)" in text and "non connu" in text
    assert scripts.file_name(bare) == "sans-date-vide-lecon.md"
    assert scripts.kept_of("x", "pas du json") is None and scripts.kept_of("x", "[1]") is None


# --- the command, on a database (a SQLite file) ------------------------------------------------


@pytest.fixture
def base(tmp_path, monkeypatch, kept):
    from app.accounts.models import LessonState
    from app.config import get_settings
    from app.db import Base, get_engine, get_sessionmaker
    from app.generation.journal import DbJournal

    def clear() -> None:
        get_settings.cache_clear()
        get_engine.cache_clear()
        get_sessionmaker.cache_clear()

    monkeypatch.setenv("DATABASE_URL", f"sqlite+aiosqlite:///{tmp_path / 'o1.db'}")
    clear()

    async def fill() -> None:
        async with get_engine().begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        journal = DbJournal(get_sessionmaker())
        for record in kept.records:
            await journal.add(dataclasses.replace(record, lesson="t1chute"))
        content = json.dumps(kept.data, ensure_ascii=False)
        async with get_sessionmaker()() as db:
            for i in range(7):  # 7 lessons, `l6` the latest
                moment = WHEN.replace(minute=i)
                db.add(LessonState(id=f"l{i}", owner="", content=content, updated_at=moment))
            db.add(LessonState(id="t1chute", owner="", content=content, updated_at=WHEN))
            await db.commit()
        await get_engine().dispose()

    asyncio.run(fill())
    clear()
    yield tmp_path
    clear()


def test_the_command_exports_the_five_latest_lessons(base, capsys) -> None:
    from app.scenario.cli import main

    out = base / "scripts"
    assert main(["exporter", "--dossier", str(out)]) == 0
    names = sorted(p.name for p in out.iterdir())
    assert len(names) == 5 and all(n.startswith("2026-12-15-") for n in names)
    assert {n.split("-")[3] for n in names} == {"t1chute", "l6", "l5", "l4", "l3"}
    assert len(capsys.readouterr().out.strip().splitlines()) == 5


def test_the_command_exports_one_lesson_with_its_calls(base, kept, capsys) -> None:
    from app.scenario.cli import main

    out = base / "une"
    assert main(["exporter", "--lecon", "t1chute", "--dossier", str(out), "--zip"]) == 0
    files = sorted(p.name for p in out.iterdir())
    assert files == [scripts.file_name(kept), scripts.ZIP_NAME]
    text = (out / files[0]).read_text(encoding="utf-8")
    assert "- refus (" in text and "- **Modèle** : haiku" in text  # the journal was joined
    assert NAME not in text and KEY not in text
    assert main(["exporter", "--lecon", "inconnue", "--dossier", str(out)]) == 1
    assert "rien dans la base" in capsys.readouterr().err


def test_the_command_says_when_there_is_no_database(monkeypatch, capsys, tmp_path) -> None:
    from app.config import get_settings
    from app.scenario.cli import main

    monkeypatch.setenv("DATABASE_URL", "")
    get_settings.cache_clear()
    try:
        assert main(["exporter", "--dossier", str(tmp_path / "x")]) == 1
    finally:
        get_settings.cache_clear()
    assert "DATABASE_URL" in capsys.readouterr().err
    assert not (tmp_path / "x").exists()


def test_the_folder_of_the_scripts_is_ignored_by_git() -> None:
    from app.scenario import recette

    lines = (recette.REPO / ".gitignore").read_text(encoding="utf-8").splitlines()
    assert "docs/recette/scripts/" in lines
    assert scripts.OUT_DIR == recette.REPO / "docs" / "recette" / "scripts"
