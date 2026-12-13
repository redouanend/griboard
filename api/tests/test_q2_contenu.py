"""Q2: the content bench (`cli contenu`), simulated models only (no call, no cost)."""

import asyncio
import json
from pathlib import Path

import pytest

from app.generation import banc_contenu as bc
from app.providers.llm import get_llm
from app.scenario import cli


def simulated(spec):
    return get_llm(provider="simule")


def two(tmp_path: Path) -> Path:
    path = tmp_path / "ENONCES.md"
    path.write_text(
        "# Essai\n\n| id | domaine | niveau | mode | énoncé |\n|---|---|---|---|---|\n"
        "| maths-lycee | Maths | lycée | Une notion | la dérivée (1re) |\n"
        "| svt-college | SVT | collège | Mon exercice | la photosynthèse |\n"
        "| pas un id | x | y | z | ignoré |\n",
        encoding="utf-8",
    )
    return path


def test_the_24_statements_are_read():
    statements = bc.read_statements(Path("docs/recette/contenu/ENONCES-Q2.md"))
    assert len(statements) == 24
    assert len({s.id for s in statements}) == 24
    assert {s.domain for s in statements} == {
        "Maths",
        "Physique",
        "Chimie",
        "SVT",
        "Informatique",
        "Sup ingé",
    }
    assert {s.level for s in statements} == {"collège", "lycée", "supérieur"}
    assert {s.mode for s in statements} == {"notion", "exercise"}


def test_only_takes_ids_and_their_starts(tmp_path):
    statements = bc.read_statements(bc.STATEMENTS_FILE)
    ids = [s.id for s in bc.chosen(statements, "maths-lycee,svt")]
    assert ids == [
        "maths-lycee",
        "maths-lycee-exo",
        "svt-college",
        "svt-lycee",
        "svt-lycee-exo",
        "svt-sup",
    ]
    assert bc.chosen(statements, "") == statements
    assert bc.chosen(statements, "maths-lyc") == []


def test_two_lessons_written_to_be_read_then_resumed(tmp_path):
    statements = bc.read_statements(two(tmp_path))
    assert [s.id for s in statements] == ["maths-lycee", "svt-college"]
    assert statements[0].mode == "notion" and statements[1].mode == "exercise"
    out = tmp_path / "out"
    said: list[str] = []
    assert asyncio.run(bc.run(statements, out, simulated, say=said.append))
    for s in statements:
        text = (out / f"{s.id}.md").read_text(encoding="utf-8")
        assert text.startswith(f"# {s.id} : ")
        for part in (
            "**Énoncé**",
            "## Plan",
            "## Étape 1",
            "**Question**",
            "Réponse attendue",
            "Indice 1",
            "Solution :",
            "## Contrôles et coût",
            "Durée prévue",
            "Coût :",
        ):
            assert part in text, part
        assert "- « " in text  # what the tutor says
    summary = (out / "SYNTHESE.md").read_text(encoding="utf-8")
    assert "[maths-lycee](maths-lycee.md)" in summary and "| valide |" in summary
    state = json.loads((out / "etat.json").read_text(encoding="utf-8"))
    assert state["maths-lycee"]["steps"] >= 3 and state["maths-lycee"]["questions"] >= 1
    assert not list(out.rglob("journal*.jsonl"))  # calls kept in memory only
    # resumed: nothing written again
    first = (out / "maths-lycee.md").stat().st_mtime_ns
    said.clear()
    assert asyncio.run(bc.run(statements, out, simulated, say=said.append))
    assert said == ["maths-lycee : déjà fait, gardé", "svt-college : déjà fait, gardé"]
    assert (out / "maths-lycee.md").stat().st_mtime_ns == first


def test_stops_before_the_budget(tmp_path):
    statements = bc.read_statements(two(tmp_path))
    out = tmp_path / "out"
    said: list[str] = []
    # room for one lesson only (estimate 0.059 $): the second never starts
    done = asyncio.run(
        bc.run(statements, out, simulated, budget_usd=0.06, estimate_usd=0.059, say=said.append)
    )
    assert not done
    assert (out / "maths-lycee.md").exists() and not (out / "svt-college.md").exists()
    assert said[-1].startswith("arrêt avant svt-college")
    assert "| svt-college | SVT | collège | | à faire |" in (out / "SYNTHESE.md").read_text(
        encoding="utf-8"
    )
    # a later run with a bigger budget goes on where it stopped
    assert asyncio.run(bc.run(statements, out, simulated, budget_usd=1.0, say=said.append))
    assert (out / "svt-college.md").exists()


def test_never_a_real_call(tmp_path, monkeypatch):
    """Without --reel, every model is the simulated one."""
    asked: list[str] = []
    real = get_llm

    def spy(provider=None, **kw):
        asked.append(provider)
        return real(provider="simule")

    monkeypatch.setattr("app.providers.llm.get_llm", spy)
    code = cli.main(
        [
            "contenu",
            "--enonces",
            str(two(tmp_path)),
            "--seulement",
            "svt-college",
            "--sortie",
            str(tmp_path / "o"),
        ]
    )
    assert code == 0
    assert asked and set(asked) == {"simule"}
    assert (tmp_path / "o" / "svt-college.md").exists()


def test_lines_of_the_board():
    assert bc.describe({"type": "math", "id": "m", "tex": "x^2"}) == "formule : $$x^2$$"
    fig = {
        "type": "figure",
        "id": "f",
        "w": 400,
        "h": 300,
        "items": [
            {"type": "axes", "id": "ax", "xlabel": "t (s)", "ylabel": "v"},
            {"type": "curve", "id": "c", "on": "ax", "fn": "2*x", "domain": [0, 3]},
            {"type": "text", "id": "l", "text": "pente 2"},
        ],
    }
    line = bc.describe(fig)
    assert line.startswith("figure f (400×300) : axes, curve, text")
    assert "t (s) · v · pente 2" in line and "y = 2*x sur [0, 3]" in line
    q = {"answer": {"type": "choice", "index": 1}, "choices": ["a", "b"]}
    assert bc.expected(q) == "choix 2 : b"
    assert bc.expected({"answer": {"type": "number", "value": 4.0, "unit": "m"}}) == "4 m"


@pytest.mark.parametrize("given", ["docs/recette/contenu/ENONCES-Q2.md"])
def test_path_from_api_or_root(given):
    assert bc.resolve(Path(given)).exists()
