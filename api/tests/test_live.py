"""S08h: the player prepares a lesson being generated (`/scenario/preparer?partiel=1`)."""

import json

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.scenario.prompt import EXAMPLES_DIR


def reservoir() -> dict:
    return json.loads((EXAMPLES_DIR / "reservoir.json").read_text(encoding="utf-8"))


def test_partial_lesson_is_prepared_with_its_first_steps():
    client = TestClient(app)
    raw = reservoir()
    part = {"header": raw["header"], "steps": raw["steps"][:2]}
    whole = client.post("/scenario/preparer", json=part).json()
    assert not whole["ok"] and "missing planned steps" in json.dumps(whole["errors"])
    out = client.post("/scenario/preparer?partiel=1", json=part).json()
    assert out["ok"] and out["layout"]["cahier"]["blocks"]
    assert [s["id"] for s in out["scenario"]["steps"]] == ["s1", "s2"]


def test_partial_layout_keeps_the_blocks_already_written():
    # the text column of the first steps does not move when the next steps come
    client = TestClient(app)
    raw = reservoir()
    full = client.post("/scenario/preparer", json=raw).json()["layout"]["cahier"]["blocks"]
    part = {"header": raw["header"], "steps": raw["steps"][:2]}
    first = client.post("/scenario/preparer?partiel=1", json=part).json()["layout"]["cahier"]
    by_id = {b["id"]: b for b in full}
    texts = [b for b in first["blocks"] if b["kind"] != "figure"]
    assert texts and all(by_id[b["id"]] == b for b in texts)


# --- S08h: a large figure that glides goes under every text already written -----------------


def _overlap(a: list[float], b: list[float]) -> bool:
    return a[0] < b[0] + b[2] and b[0] < a[0] + a[2] and a[1] < b[1] + b[3] and b[1] < a[1] + a[3]


@pytest.mark.parametrize("name", ["reservoir", "probas-cahier", "cone-cahier"])
def test_no_text_block_under_a_figure_wherever_it_glides(name):
    raw = json.loads((EXAMPLES_DIR / f"{name}.json").read_text(encoding="utf-8"))
    out = TestClient(app).post("/scenario/preparer", json=raw).json()
    assert out["ok"]
    els = out["layout"]["els"]
    texts = [b for b in out["layout"]["cahier"]["blocks"] if b["kind"] in ("text", "math", "list")]
    for b in out["layout"]["cahier"]["blocks"]:
        if b["kind"] != "figure":
            continue
        fig = els[b["id"]]
        w, h = fig["box"][2], fig["box"][3]
        places = [fig["box"]] + [
            [g["x"], g["y"], w * g["scale"], h * g["scale"]] for g in fig.get("glides", [])
        ]
        for place in places:
            hits = [t["id"] for t in texts if _overlap(place, t["box"])]
            assert not hits, (b["id"], place, hits)


# --- S08h: the comparison in cahier (simulated models, no API call) --------------------------


async def test_simulated_comparison_writes_cahier_lessons_with_minutes(tmp_path):
    from app.config import Settings
    from app.generation import compare as cmp
    from app.providers.llm import build_llm
    from app.providers.registry import get_registry

    llm = build_llm(Settings(_env_file=None), "simule")
    out = tmp_path / "comparaison-v5"
    summaries, complete = await cmp.compare(
        get_registry(Settings(_env_file=None)),
        ["haiku"],
        [2, 9],  # Mon exercice (reservoir) and Une notion (probas-cahier)
        out,
        budget_usd=4.0,
        llm_for=lambda s: llm,
        say=lambda m: None,
    )
    assert complete and summaries[0].valid == 2
    lessons = sorted((out / "haiku").glob("[0-9][0-9]-*.json"))
    layouts = [json.loads(p.read_text(encoding="utf-8"))["header"]["layout"] for p in lessons]
    assert layouts == ["cahier", "cahier"]
    synth = (out / "SYNTHESE.md").read_text(encoding="utf-8")
    assert "Leçon moy. (min)" in synth and "$ / min de leçon" in synth
    row = next(line for line in synth.splitlines() if line.startswith("| haiku |"))
    minutes = float(row.split("|")[10])
    assert minutes > 1
    # the report asks for the 4 captures of a cahier lesson (full notebook included)
    report = (out / "haiku" / "RAPPORT.md").read_text(encoding="utf-8")
    assert "Captures manquantes : debut, milieu, fin, plein." in report
    # a second model in the same folder: the budget counts both, the synthesis shows both
    _, complete = await cmp.compare(
        get_registry(Settings(_env_file=None)),
        ["sonnet"],
        [2],
        out,
        budget_usd=4.0,
        llm_for=lambda s: llm,
        say=lambda m: None,
    )
    synth = (out / "SYNTHESE.md").read_text(encoding="utf-8")
    assert complete and "| sonnet | 1 |" in synth and "| haiku | 2 |" in synth


def test_every_statement_means_the_20_of_enonces():
    from app.scenario.cli import _nums

    assert _nums("tous") == list(range(1, 21))
    assert _nums("02,04") == [2, 4]
