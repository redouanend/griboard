"""S13m: the annex board (a mini-step of an intervention on a page of its own), the streamed
decision (the restated question said first). Simulated models only: no paid call."""

import json
from pathlib import Path

from app.generation.fil import _split
from app.scenario.layout import ANNEX_Y0, is_annex
from app.scenario.models import Step
from tests.test_judge import client  # noqa: F401 - fixture

RESERVOIR = Path(__file__).parents[1] / "app/scenario/exemples/reservoir.json"


def _cut_lesson() -> dict:
    """The reservoir's first step cut after its first beat, a mini-step `q1` in between."""
    raw = json.loads(RESERVOIR.read_text("utf-8"))
    s1 = Step.model_validate(raw["steps"][0])
    head, tail = _split(s1, "q1", 0)
    mini = {
        "id": "q1",
        "kind": "explain",
        "beats": [
            {
                "say": "Autrement dit.",
                "do": [{"do": "draw", "el": {"type": "text", "id": "q1_t", "text": "2 + 3 = 5"}}],
            },
            {
                "say": "Et encore.",
                "do": [{"do": "draw", "el": {"type": "text", "id": "q1_u", "text": "5 - 3 = 2"}}],
            },
        ],
    }
    plan = raw["header"]["plan"]
    item = {"kind": "explain", "dur": 10}
    raw["header"]["plan"] = [
        plan[0],
        {"id": "q1", "title": "Ta question", **item},
        {"id": "q1t", "title": plan[0]["title"], **item},
        *plan[1:],
    ]
    dump = {"mode": "json", "exclude_unset": True, "by_alias": True}
    steps = [head.model_dump(**dump), mini, tail.model_dump(**dump), *raw["steps"][1:]]
    return {"header": raw["header"], "steps": steps}


def test_only_a_mini_step_is_an_annex() -> None:
    assert is_annex("q1") and is_annex("q12")
    assert not is_annex("q1t") and not is_annex("s1") and not is_annex("question")


def test_a_mini_step_is_laid_out_on_an_annex_page(client) -> None:  # noqa: F811
    out = client.post("/scenario/preparer?partiel=1", json=_cut_lesson()).json()
    assert out["errors"] == [], out["errors"]
    cahier = out["layout"]["cahier"]
    [page] = cahier["annexes"]
    assert page["step"] == "q1" and page["title"] == "Ta question"
    x, y, w, h = page["box"]
    assert y == ANNEX_Y0 and h >= 900 and x == 0
    els = out["layout"]["els"]
    for el in ("q1_t", "q1_u"):  # on the page, under its title
        assert y + 100 < els[el]["box"][1] < y + h
    # the notebook does not reach the page and goes on as if it were not there
    assert cahier["height"] < ANNEX_Y0
    assert all(b["box"][1] < ANNEX_Y0 for b in cahier["blocks"] if not b["id"].startswith("q1_"))


def test_the_camera_goes_to_the_page_then_back_where_it_was(client) -> None:  # noqa: F811
    out = client.post("/scenario/preparer?partiel=1", json=_cut_lesson()).json()
    cam = out["layout"]["cahier"]["camera"]
    before = [c for c in cam if c["step"] == "s1"][-1]
    mini = [c for c in cam if c["step"] == "q1"]
    assert mini and all(c["view"][1] >= ANNEX_Y0 for c in mini)
    assert mini[0]["view"][1] == ANNEX_Y0  # the top of the page first
    after = [c for c in cam if c["step"] == "q1t"]
    assert after and after[0]["view"][1] < ANNEX_Y0
    # nothing new below what the view showed: the camera stays exactly where it was
    assert abs(after[0]["view"][1] - before["view"][1]) < 900


def test_a_lesson_without_intervention_has_no_annex(client) -> None:  # noqa: F811
    raw = json.loads(RESERVOIR.read_text("utf-8"))
    out = client.post("/scenario/preparer?partiel=1", json=raw).json()
    assert out["errors"] == []
    assert "annexes" not in out["layout"]["cahier"]


# --- S13m point 2: the decision streamed, the restated question first ------------------------


def test_a_field_is_read_once_whole() -> None:
    from app.generation.judge import streamed_field

    assert streamed_field('{"reformule": "Tu te demandes', "reformule") is None
    assert (
        streamed_field('{"reformule": "Tu dis \\"deux\\" ?", "fo', "reformule") == 'Tu dis "deux" ?'
    )
    assert streamed_field('{"reformule": "", "forme": "tableau"', "forme") == "tableau"


def test_the_decision_is_streamed_restated_question_first() -> None:
    import asyncio

    from app.generation.judge import SIMULATED_RESTATED, decide_stream
    from app.providers.simulated import SimulatedLLM
    from tests.test_judge import SPEC

    async def run() -> list[tuple[str, object]]:
        out = []
        async for item in decide_stream(
            "Montre-moi le calcul",
            statement="Un réservoir.",
            plan=["A"],
            step_title="A",
            sentence="On voit.",
            spec=SPEC,
            llm=SimulatedLLM(),
        ):
            out.append(item)
        return out

    events = asyncio.run(run())
    assert [k for k, _ in events] == ["reformule", "forme", "decision"]
    assert events[0][1] == SIMULATED_RESTATED and events[1][1] == "tableau"
    assert events[2][1].forme == "tableau" and events[2][1].reformule == SIMULATED_RESTATED


def test_route_streams_the_restated_question_then_the_answer(client) -> None:  # noqa: F811
    from tests.test_judge import start

    sid = start(client)
    url = f"/generation/fil/{sid}/intervention/flux"
    body = {"after": "s1", "text": "Pourquoi on garde ça en tête ?"}
    with client.stream("POST", url, json=body) as res:
        lines = [json.loads(x) for x in "".join(res.iter_text()).splitlines() if x.strip()]
    kinds = [x["type"] for x in lines if x["type"] != "debut"]  # S13r: the first sentence
    assert kinds == ["forme", "reformule", "intervention"] or kinds == [
        "reformule",
        "forme",
        "intervention",
    ]
    assert [x["type"] for x in lines][-1] == "intervention"
    assert lines[-1]["forme"] == "orale" and lines[-1]["dit"]
    assert "c'est ça" not in lines[-1]["dit"]  # said first, not again
    # off the subject: nothing restated
    body = {"after": "s1", "text": "Tu aimes le foot ?"}
    with client.stream("POST", url, json=body) as res:
        lines = [json.loads(x) for x in "".join(res.iter_text()).splitlines() if x.strip()]
    assert [x["type"] for x in lines] == ["forme", "intervention"]
    assert lines[-1]["forme"] == "recentrer"
