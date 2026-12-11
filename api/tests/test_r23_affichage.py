"""R23: no big blank at the start of a lesson. On a board in four zones (`quatre_zones`), the
« Au programme » post-it is reserved top right: the title of step 1 and its text go on right
under the board's title, even when the step has a full-width figure (the figure goes under the
post-it). Old lessons (no `quatre_zones`) keep their layout exactly. Layout only: no model."""

import json
from pathlib import Path

from app.scenario.layout import SECTION_GAP, Rect
from app.scenario.resolve import resolve_layout
from app.scenario.validate import validate_scenario

EXAMPLE = Path(__file__).resolve().parents[1] / "app" / "scenario" / "exemples" / "reservoir.json"


def reservoir(zones: bool) -> dict:
    """The reservoir lesson with the player's opening (title, then the « Au programme » post-it,
    web/src/lib/lesson/opening.ts), its first two steps."""
    d = json.loads(EXAMPLE.read_text(encoding="utf-8"))
    items = [p["title"] for p in d["header"]["plan"]]
    opening = {
        "id": "programme",
        "kind": "explain",
        "beats": [
            {
                "say": "Aujourd'hui.",
                "do": [
                    {
                        "do": "draw",
                        "el": {
                            "type": "text",
                            "id": "g_titre",
                            "text": d["header"]["title"],
                            "bold": True,
                            "size": "l",
                        },
                    }
                ],
            },
            {
                "say": "Au programme.",
                "do": [
                    {
                        "do": "draw",
                        "el": {
                            "type": "text",
                            "id": "g_prog_t",
                            "text": "**Au programme**",
                            "aside": True,
                        },
                    },
                    {
                        "do": "draw",
                        "el": {
                            "type": "list",
                            "id": "g_prog",
                            "ordered": True,
                            "items": items,
                            "aside": True,
                        },
                    },
                ],
            },
        ],
    }
    d["header"]["plan"] = [
        {"id": "programme", "title": "Programme", "kind": "explain", "dur": 10}
    ] + d["header"]["plan"][:2]
    if zones:
        d["header"]["quatre_zones"] = True
    d["steps"] = [opening] + d["steps"][:2]
    return d


def boxes(zones: bool) -> dict[str, Rect]:
    report = validate_scenario(reservoir(zones))
    assert report.ok, report.errors
    lay = resolve_layout(report.scenario)
    out = {k: Rect(*e["box"]) for k, e in lay["els"].items() if e.get("box")}
    out.update(
        {b["id"]: Rect(*b["box"]) for b in lay["cahier"]["blocks"] if b["kind"] == "section"}
    )
    return out


def test_step_one_goes_on_right_under_the_title_on_a_board_in_four_zones():
    b = boxes(True)
    title, section, statement = b["g_titre"], b["section:s1:0"], b["t_enonce"]
    programme = b["g_prog"]
    # before R23: the section waited under the post-it (≈ 520 px of blank under the title)
    assert section.y - title.bottom <= SECTION_GAP + 1
    assert section.y < programme.bottom
    assert statement.y > section.bottom
    # the full-width figure of the step never goes over the post-it (R26: reduced beside it,
    # right under the statement: test_r26_suivis.py)
    scene = b["scene"]
    assert scene.y >= statement.bottom


def test_old_lessons_keep_their_layout():
    b = boxes(False)
    # S08n as before: the title of step 1 waits under the post-it for its full-width figure
    assert b["section:s1:0"].y >= b["g_prog"].bottom
    assert round(b["section:s1:0"].y, 2) == 778.19
    assert round(b["t_enonce"].y, 2) == 878.7
