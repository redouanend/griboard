"""M3 (bench Haiku after M2, 14/12): the curve bound to the time, the animation that follows the
time, a def that divides by zero at a bound, the failure of the derivative.

- a time variable (`t`, a unit of time) needs a curve traced with it (`"domain": [0, "t"]`) at
  the step due: refused once with a precise message, then let through (signalled);
- the drawings of a quantity of the time go through its def, `t` is animated: a second
  variable for the same quantity (`hh` beside `h(t)`) and the time animated backward without
  the voice saying it are refused, in the same repair as the other refusals;
- a def that does not evaluate on the range of its variables (the lying tank: division by zero
  at h = 0) is refused and asked again, never an exception up to the lesson;
- the derivative: two points of earlier steps brought together by `h` are declared by the
  code, no longer refused again and again;
- the hand-made examples are unchanged.
No real call: scripted or simulated models only.
"""

from __future__ import annotations

import asyncio
import copy
import json
from pathlib import Path

import pytest

from app.generation import anime
from app.generation import banc_contenu as bc
from app.generation.fil import FilGenerator, FilSession
from app.generation.prompts import LessonRequest, fil_next_message, fil_start_message
from app.scenario.check import ScenarioInvalid, mended_header, validate_header
from app.scenario.header_defs import domain_errors
from app.scenario.models import Header, Step
from app.scenario.prompt import EXAMPLES_DIR
from app.scenario.timeline import header_env_partial
from app.scenario.validate import validate_scenario, validate_step
from tests.test_c5_depart_reel import Spoiling, _events
from tests.test_generation import HAIKU, ScriptedLLM, dumps, limited
from tests.test_judge import client  # noqa: F401 - fixture

RESERVOIR = json.loads((EXAMPLES_DIR / "reservoir.json").read_text(encoding="utf-8"))
BENCH = Path(__file__).parents[2] / "docs" / "recette" / "contenu" / "archives"
M2 = BENCH / "visuel-2026-12-14" / "haiku-m2"
TANK = "Q / (2 * sqrt(R^2 - (R - h)^2) * L)"  # the def that killed the tank (14/12)


def _bench(name: str) -> dict:
    return json.loads((M2 / f"visuel-{name}.scenario.json").read_text(encoding="utf-8"))


def _without_curve(step: dict) -> dict:
    """Step 2 of the reservoir without its curve h(t) (the water, the point and the clock
    stay: `vars_unused` passes, only the curve is missing)."""
    out = copy.deepcopy(step)
    for beat in out["beats"]:
        beat["do"] = [
            a
            for a in beat.get("do", [])
            if (a.get("el") or {}).get("id") != "h_curve" and a.get("id") != "h_curve"
        ]
    out["overlaps"] = [o for o in out.get("overlaps", []) if "h_curve" not in o["ids"]]
    return out


# --- 1: the curve bound to the time ----------------------------------------------------------


def test_a_time_needs_a_traced_curve_at_the_step_due() -> None:
    header, s1, s2 = RESERVOIR["header"], *RESERVOIR["steps"][:2]
    assert anime.time_vars(header) == ["t"]
    assert anime.traced_curves(header, [s1, s2], "t") == ["h_curve"]
    msg = anime.error(header, [s1], _without_curve(s2))
    assert msg.startswith("curve_missing: step `s2`: `t` is a time")
    assert '"domain": [0, "t"]' in msg and '"in": "scene"' in msg and "`h`" in msg
    assert "vars_unused" not in msg  # the water and the point still move with `t`
    assert anime.error(header, [s1], s2) == ""
    # not a time (the derivative's `h`, no unit): no curve asked
    der = _bench("derivee")
    assert anime.time_vars(der["header"]) == []
    unit = copy.deepcopy(header)
    unit["vars"][0] = {**unit["vars"][0], "name": "duree"}  # a unit of time, another name
    assert anime.time_vars(unit) == ["duree"]


def test_the_curve_refused_once_then_passes_in_a_lesson_au_fil() -> None:
    header, s1, s2, s3 = RESERVOIR["header"], *RESERVOIR["steps"][:3]
    llm = ScriptedLLM(
        replies=[
            dumps({"header": header, "steps": [s1]}),
            dumps({"step": _without_curve(s2)}),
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
    refused = [r for r in g.records if r.step == "s2" and r.outcome != "valide"]
    assert len(refused) == 1 and any("curve_missing" in m for m in refused[0].error_messages)
    asked = llm.requests[-1].messages[4].content  # the repair asked
    assert "curve_missing" in asked and '"domain": [0, "t"]' in asked
    step_asked = llm.requests[1].messages[2].content
    assert "aucune courbe tracée" in step_asked and "`t` est le temps" in step_asked


def test_the_curve_still_missing_after_the_repair_is_signalled_only(caplog) -> None:
    header, s1, s2 = RESERVOIR["header"], *RESERVOIR["steps"][:2]
    dead = _without_curve(s2)
    llm = ScriptedLLM(
        replies=[
            dumps({"header": header, "steps": [s1]}),
            dumps({"step": dead}),
            dumps({"step": dead}),
        ]
    )

    async def go():
        g = FilGenerator(HAIKU, llm_for=lambda s: limited(llm), system="SYSTEM")
        session = FilSession(LessonRequest(header["title"], "exercise"), "expose")
        _ = [e async for e in g.start(session)]
        await g.drain()
        return await g.next_step(session, "s1", [])

    with caplog.at_level("WARNING"):
        out = asyncio.run(go())
    assert out["step"]["id"] == "s2"  # never a lost lesson
    assert "signalled (curve_missing)" in caplog.text


# --- 2: the animation follows the time --------------------------------------------------------


def test_the_cone_of_haiku_animates_a_second_variable_refused() -> None:
    cone = _bench("cone")
    head, steps = cone["header"], cone["steps"]
    assert anime.twins(head) == {"hh": ("h", "t")}
    found = {
        s["id"]: anime.error(head, steps[:i], s)
        for i, s in enumerate(steps)
        if anime.error(head, steps[:i], s)
    }
    assert set(found) == {"s2", "s4", "s5"}
    lines = found["s2"].split("\n")  # every refusal in the same repair
    assert [line.split(":")[0] for line in lines] == [
        "vars_unused",
        "curve_missing",
        "time_double",
    ]
    assert "`hh` is animated by hand while the def `h`" in lines[2]
    assert '"var": "t"' in lines[2]
    assert "`hh`" not in lines[0]  # the twin is never asked to come alive
    assert found["s4"].startswith("time_double: step `s4`")


def test_the_time_never_runs_backward_unless_the_voice_says_it() -> None:
    car = _bench("voiture")
    head, steps = car["header"], car["steps"]
    msg = anime.error(head, steps[:3], steps[3])  # s3: t from 4 back to 1
    assert msg.startswith("time_back: step `s3`: the time `t` is animated from 4 back to 1")
    assert '"do": "set"' in msg
    said = copy.deepcopy(steps[3])
    for beat in said["beats"]:
        if any(a.get("do") == "animate" for a in beat.get("do", [])):
            beat["say"] = "Revenons à une seconde : " + beat["say"]
    assert anime.error(head, steps[:3], said) == ""
    jumped = copy.deepcopy(steps[3])  # a `set` is an explicit jump
    for beat in jumped["beats"]:
        for a in beat.get("do", []):
            if a.get("do") == "animate":
                a.clear()
                a.update({"do": "set", "var": "t", "value": 1.0})
    assert anime.error(head, steps[:3], jumped) == ""
    # « aller-retour » is not a reason given (the spring of Haiku)
    spring = _bench("ressort")
    msg = anime.error(spring["header"], spring["steps"][:4], spring["steps"][4])
    assert msg.startswith("time_back: step `s4`")


def test_the_prompts_tell_the_time() -> None:
    req = LessonRequest("Une voiture passe de 0 à 100 km/h en 8 s.", "exercise")
    start = fil_start_message(req, "interactif")
    assert anime.FIL_TIME in start and '"domain": [0, "t"]' in anime.FIL_TIME
    assert "jamais une 2e variable" in anime.FIL_TIME and "bornes comprises" in anime.FIL_TIME
    session = FilSession(LessonRequest(RESERVOIR["header"]["title"], "exercise"), "interactif")
    session.header = Header.model_validate(RESERVOIR["header"])
    session.steps = [Step.model_validate(s) for s in RESERVOIR["steps"][:1]]
    note = fil_next_message(session, "s1", "s2")
    assert "aucune courbe tracée" in note and 'courbe `domain: [0, "t"]` tracée' in note
    session.steps = [Step.model_validate(s) for s in RESERVOIR["steps"][:2]]
    after = fil_next_message(session, "s2", "s3")
    assert "courbe tracée `h_curve`" in after and "le temps ne recule pas" in after


# --- 3: a def that divides by zero at a bound -------------------------------------------------


def _tank_header() -> dict:
    head = copy.deepcopy(RESERVOIR["header"])
    head["vars"] = [{"name": "h", "unit": "m", "init": 0.0, "min": 0.0, "max": 2.0}]
    head["consts"] = [
        {"name": "R", "value": 1.0},
        {"name": "L", "value": 5.0},
        {"name": "Q", "value": 0.2},
    ]
    head["defs"] = [{"name": "dhdt", "unit": "m/min", "expr": TANK}]
    return head


def test_a_def_dividing_by_zero_at_a_bound_is_refused_with_where() -> None:
    head = _tank_header()
    for check in (validate_header, lambda h: mended_header(h)[0]):
        with pytest.raises(ScenarioInvalid) as err:
            check(head)
        text = str(err.value)
        assert "header.defs[0]{dhdt}.expr" in text and "h = 0 (min)" in text
        assert "division by zero" in text and "max(<denominator>, 0.001)" in text
    guarded = copy.deepcopy(head)
    guarded["defs"][0]["expr"] = "Q / (2 * max(sqrt(R^2 - (R - h)^2), 0.01) * L)"
    validate_header(guarded)  # guarded: passes
    narrowed = copy.deepcopy(head)
    narrowed["vars"][0].update({"init": 0.1, "min": 0.1, "max": 1.9})
    validate_header(narrowed)  # the range where it is defined: passes


def test_a_def_undefined_never_raises_from_the_validator() -> None:
    header = Header.model_validate(_tank_header())  # past the header check (old lessons)
    assert domain_errors(header)
    env = header_env_partial(header, {"h": 0.0})
    assert "dhdt" not in env and env["h"] == 0.0
    step = copy.deepcopy(RESERVOIR["steps"][0])
    step["beats"].append(
        {
            "say": "La vitesse de montée vaut tant.",
            "do": [{"do": "draw", "el": {"type": "text", "id": "t_v", "text": "v = {{dhdt:2}}"}}],
        }
    )
    report = validate_step(step, header, [])  # no exception
    assert not report.ok and any("division by zero" in str(e) for e in report.errors)
    whole = validate_scenario({"header": _tank_header(), "steps": [step]}, complete=False)
    assert not whole.ok  # refused by the header check, no exception


def test_a_start_with_the_tank_def_is_asked_again_never_a_crash(client, monkeypatch) -> None:  # noqa: F811
    import app.routes.generation as gen

    class Tank(Spoiling):
        def reply_for(self, request):
            text = super().reply_for(request)
            first = request.messages[0].content if request.messages else ""
            if len(request.messages) == 1 and "Leçon au fil" in first and not self.spoil:
                answer = json.loads(text)
                if answer.get("header", {}).get("defs") and not getattr(self, "done", False):
                    self.done = True
                    answer["header"]["defs"].append({"name": "bad", "expr": "1 / t"})
                    return json.dumps(answer, ensure_ascii=False)
            return text

    llm = Tank()
    monkeypatch.setattr(gen, "get_llm", lambda *a, **k: llm)
    statement = "Un réservoir conique se remplit à débit constant."
    with client.stream("POST", "/generation/fil", json={"statement": statement}) as res:
        assert res.status_code == 200, res.read()
        events = _events("".join(res.iter_text()))
    assert events[-1]["status"] == "valide", events[-1]
    repairs = [a for a in llm.asked if a != "debut"]
    assert len(repairs) == 1 and "header.defs[" in repairs[0] and "t = 0 (min)" in repairs[0]


# --- 4: the derivative ------------------------------------------------------------------------


def test_points_brought_together_by_h_are_declared_not_refused_again() -> None:
    der = _bench("derivee")
    header = validate_header(der["header"])
    previous = []
    for raw in der["steps"][:3]:
        previous.append(validate_step(raw, header, previous).step)
    step = copy.deepcopy(der["steps"][3])  # s3: h goes to its min, `b` reaches `a`
    for beat in step["beats"]:
        for a in beat.get("do", []):
            if a.get("do") == "animate":
                a["to"] = 0.05
    report = validate_step(step, header, previous)
    assert report.ok, [str(e) for e in report.errors]
    assert any("overlap of 'a' and 'b' declared" in f.msg for f in report.fixes)
    assert {"a", "b"} in [set(o.ids) for o in report.step.overlaps]


# --- 5: the hand-made examples ----------------------------------------------------------------


def test_the_hand_made_examples_are_unchanged() -> None:
    for path in [*bc.HAND_MADE, *sorted(EXAMPLES_DIR.glob("*.json"))]:
        raw = json.loads(path.read_text(encoding="utf-8"))
        steps = raw["steps"]
        assert not any(anime.error(raw["header"], steps[:i], s) for i, s in enumerate(steps))
        assert domain_errors(Header.model_validate(raw["header"])) == [], path.name
