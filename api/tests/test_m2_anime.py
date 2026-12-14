"""M2 (bench « visuel » of 14/12): the variables declared in the header animate the scene.

- a step due to bring the scene to life that ignores a declared variable is refused, with a
  clear message (then let through and signalled);
- a step that binds the water and the curve to `t` and animates it passes;
- the prompt of each step tells the variables and what is already bound to them;
- the hand-made examples are unchanged (no refusal, nothing lost);
- the start and the plan of a notion ask to declare a quantity that changes.
No real call: scripted models only.
"""

from __future__ import annotations

import asyncio
import copy
import json
from pathlib import Path

from app.generation import anime
from app.generation import banc_contenu as bc
from app.generation.fil import FilGenerator, FilSession
from app.generation.prompts import (
    FIL_VARS,
    LessonRequest,
    fil_next_message,
    fil_plan_notion_message,
    fil_start_message,
)
from app.scenario.prompt import EXAMPLES_DIR
from tests.test_generation import HAIKU, ScriptedLLM, dumps, limited

RESERVOIR = json.loads((EXAMPLES_DIR / "reservoir.json").read_text(encoding="utf-8"))
BENCH = Path(__file__).parents[2] / "docs" / "recette" / "contenu" / "archives"
OPUS_CONE = BENCH / "visuel-2026-12-14" / "opus" / "visuel-cone.scenario.json"
MOVING = ("water", "surface", "stream", "h_curve", "h_dot")


def _dead(step: dict) -> dict:
    """The step without what moves: no drawing bound to `t`, no clock."""
    out = copy.deepcopy(step)
    for beat in out["beats"]:
        beat["do"] = [
            a
            for a in beat.get("do", [])
            if a.get("do") != "clock"
            and (a.get("el") or {}).get("id") not in MOVING
            and a.get("id") not in MOVING
        ]
    out["overlaps"] = [o for o in out.get("overlaps", []) if not set(o["ids"]) & set(MOVING)]
    return out


def _alive_at_the_end(step: dict) -> dict:
    """The dead step with one more beat that binds the water and the curve, then the clock (a
    repair keeps the beats already sent, F1: what moves comes after them)."""
    out = _dead(step)
    moving = [
        a
        for b in step["beats"]
        for a in b.get("do", [])
        if (a.get("el") or {}).get("id") in MOVING and a.get("do") == "draw"
    ]
    out["beats"].append(
        {
            "say": "Ouvrons le robinet : l'eau monte, et sa hauteur se trace à droite.",
            "do": [*moving, {"do": "clock", "var": "t", "rate": 3}],
        }
    )
    out["overlaps"] = step["overlaps"]
    return out


def test_the_scene_step_without_its_variable_is_refused_with_a_clear_message() -> None:
    header, s1, s2 = RESERVOIR["header"], RESERVOIR["steps"][0], RESERVOIR["steps"][1]
    assert anime.due_step(header, [s1]) == "s2"
    assert anime.error(header, [], s1) == ""  # the scene drawn still in step 1: not yet
    msg = anime.error(header, [s1], _dead(s2))
    assert msg.startswith("vars_unused: step `s2`")
    assert "`t`" in msg and "never animated" in msg and '"in": "scene"' in msg
    assert '"domain": [0, "t"]' in msg and '"do": "animate"' in msg
    assert anime.error(header, [s1], _alive_at_the_end(s2)) == ""
    assert anime.error(header, [s1], s2) == ""  # the water, the curve and the clock: passes


def test_only_bound_or_only_animated_is_not_enough() -> None:
    header, s1, s2 = RESERVOIR["header"], RESERVOIR["steps"][0], RESERVOIR["steps"][1]
    still = copy.deepcopy(s2)
    for beat in still["beats"]:
        beat["do"] = [a for a in beat.get("do", []) if a.get("do") != "clock"]
    assert "never animated" in anime.error(header, [s1], still)
    states = anime.states(header, [s1, s2])
    assert states[0].alive and {"water", "h_curve", "h_dot"} <= set(states[0].bound)


def test_a_question_of_method_is_skipped_and_a_mini_step_never_checked() -> None:
    header = copy.deepcopy(RESERVOIR["header"])
    header["plan"].insert(1, {"id": "s2_m", "title": "On fait quoi ?", "kind": "question",
                              "dur": 20, "genre": "methode"})  # fmt: skip
    assert anime.due_step(header, [RESERVOIR["steps"][0]]) == "s2"
    assert anime.error(header, RESERVOIR["steps"][:1], {"id": "q1", "kind": "explain",
                                                         "beats": []}) == ""  # fmt: skip


def test_the_bench_of_14_12_is_refused_where_it_failed_and_the_car_passes() -> None:
    cone = json.loads(OPUS_CONE.read_text(encoding="utf-8"))
    errors = [anime.error(cone["header"], cone["steps"][:i], s) for i, s in
              enumerate(cone["steps"])]  # fmt: skip
    assert [e.split(":")[0] for e in errors if e] == ["vars_unused"]
    car = json.loads((OPUS_CONE.parent / "visuel-voiture.scenario.json").read_text("utf-8"))
    assert not any(anime.error(car["header"], car["steps"][:i], s)
                   for i, s in enumerate(car["steps"]))  # fmt: skip


def test_the_hand_made_examples_are_unchanged() -> None:
    for path in bc.HAND_MADE:
        raw = json.loads(path.read_text(encoding="utf-8"))
        steps = raw["steps"]
        assert not any(anime.error(raw["header"], steps[:i], s) for i, s in enumerate(steps))
        check = bc.hand_made_check(path)
        assert check["lost"] == [] and check["messages"] == [], path.name
        assert len(check["after"]["animated_figures"]) == len(check["before"]["animated_figures"])


def _session(steps: int) -> FilSession:
    session = FilSession(LessonRequest(RESERVOIR["header"]["title"], "exercise"), "interactif")
    from app.scenario.models import Header, Step

    session.header = Header.model_validate(RESERVOIR["header"])
    session.steps = [Step.model_validate(s) for s in RESERVOIR["steps"][:steps]]
    return session


def test_the_step_prompt_tells_the_variables_and_what_is_bound() -> None:
    before = fil_next_message(_session(1), "s1", "s2")
    assert "Variables de la scène : `t` (0 à 33,5 min) : liés rien ; pas encore animée" in before
    assert "`defs` : `h`, `dhdt`" in before and "sinon refusé" in before
    after = fil_next_message(_session(2), "s2", "s3")
    assert "liés `water`, `surface`, `stream`, `h_curve`, `h_dot` ; animée" in after
    assert "sinon refusé" not in after.split("Variables de la scène")[1]
    # a lesson without variable: no line (no token spent)
    session = _session(1)
    session.header = session.header.model_copy(update={"vars": [], "defs": []})
    assert "Variables de la scène" not in fil_next_message(session, "s1", "s2")


def test_the_start_and_the_plan_of_a_notion_ask_to_declare_a_changing_quantity() -> None:
    req = LessonRequest("Une voiture passe de 0 à 100 km/h en 8 s.", "exercise")
    assert FIL_VARS in fil_start_message(req, "interactif")
    notion = LessonRequest("la descente de gradient", "notion")
    assert FIL_VARS in fil_plan_notion_message(notion, "interactif")
    assert "grandeur qui change" in FIL_VARS and "`vars`" in FIL_VARS


def test_refused_then_repaired_in_a_lesson_au_fil() -> None:
    header, s1, s2, s3 = RESERVOIR["header"], *RESERVOIR["steps"][:3]
    llm = ScriptedLLM(
        replies=[
            dumps({"header": header, "steps": [s1]}),
            dumps({"step": _dead(s2)}),
            dumps({"step": _alive_at_the_end(s2)}),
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
    assert any(a.get("do") == "clock" for b in out["step"]["beats"] for a in b.get("do", []))
    refused = [r for r in g.records if r.step == "s2" and r.outcome != "valide"]
    assert refused and any("vars_unused" in m for m in refused[0].error_messages)
    asked = llm.requests[-1].messages[4].content  # the repair asked
    assert "vars_unused" in asked and "`t`" in asked
    assert "Variables de la scène" in llm.requests[1].messages[2].content  # the step asked
