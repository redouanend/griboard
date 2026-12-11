"""A2 (« tableau sans fin »): an answer on the board is written in a zone right of the notebook,
level with the element it explains (`zones.zone_anchor`, `layout.on_pages` anchors). Simulated
models only: no paid call."""

import json

from app.generation.zones import board_elements, zone_anchor
from app.scenario.layout import ANNEX_X0, CAHIER_W, on_pages
from app.scenario.prepare import prepare_scenario
from tests.test_s13m import RESERVOIR, _cut_lesson


def _steps() -> list[dict]:
    return json.loads(RESERVOIR.read_text("utf-8"))["steps"]


def test_the_elements_of_the_notebook_only() -> None:
    steps = [
        *_steps()[:1],
        {"id": "q1", "beats": [{"do": [{"do": "draw", "el": {"id": "q1_t", "text": "x"}}]}]},
    ]
    ids = [eid for _, eid, _ in board_elements(steps)]
    assert "t_enonce" in ids and "t_goal" in ids and "q1_t" not in ids


def test_the_anchor_is_the_block_acted_on_then_the_step_explained_again() -> None:
    steps = _steps()[:1]
    block = "Débit : 0,5 m³/min. **Cherché** : $\\frac{dh}{dt}$ quand $h = 2$ m."
    assert zone_anchor(steps, "Explique ça", block) == "t_goal"
    assert zone_anchor(steps, "je comprends pas", "", "s1") == "t_enonce"


def test_the_anchor_shares_the_words_of_the_question() -> None:
    steps = _steps()[:1]
    assert zone_anchor(steps, "Pourquoi le réservoir est conique ?") == "t_enonce"
    assert zone_anchor(steps, "qu'est-ce qu'on cherche ?") == "t_goal"  # one long word is enough
    assert zone_anchor(steps, "c'est quoi un débit ?") is None  # one short word is not
    assert zone_anchor(steps, "on fait quoi ici ?") is None  # nothing matches: the step decides
    assert zone_anchor([], "réservoir conique") is None


def test_the_zone_is_written_level_with_its_anchor() -> None:
    raw = _cut_lesson()
    with on_pages(None, {"q1": "t_enonce"}):
        laid = prepare_scenario(raw, True, None, None)["layout"]
    cahier = laid["cahier"]
    [zone] = cahier["annexes"]
    x, y, w, _ = zone["box"]
    goal = laid["els"]["t_enonce"]["box"]
    assert x == ANNEX_X0 and w == CAHIER_W
    assert y <= goal[1] < y + 260  # its title just above the element's line
    for el in ("q1_t", "q1_u"):
        assert laid["els"][el]["box"][0] >= ANNEX_X0


def test_without_anchor_the_zone_is_level_with_the_step_being_played() -> None:
    raw = json.loads(RESERVOIR.read_text("utf-8"))
    mini = {
        "id": "q1",
        "kind": "explain",
        "beats": [
            {
                "say": "Voilà.",
                "do": [{"do": "draw", "el": {"type": "text", "id": "q1_t", "text": "2 + 3 = 5"}}],
            }
        ],
    }
    plan = raw["header"]["plan"]
    raw["header"]["plan"] = [
        *plan[:3],
        {"id": "q1", "title": "Ta question", "kind": "explain", "dur": 10},
    ]
    raw["steps"] = [*raw["steps"][:3], mini]
    tops = {}
    for anchor in (None, "t_enonce"):
        with on_pages(None, {"q1": anchor} if anchor else None):
            laid = prepare_scenario(json.loads(json.dumps(raw)), True, None, None)["layout"]
        [zone] = laid["cahier"]["annexes"]
        tops[anchor] = zone["box"][1]
        enonce = laid["els"]["t_enonce"]["box"][1]
    assert tops["t_enonce"] <= enonce < tops["t_enonce"] + 260  # level with what it explains
    assert tops[None] > tops["t_enonce"] + 300  # else level with the lesson, further down
