"""M5 (trial run by Claude on 15/12, points 8 to 11): clean figures.

- a box of a diagram linked by an arrow with nothing written in it is refused;
- an arrow or a stroke linked to nothing, a label written more than twice in a figure, a
  figure of a notion with a single drawing are refused;
- a moving drawing that takes up a still one (two balls) erases it, by the code;
- the axis of a curve traced with the time covers the whole animation (widened by the code in
  the step that draws it, refused when drawn before);
- the prompt asks for it, with a cycle of two loops around a central node (two-way arrows of a
  `flow` drawn side by side);
- the hand-made examples and the bench of 14/12 (Haiku after Q10) pass.
No real call: scripted models only.
"""

from __future__ import annotations

import asyncio
import copy
import json
from pathlib import Path

from app.generation import banc_contenu as bc
from app.generation import propres
from app.generation.fil import FilGenerator, FilSession
from app.generation.prompts import FIL_NOTION, FIL_VARS, LessonRequest
from app.scenario.check import validate_step as check_step
from app.scenario.models import Header, Step
from app.scenario.prompt import EXAMPLES_DIR
from app.scenario.validate import validate_step
from tests.test_generation import HAIKU, ScriptedLLM, dumps, limited

ARCHIVES = Path(__file__).parents[2] / "docs" / "recette" / "contenu" / "archives"
BENCH = ARCHIVES / "visuel-2026-12-14" / "haiku-q10"
RESERVOIR = json.loads((EXAMPLES_DIR / "reservoir.json").read_text(encoding="utf-8"))


def _header(mode: str = "notion", **more) -> dict:
    return {
        "version": 1,
        "lang": "fr",
        "layout": "cahier",
        "title": "La circulation du sang",
        "mode": mode,
        "plan": [
            {"id": "s1", "title": "Le schéma", "kind": "explain", "dur": 40},
            {"id": "s2", "title": "La suite", "kind": "explain", "dur": 40},
        ],
        **more,
    }


def _step(items: list[dict], sid: str = "s1", fig: dict | None = None) -> dict:
    figure = {"type": "figure", "id": "f", "w": 560, "h": 420, "with": "t1", "items": items}
    return {
        "id": sid,
        "kind": "explain",
        "beats": [
            {
                "say": "Voici le schéma du trajet du sang.",
                "do": [
                    {"do": "draw", "el": {"type": "text", "id": "t1", "text": "Le trajet du sang"}},
                    {"do": "draw", "el": fig or figure},
                ],
            }
        ],
    }


BOX_A = {"type": "rect", "id": "b_c", "x": 40, "y": 160, "w": 140, "h": 60}
BOX_B = {"type": "rect", "id": "b_p", "x": 340, "y": 160, "w": 140, "h": 60}
ARROW = {"type": "arrow", "id": "a1", "x1": 180, "y1": 190, "x2": 340, "y2": 190}
LBL_A = {"type": "text", "id": "l_c", "text": "Cœur", "at": {"center": [110, 190]}, "size": "s"}
LBL_B = {
    "type": "text",
    "id": "l_p",
    "text": "Poumons",
    "at": {"near": "b_p", "side": "below"},
    "size": "s",
}


def test_an_empty_box_of_a_diagram_is_refused() -> None:
    msg = propres.error(_header(), [], _step([BOX_A, BOX_B, ARROW, LBL_A]))
    assert msg.startswith("figure_empty_node: step `s1`, figure `f`: the box `b_p`")
    assert '"near": "b_p"' in msg and "b_c" not in msg
    assert propres.error(_header(), [], _step([BOX_A, BOX_B, ARROW, LBL_A, LBL_B])) == ""
    # a shape that is not linked to another one by an arrow is not a box of a diagram
    assert propres.error(_header(), [], _step([BOX_A, BOX_B, LBL_A])) == ""


def test_a_stroke_linked_to_nothing_is_refused_axes_and_dashes_left_out() -> None:
    lone = {"type": "arrow", "id": "red", "x1": 250, "y1": 350, "x2": 300, "y2": 380}
    msg = propres.error(_header(), [], _step([BOX_A, LBL_A, BOX_B, LBL_B, ARROW, lone]))
    assert msg.startswith("figure_orphan:") and "`red`" in msg and "a1" not in msg
    named = {"type": "text", "id": "l_red", "text": "O₂", "at": {"near": "red", "side": "right"}}
    assert propres.error(_header(), [], _step([BOX_A, LBL_A, BOX_B, LBL_B, lone, named])) == ""
    dashed = {**lone, "type": "line", "dash": True}
    assert propres.error(_header(), [], _step([BOX_A, LBL_A, BOX_B, LBL_B, dashed])) == ""
    from_box = {**lone, "x1": 110, "y1": 222}  # starts on the edge of the heart
    assert propres.error(_header(), [], _step([BOX_A, LBL_A, BOX_B, LBL_B, from_box])) == ""


def test_a_label_written_three_times_in_a_figure_is_refused() -> None:
    def pct(k: int) -> dict:
        return {
            "type": "text",
            "id": f"p{k}",
            "text": "75 %",
            "at": {"center": [100 + 120 * k, 60]},
        }

    msg = propres.error(_header(), [], _step([BOX_A, LBL_A, BOX_B, pct(0), pct(1), pct(2)]))
    assert msg.startswith("figure_repeated:") and "« 75 % » is written 3 times" in msg
    assert propres.error(_header(), [], _step([BOX_A, LBL_A, BOX_B, pct(0), pct(1)])) == ""


def test_a_figure_of_a_notion_with_a_single_drawing_is_refused() -> None:
    disc = {"type": "circle", "id": "gr", "cx": 200, "cy": 200, "r": 40, "fill": "#C0392B"}
    lbl = {
        "type": "text",
        "id": "l_gr",
        "text": "globule rouge : oxygène",
        "at": {"near": "gr", "side": "below"},
    }
    msg = propres.error(_header(), [], _step([disc, lbl]))
    assert msg.startswith("figure_poor: step `s1`, figure `f` has a single drawing")
    assert propres.error(_header("exercise"), [], _step([disc, lbl])) == ""  # notions only
    assert propres.error(_header(), [], _step([disc, lbl, BOX_A])) == ""


# --- the fall of 15/12: one ball, an axis that covers the fall --------------------------------

FALL = _header(
    "exercise",
    title="Chute libre d'une balle lâchée de 45 m",
    vars=[{"name": "t", "unit": "s", "init": 0, "min": 0, "max": 3.03}],
    defs=[{"name": "y", "expr": "max(45 - 4.9 * t^2, 0)", "unit": "m"}],
)


def _fall_s1() -> dict:
    ball = {"type": "circle", "id": "ball", "cx": 200, "cy": 60, "r": 14, "fill": "#C0392B"}
    ground = {"type": "line", "id": "sol", "x1": 60, "y1": 380, "x2": 340, "y2": 380}
    tower = {"type": "rect", "id": "tour", "x": 60, "y": 60, "w": 80, "h": 320}
    return _step(
        [tower, ground, ball],
        fig={
            "type": "figure",
            "id": "scene",
            "w": 560,
            "h": 420,
            "with": "t1",
            "items": [tower, ground, ball],
        },
    )


def _fall_s2(xr_top: float = 3) -> dict:
    moving = {
        "type": "circle",
        "id": "ball_t",
        "in": "scene",
        "cx": 200,
        "cy": "380 - y * 320 / 45",
        "r": 14,
        "fill": "#C0392B",
    }
    axes = {
        "type": "axes",
        "id": "ax",
        "x": 60,
        "y": 40,
        "w": 420,
        "h": 300,
        "xr": [0, xr_top],
        "yr": [0, 50],
        "xlabel": "t (s)",
        "ylabel": "y (m)",
    }
    curve = {
        "type": "curve",
        "id": "y_curve",
        "on": "ax",
        "fn": "max(45 - 4.9 * x^2, 0)",
        "domain": [0, "t"],
    }
    return {
        "id": "s2",
        "kind": "explain",
        "beats": [
            {
                "say": "Lâchons la balle : elle tombe, et sa hauteur se trace à côté.",
                "do": [
                    {"do": "draw", "el": {"type": "text", "id": "t2", "text": "La chute"}},
                    {
                        "do": "draw",
                        "el": {
                            "type": "figure",
                            "id": "g",
                            "w": 520,
                            "h": 380,
                            "with": "t2",
                            "items": [axes, curve],
                        },
                    },
                    {"do": "draw", "el": moving},
                    {"do": "clock", "var": "t", "rate": 1},
                ],
            }
        ],
    }


def _walk(node):
    if isinstance(node, dict):
        yield node
        for v in node.values():
            yield from _walk(v)
    elif isinstance(node, list):
        for v in node:
            yield from _walk(v)


def _valid_s1(header: Header) -> Step:
    report = validate_step(_fall_s1(), header, [])
    assert report.ok, [str(e) for e in report.errors]
    return report.step


def test_the_still_ball_is_erased_when_the_moving_one_is_drawn() -> None:
    header = Header.model_validate(FALL)
    s1 = _valid_s1(header)
    raw = _fall_s2()
    fixes = propres.fix_raw(copy.deepcopy(raw), FALL, [s1])
    assert any(f[1] == "ball" and "erased before it is drawn" in f[2] for f in fixes)
    fixed: list = []
    step = check_step(raw, header, [s1], fixes=fixed)
    acts = [a.model_dump(by_alias=True) for a in step.beats[0].do]
    k = next(i for i, a in enumerate(acts) if a.get("el", {}).get("id") == "ball_t")
    assert acts[k - 1] == {"do": "erase", "ids": ["ball"]}  # in the same beat, just before
    assert any("'ball'" in f[2] for f in fixed)
    # the tower and the ground stay; no erase when nothing moves
    still = copy.deepcopy(raw)
    still["beats"][0]["do"][2]["el"]["cy"] = 200
    assert not [f for f in propres.fix_raw(still, FALL, [s1]) if "erased" in f[2]]


def test_the_time_axis_covers_the_fall_rounded_up() -> None:
    header = Header.model_validate(FALL)
    s1 = _valid_s1(header)
    fixed: list = []
    step = check_step(_fall_s2(3), header, [s1], fixes=fixed)
    axes = [el for el in _walk(step.model_dump(mode="json")) if el.get("type") == "axes"]
    assert axes[0]["xr"] == [0, 3.1]
    assert any("widened to [0, 3.1]" in f[2] for f in fixed)
    assert propres.nice_ceil(3.03) == 3.1 and propres.nice_ceil(56.5) == 57
    assert propres.nice_ceil(90) == 90
    report = validate_step(_fall_s2(3), header, [s1])
    assert report.ok, [str(e) for e in report.errors]
    # axes drawn in an earlier step: the code cannot widen them, the model is told
    early = _fall_s2(3)
    axes_fig = early["beats"][0]["do"][1]
    s2a = {
        "id": "s2",
        "kind": "explain",
        "beats": [{"say": "Le repère du temps.", "do": [early["beats"][0]["do"][0], axes_fig]}],
    }
    s2a["beats"][0]["do"][1]["el"]["items"] = [
        axes_fig["el"]["items"][0],
        {**axes_fig["el"]["items"][1], "domain": [0, 1]},
    ]
    header3 = _header("exercise", vars=FALL["vars"], defs=FALL["defs"])
    header3["plan"].append({"id": "s3", "title": "La chute", "kind": "explain", "dur": 40})
    later = {
        "id": "s3",
        "kind": "explain",
        "beats": [
            {
                "say": "La balle tombe.",
                "do": [
                    {
                        "do": "draw",
                        "el": {
                            "type": "curve",
                            "id": "yc",
                            "in": "g",
                            "on": "ax",
                            "fn": "45 - 4.9 * x^2",
                            "domain": [0, "t"],
                        },
                    },
                    {"do": "clock", "var": "t", "rate": 1},
                ],
            }
        ],
    }
    msg = propres.error(header3, [_fall_s1(), s2a], later)
    assert msg.startswith("axis_short: step `s3`: the axes `ax` stop at 3 but `t` runs to 3.03")
    assert '"xr": [0, 3.1]' in msg


def test_the_prompt_asks_for_it_with_a_cycle_of_two_loops() -> None:
    assert "jamais deux balles" in FIL_VARS and "`erase`" in FIL_VARS
    assert "deux boucles autour d'un nœud central" in FIL_NOTION
    assert "jamais une seule colonne" in FIL_NOTION and "au plus 2 fois" in FIL_NOTION


def test_the_two_arrows_of_a_loop_are_drawn_side_by_side() -> None:
    flow = {
        "type": "flow",
        "id": "fl",
        "x": 0,
        "y": 0,
        "boxes": [
            {"id": "p", "text": "Poumons", "row": 0, "col": 0},
            {"id": "c", "text": "Cœur", "row": 1, "col": 0},
            {"id": "o", "text": "Organes", "row": 2, "col": 0},
        ],
        "arrows": [
            {"a": "c", "b": "p"},
            {"a": "p", "b": "c"},
            {"a": "c", "b": "o"},
            {"a": "o", "b": "c"},
        ],
    }
    report = validate_step(_step([flow]), Header.model_validate(_header()), [])
    assert report.ok, [str(e) for e in report.errors]
    found = [el for el in _walk(report.step.model_dump(mode="json")) if el.get("type") == "arrow"]
    assert len(found) == 4
    assert abs(found[0]["x1"] - found[1]["x1"]) >= 20  # there and back, never on top
    assert propres.error(_header(), [], report.step) == ""


def test_the_hand_made_examples_and_the_bench_pass() -> None:
    for path in bc.HAND_MADE:
        raw = json.loads(path.read_text(encoding="utf-8"))
        steps = raw["steps"]
        assert not any(propres.error(raw["header"], steps[:i], s) for i, s in enumerate(steps))
        assert not any(
            propres.fix_raw(copy.deepcopy(s), raw["header"], steps[:i]) for i, s in enumerate(steps)
        )
    for path in sorted(BENCH.glob("*.scenario.json")):
        raw = json.loads(path.read_text(encoding="utf-8"))
        steps = raw["steps"]
        assert not any(propres.error(raw["header"], steps[:i], s) for i, s in enumerate(steps)), (
            path.name
        )


def test_refused_then_repaired_in_a_lesson_au_fil() -> None:
    header, s1, s2, s3 = RESERVOIR["header"], *RESERVOIR["steps"][:3]
    dirty = copy.deepcopy(s2)
    dirty["beats"][0]["do"].append(
        {
            "do": "draw",
            "el": {
                "type": "arrow",
                "id": "stray",
                "in": "scene",
                "x1": 650,
                "y1": 530,
                "x2": 720,
                "y2": 545,
            },
        }
    )
    llm = ScriptedLLM(
        replies=[
            dumps({"header": header, "steps": [s1]}),
            dumps({"step": dirty}),
            dumps({"step": s2}),
            dumps({"step": s3}),
        ]
    )

    async def go():
        g = FilGenerator(HAIKU, llm_for=lambda s: limited(llm), system="SYSTEM")
        session = FilSession(LessonRequest(header["title"], "exercise"), "expose")
        _ = [e async for e in g.start(session)]
        await g.drain()
        out = await g.next_step(session, "s1", [])
        return g, out

    g, out = asyncio.run(go())
    assert out["step"]["id"] == "s2"
    assert "stray" not in json.dumps(out["step"])
    refused = [r for r in g.records if r.step == "s2" and r.outcome != "valide"]
    assert refused and any("figure_orphan" in m for m in refused[0].error_messages)
    assert "figure_orphan" in llm.requests[-1].messages[4].content
