"""S08k2: layout of a lesson « au fil » on what was played (no hole in the notebook)."""

import copy
import json

from fastapi.testclient import TestClient

from app.main import app
from app.scenario.prompt import EXAMPLES_DIR
from app.scenario.timeline import Played, playing
from app.scenario.validate import _Pass, _Shared, validate_scenario

RESERVOIR = json.loads((EXAMPLES_DIR / "reservoir.json").read_text(encoding="utf-8"))


def laid_out(state: Played | None) -> tuple[_Pass, bool]:
    with playing(state):
        report = validate_scenario(copy.deepcopy(RESERVOIR))
        assert report.scenario is not None
        p = _Pass(report.scenario, len(report.scenario.steps), _Shared())
    return p, report.ok


def first_block_after(p: _Pass, step_id: str):
    i = [s.id for s in p.s.steps].index(step_id)
    nxt = sorted(
        (d for d in p.drawn.values() if d.step == i + 1 and d.id in p.flow_ids),
        key=lambda d: d.order,
    )
    return p.boxes[nxt[0].id]


def test_whole_scenarios_are_laid_out_as_before() -> None:
    whole, ok = laid_out(None)
    nothing_hidden, ok2 = laid_out(Played())
    assert ok and ok2
    # solutions shown: something is written under the "À toi" box, its place stays
    assert whole.height == nothing_hidden.height
    for sid in ("s3", "s6"):
        assert first_block_after(whole, sid).y > whole.boxes[f"ask:{sid}"].bottom


def test_hidden_solution_takes_no_place_and_the_box_place_is_used_again() -> None:
    whole, _ = laid_out(None)
    fil, ok = laid_out(Played(frozenset({"s3", "s6"})))
    assert ok
    for sid in ("s3", "s6"):
        ask = fil.boxes[f"ask:{sid}"]
        nxt = first_block_after(fil, sid)
        # the next block (a section title) goes where the erased box was: no hole
        assert ask.y - 1 <= nxt.y < ask.y + 40
    assert fil.height < whole.height - 500
    # what comes before the first question does not move
    assert fil.boxes["ask:s3"] == whole.boxes["ask:s3"]


def test_hidden_solution_leaves_the_frames_after_its_step() -> None:
    fil, _ = laid_out(Played(frozenset({"s3"})))
    i = [s.id for s in fil.s.steps].index("s3")
    secret = {d.id for d in fil.drawn.values() if d.step == i and d.beat.startswith("solution")}
    assert secret
    later = [f for f in fil.tl.frames if f.step > i]
    assert later and not any(secret & set(f.visible) for f in later)


def test_preparer_takes_what_was_played() -> None:
    client = TestClient(app)
    body = copy.deepcopy(RESERVOIR)
    whole = client.post("/scenario/preparer", json=body).json()
    body["fil"] = {"sans_solution": ["s3", "s6"]}
    fil = client.post("/scenario/preparer?partiel=1", json=body).json()
    assert whole["ok"] and fil["ok"]
    assert fil["layout"]["cahier"]["height"] < whole["layout"]["cahier"]["height"] - 500
    body["fil"] = {"sans_solution": "s3"}
    assert client.post("/scenario/preparer", json=body).status_code == 422
