"""S07: generated blocks of the scenario prompt, acceptance command, route /scenario/recette."""

import json
import shutil
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.config import get_settings
from app.main import app
from app.scenario import prompt, recette
from app.scenario.cli import main as cli
from app.scenario.library import PICTO_DOMAIN, library, library_files
from app.scenario.models import ENGINE_TYPES
from app.scenario.validate import validate_scenario

TRIAL = recette.SCENARIOS_DIR / "01-equation.json"


# --- Prompt -----------------------------------------------------------------------------


def test_index_is_stable_and_lists_every_element_and_symbol():
    block = prompt.index_block()
    assert block == prompt.index_block()
    # pictograms are reached by `lib:<French word>` and left out of the list (lib-pictos);
    # L1: only the base files are listed (a domain is added to the lessons of that domain)
    base = {n for stem in prompt.BASE_FILES for n in library_files()[stem]}
    listed = [n for n, s in library().items() if s["domain"] != PICTO_DOMAIN and n in base]
    for name in listed:
        assert f"`lib:{name}`" in block
    for kind in ENGINE_TYPES | {"text", "math", "list", "note", "use", "axes", "curve", "group"}:
        assert f"- `{kind}`" in block
    # every symbol comes with its measured extent around the origin
    assert block.count("; emprise x ") == len(listed)
    # no geometry of the symbols, and fields filled by the code are hidden
    assert '"d":' not in block and "anchors:" not in block and "of?" not in block


def test_prompt_is_up_to_date():
    text = prompt.PROMPT_FILE.read_text(encoding="utf-8")
    assert prompt.render(text) == text, "run `python -m app.scenario.cli index --write`"
    assert cli(["index", "--check"]) == 0


def test_prompt_size_without_examples_stays_under_12000_tokens():
    # v2 (recette of S07): measured extents and layout rules added; the prompt is cached
    sizes = prompt.prompt_sizes(prompt.PROMPT_FILE.read_text(encoding="utf-8"))
    # v4 ~ 9 490, v5 (cahier) ~ 9 075; S13p: + `objectifs` (≈ 10 570); S13u: + complete method
    # rule with its pole placement example (≈ 10 800); S13zb: limit raised to 12 000 (07/12)
    assert sizes["tokens_without_examples"] < 12000
    assert sizes["tokens"] > sizes["tokens_without_examples"]


def test_check_reports_a_stale_prompt(tmp_path, capsys):
    stale = tmp_path / "prompt.md"
    text = prompt.PROMPT_FILE.read_text(encoding="utf-8")
    stale.write_text(text.replace("`lib:camion`", "`lib:old`"), encoding="utf-8")
    assert cli(["index", "--check", "--prompt", str(stale)]) == 1
    assert "out of date" in capsys.readouterr().out
    assert cli(["index", "--write", "--prompt", str(stale)]) == 0
    assert stale.read_text(encoding="utf-8") == text


def test_render_needs_the_markers():
    with pytest.raises(ValueError, match="markers"):
        prompt.render("no markers here")


def test_prompt_v5_is_the_cahier_prompt_with_its_two_examples():
    text = prompt.PROMPT_FILE.read_text(encoding="utf-8")
    assert text.startswith("# Prompt système du scénario — v5 (cahier)")
    assert prompt.PROMPT_EXAMPLES == ("reservoir", "probas-cahier")
    archived = prompt.REPO / "docs" / "archives" / "PROMPT_SCENARIO_v4_pages.md"
    assert archived.read_text(encoding="utf-8").startswith("# Prompt système du scénario")


@pytest.mark.parametrize("name", prompt.PROMPT_EXAMPLES)
def test_v5_examples_are_cahier_lessons_valid_without_fixes(name):
    raw = json.loads((prompt.EXAMPLES_DIR / f"{name}.json").read_text(encoding="utf-8"))
    assert raw["header"]["layout"] == "cahier"
    report = validate_scenario(raw)
    assert report.ok and not report.fixes, [str(p) for p in report.errors + report.fixes]
    # every question has a checked answer (SymPy for a number `expr`, index for a QCM)
    questions = [s["question"] for s in raw["steps"] if s["kind"] == "question"]
    assert questions and all("answer" in q for q in questions)


def test_reservoir_answer_is_the_exact_rate():
    import math

    raw = json.loads((prompt.EXAMPLES_DIR / "reservoir.json").read_text(encoding="utf-8"))
    answer = next(s["question"]["answer"] for s in raw["steps"] if s["id"] == "s6")
    # V = pi h^3 / 12, dV/dt = Q = 0.5  ->  dh/dt = 4 Q / (pi h^2) = 0.5 / pi at h = 2
    exact = 4 * 0.5 / (math.pi * 2**2)
    assert abs(answer["value"] - exact) <= answer["tol"]
    assert answer["expr"] == "Q / pi"


def test_annexed_examples_are_valid_json_once_joined():
    block = prompt.examples_block()
    for chunk in block.split("```json")[1:]:
        raw = json.loads(chunk.split("```")[0])
        assert raw["steps"] and raw["header"]["version"] == 1


# --- Acceptance command -------------------------------------------------------------------


def test_trial_scenario_is_valid_without_fixes():
    report = validate_scenario(json.loads(TRIAL.read_text(encoding="utf-8")))
    assert report.ok and not report.fixes, [str(p) for p in report.errors + report.fixes]


def test_statements_are_read_from_enonces():
    statements = recette.read_statements()
    assert [s.num for s in statements] == list(range(1, 23))
    assert statements[0].text.startswith("Résoudre 3x + 5 = 20")


def test_recette_on_valid_broken_and_unreadable_files(tmp_path):
    shutil.copy(TRIAL, tmp_path / "01-equation.json")
    broken = json.loads(TRIAL.read_text(encoding="utf-8"))
    broken["steps"][0]["beats"][0]["do"][0]["el"]["x"] = 10  # a text has no coordinates
    (tmp_path / "03-poutre.json").write_text(json.dumps(broken), encoding="utf-8")
    (tmp_path / "05-chute.json").write_text("{not json", encoding="utf-8")
    (tmp_path / "notes.json").write_text("{}", encoding="utf-8")  # ignored: no NN- prefix
    captures = tmp_path / "captures"
    captures.mkdir()
    (captures / "recette-01-debut.png").write_bytes(b"png")
    out = tmp_path / "out" / "RAPPORT.md"

    assert (
        cli(["recette", "--dir", str(tmp_path), "--captures", str(captures), "--out", str(out)])
        == 0
    )
    text = out.read_text(encoding="utf-8")
    rows = {line.split("|")[1].strip(): line for line in text.splitlines() if line.startswith("| ")}
    assert (
        "| valide | 0 | 0 |" in rows["1"]
        and "[debut](../captures/recette-01-debut.png)" in rows["1"]
    )
    assert "| invalide |" in rows["3"]
    assert "| illisible |" in rows["5"]
    assert "| absent |" in rows["16"]
    assert "Extra inputs are not permitted" in text  # error detail with its path
    assert "Captures manquantes : milieu, fin." in text

    rows_ = recette.run(tmp_path, captures)
    trial = next(r for r in rows_ if r.num == 1)
    assert (trial.steps, trial.questions, trial.animated) == (7, 3, ["k"])
    assert trial.symbols == ["cinq", "sacs"] and trial.tokens > 1000


def test_recette_on_an_empty_or_missing_folder(tmp_path):
    out = tmp_path / "RAPPORT.md"
    for folder in (tmp_path / "empty", tmp_path / "missing"):
        (tmp_path / "empty").mkdir(exist_ok=True)
        assert (
            cli(["recette", "--dir", str(folder), "--captures", str(tmp_path), "--out", str(out)])
            == 0
        )
        text = out.read_text(encoding="utf-8")
        assert "**0 scénario(s) sur 22**" in text
        assert text.count("| absent |") == 22


def test_usage_counts_engines_and_symbols_of_nodes():
    raw = {
        "steps": [
            {
                "beats": [
                    {
                        "do": [
                            {
                                "do": "draw",
                                "el": {
                                    "type": "tree",
                                    "id": "t",
                                    "nodes": [{"id": "a", "symbol": "lib:personnage"}],
                                },
                            },
                            {"do": "clock", "var": "t", "rate": 1},
                        ]
                    }
                ],
                "question": {"ask": "?"},
            }
        ]
    }
    use = recette.usage(raw)
    assert use["engines"] == ["tree"] and use["symbols"] == ["lib:personnage"]
    assert use["animated"] == ["t"] and use["questions"] == 1 and use["beats"] == 1


# --- Route --------------------------------------------------------------------------------


@pytest.fixture
def client(tmp_path: Path, monkeypatch):
    shutil.copy(TRIAL, tmp_path / "01-equation.json")
    (tmp_path / "02-cone.json").write_text("{oops", encoding="utf-8")
    monkeypatch.setenv("RECETTE_DIR", str(tmp_path))
    get_settings.cache_clear()
    yield TestClient(app)
    get_settings.cache_clear()


def test_route_serves_an_acceptance_scenario(client):
    res = client.get("/scenario/recette/01")
    assert res.status_code == 200 and res.json()["header"]["title"] == "Résoudre 3x + 5 = 20"
    assert client.get("/scenario/recette/07").status_code == 404
    assert client.get("/scenario/recette/1").status_code == 404
    assert client.get("/scenario/recette/02").status_code == 422


def test_high_punctuation_never_starts_a_line():
    from app.scenario.metrics import SIZES_PX, glue, measure_text
    from app.scenario.resolve import wrap

    text = "Trois sacs pèsent 15 billes. Combien vaut x ?"
    px = SIZES_PX["m"]
    full = measure_text(text, px, 4000).w
    lines = wrap(text, px, full - 5, lambda s: s)
    assert len(lines) == 2 and lines[1]["text"] == "x ?"
    assert glue(["«", "a", "»", "b", ":"]) == ["« a »", "b :"]


@pytest.mark.parametrize(
    ("text", "kept"),
    [
        ("Le prix monte à 20 €", "20 €"),
        ("La glycémie vaut 1,1 g/L", "1,1 g/L"),
        ("La pile fournit 5 V.", "5 V."),
        ("Le budget atteint 1 000 €", "1 000 €"),
        ("Il fait 25 °C dehors", "25 °C"),
    ],
)
def test_unit_never_leaves_its_number(text, kept):
    """Validator (measure_text) and player lines (resolve.wrap) break the same way."""
    from app.scenario.metrics import SIZES_PX, glue, measure_text
    from app.scenario.resolve import wrap

    px = SIZES_PX["m"]
    words = glue(text.split())
    assert kept in words
    # narrow enough that a free break would leave the unit alone on the last line
    head = text[: text.index(kept) + len(kept.split()[0])]
    max_w = measure_text(head, px, 4000).w + 2
    lines = wrap(text, px, max_w, lambda s: s)
    assert any(kept in line["text"] for line in lines)
    assert measure_text(text, px, max_w).lines == len(lines)


def test_glue_leaves_ordinary_words_after_a_year():
    from app.scenario.metrics import glue

    assert glue("En 1914 la guerre".split()) == ["En", "1914", "la", "guerre"]
