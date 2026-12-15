"""R41 (test of 15/12, the cone live): an animation is seen whole.

The player (web vars.holdMotions) makes the next beat wait for the end of an animation; here,
the API side: an `animate` too short to be seen is played 3 s (the shortest of the cone made by
hand), and the camera of an animated beat frames the animated figure and its linked curve.
"""

from __future__ import annotations

import copy
import json
from pathlib import Path

from app.scenario.check import validate_scenario
from app.scenario.prepare import prepare_scenario
from app.scenario.prompt import EXAMPLES_DIR
from app.scenario.slips import ANIM_MIN_S, fix_slips

ROOT = Path(__file__).resolve().parents[2]
HAIKU_CONE = (
    ROOT / "docs/recette/contenu/archives/visuel-2026-12-14/haiku-q10/visuel-cone.scenario.json"
)


def _load(path: Path) -> dict:
    raw = json.loads(path.read_text(encoding="utf-8"))
    return raw.get("scenario", raw)


def _animates(raw: dict) -> list[dict]:
    out = []
    for step in raw["steps"]:
        beats = step["beats"] + ((step.get("question") or {}).get("solution") or [])
        out += [a for b in beats for a in b.get("do") or [] if a.get("do") == "animate"]
    return out


def test_short_animate_is_played_three_seconds():
    step = {
        "id": "s2",
        "beats": [{"say": "Regarde.", "do": [{"do": "animate", "var": "t", "to": 5, "dur": 1.5}]}],
        "question": {
            "solution": [
                {"say": "Voilà.", "do": [{"do": "animate", "var": "a", "to": 2, "dur": 2}]}
            ]
        },
    }
    fixes = fix_slips(step)
    assert (
        [a["dur"] for a in _animates({"steps": [step]})] == [ANIM_MIN_S, ANIM_MIN_S] == [3.0, 3.0]
    )
    assert fixes == [
        ("s2", "t", "animate dur 1.5 s -> 3 s (too short to be seen)"),
        ("s2", "a", "animate dur 2 s -> 3 s (too short to be seen)"),
    ]


def test_long_or_invalid_animate_untouched():
    step = {
        "id": "s1",
        "beats": [
            {
                "say": "x",
                "do": [
                    {"do": "animate", "var": "t", "to": 5, "dur": 3},
                    {"do": "animate", "var": "t", "to": 9, "dur": 12},
                    {"do": "animate", "var": "t", "to": 9, "dur": 0},  # refused by the schema
                    {"do": "animate", "var": "t", "to": 9, "dur": "2"},
                ],
            }
        ],
    }
    before = copy.deepcopy(step)
    assert fix_slips(step) == []
    assert step == before


def test_haiku_bench_short_animations_repaired_in_validation():
    """The bench of 14/12 (haiku-q10, dérivée: 2 s and 1.5 s) validates with 3 s, noted."""
    raw = _load(HAIKU_CONE.parent / "visuel-derivee.scenario.json")
    assert sorted(a["dur"] for a in _animates(raw) if a["dur"] < 3) == [1.5, 2.0]
    fixes: list = []
    scenario = validate_scenario(raw, complete=False, fixes=fixes)
    durs = [a.dur for s in scenario.steps for b in s.beats for a in b.do if a.do == "animate"]
    assert min(durs) >= ANIM_MIN_S
    assert sum("too short to be seen" in f[2] for f in fixes) == 2


def test_cone_made_by_hand_unchanged():
    raw = _load(EXAMPLES_DIR / "cone-cahier.json")
    assert [a["dur"] for a in _animates(raw)] == [3, 6]
    fixes: list = []
    validate_scenario(raw, fixes=fixes)
    assert not [f for f in fixes if "too short" in f[2]]


def _fig_box(el: dict, step: str, beat: str, order: list[tuple[str, str]]) -> list[float]:
    """Where a figure is at a beat (its last glide at or before it)."""
    x, y, w, h = el["box"]
    box = [x, y, w, h]
    at = order.index((step, beat))
    for g in el.get("glides") or []:
        if order.index((g["step"], g["beat"])) <= at:
            box = [g["x"], g["y"], w * g["scale"], h * g["scale"]]
    return box


def _contains(view: list[float], box: list[float]) -> bool:
    return (
        box[0] >= view[0] - 0.5
        and box[1] >= view[1] - 0.5
        and box[0] + box[2] <= view[0] + view[2] + 0.5
        and box[1] + box[3] <= view[1] + view[3] + 0.5
    )


def test_camera_of_an_animated_beat_frames_the_figure_and_its_curve():
    """Cone made by hand (cone and graph: two figures, glided side by side) and cone of Haiku
    (one figure with its axes and curve): the view of each animated beat shows them whole."""
    for raw, figures in (
        (_load(EXAMPLES_DIR / "cone-cahier.json"), {"cone", "graphe"}),
        (_load(HAIKU_CONE), {"scene"}),
    ):
        layout = prepare_scenario(raw)["layout"]
        camera = layout["cahier"]["camera"]
        order = [(c["step"], c["beat"]) for c in camera]
        animated = []
        for step in raw["steps"]:
            for k, beat in enumerate(step["beats"]):
                if any(a.get("do") in ("animate", "clock") for a in beat.get("do") or []):
                    animated.append((step["id"], f"beats[{k}]"))
        assert animated
        for sid, label in animated:
            entry = next(c for c in camera if (c["step"], c["beat"]) == (sid, label))
            assert set(entry.get("figures") or []) == figures, (sid, label)
            for f in figures:
                assert _contains(entry["view"], _fig_box(layout["els"][f], sid, label, order)), (
                    sid,
                    label,
                    f,
                )
