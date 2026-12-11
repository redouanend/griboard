"""S13m: the annex board (a mini-step of an intervention on a page of its own), the streamed
decision (the restated question said first). Simulated models only: no paid call."""

import json
from pathlib import Path

from app.generation.fil import _split
from app.scenario.layout import ANNEX_X0, CAHIER_W, is_annex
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
    """A2: an answer zone right of the notebook, level with the step being played."""
    out = client.post("/scenario/preparer?partiel=1", json=_cut_lesson()).json()
    assert out["errors"] == [], out["errors"]
    cahier = out["layout"]["cahier"]
    [page] = cahier["annexes"]
    assert page["step"] == "q1" and page["title"] == "Ta question"
    x, y, w, h = page["box"]
    assert x == ANNEX_X0 > CAHIER_W and w == CAHIER_W and h >= 900 and 0 <= y < 900
    assert cahier["width"] == ANNEX_X0 + CAHIER_W
    els = out["layout"]["els"]
    for el in ("q1_t", "q1_u"):  # in the zone, under its title
        bx, by = els[el]["box"][:2]
        assert y + 100 < by < y + h and bx >= ANNEX_X0
    # the notebook is never covered and goes on as if the zone were not there
    assert all(
        b["box"][0] + b["box"][2] <= CAHIER_W
        for b in cahier["blocks"]
        if not b["id"].startswith("q1_")
    )


def test_the_camera_goes_to_the_page_then_back_where_it_was(client) -> None:  # noqa: F811
    out = client.post("/scenario/preparer?partiel=1", json=_cut_lesson()).json()
    cam = out["layout"]["cahier"]["camera"]
    before = [c for c in cam if c["step"] == "s1"][-1]
    mini = [c for c in cam if c["step"] == "q1"]
    top = out["layout"]["cahier"]["annexes"][0]["box"][1]
    assert mini and all(c["view"][0] >= ANNEX_X0 for c in mini)
    assert mini[0]["view"][:2] == [ANNEX_X0, top]  # the top of the zone first
    after = [c for c in cam if c["step"] == "q1t"]
    assert after and after[0]["view"][0] + after[0]["view"][2] <= CAHIER_W + 1
    # nothing new below what the view showed: the camera stays exactly where it was
    assert abs(after[0]["view"][1] - before["view"][1]) < 900


def test_a_lesson_without_intervention_has_no_annex(client) -> None:  # noqa: F811
    raw = json.loads(RESERVOIR.read_text("utf-8"))
    out = client.post("/scenario/preparer?partiel=1", json=raw).json()
    assert out["errors"] == []
    assert "annexes" not in out["layout"]["cahier"]


# --- S13m point 2: the decision streamed (I2: the decision first, no restated question) -------


def test_a_field_is_read_once_whole() -> None:
    from app.generation.judge import streamed_field

    assert streamed_field('{"reformule": "Tu te demandes', "reformule") is None
    assert (
        streamed_field('{"reformule": "Tu dis \\"deux\\" ?", "fo', "reformule") == 'Tu dis "deux" ?'
    )
    assert streamed_field('{"reformule": "", "forme": "tableau"', "forme") == "tableau"


def test_the_decision_is_streamed_decision_first() -> None:
    import asyncio

    from app.generation.judge import decide_stream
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
    assert [k for k, _ in events] == ["forme", "decision"]
    assert events[0][1] == "tableau" and events[1][1].forme == "tableau"
    assert events[1][1].intentions == ["question_cours"] and events[1][1].resume == "auto"


def test_route_streams_the_first_sentence_then_the_answer(client) -> None:  # noqa: F811
    from tests.test_judge import start

    sid = start(client)
    url = f"/generation/fil/{sid}/intervention/flux"
    body = {"after": "s1", "text": "Pourquoi on garde ça en tête ?"}
    with client.stream("POST", url, json=body) as res:
        lines = [json.loads(x) for x in "".join(res.iter_text()).splitlines() if x.strip()]
    # I2: no restated question: the first sentence of the answer is the first thing said
    assert [x["type"] for x in lines] == ["forme", "debut", "intervention"]
    assert lines[1]["text"].startswith("Tu as bien vu")
    assert lines[-1]["forme"] == "orale" and lines[-1]["dit"]
    # off the subject: the first sentence is not streamed (said with the decision)
    body = {"after": "s1", "text": "Tu aimes le foot ?"}
    with client.stream("POST", url, json=body) as res:
        lines = [json.loads(x) for x in "".join(res.iter_text()).splitlines() if x.strip()]
    assert [x["type"] for x in lines] == ["forme", "intervention"]
    assert lines[-1]["forme"] == "recentrer"
