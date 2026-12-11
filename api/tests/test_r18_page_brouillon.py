"""R18 (DECISIONS 10/12 23 h 15): the answer page is a rough sheet. A question asked while an
annex page is open is written on that page, under what is already there, never on a second
page; a change of the main board's subject follows the rules of a change of notion; the
student's words to « On reprend ? » go through the tutor's decision. Simulated models only:
no paid call."""

import asyncio
import json

import pytest

from app.generation.fil import FilSession
from app.generation.presented import RESUME_QUESTION
from app.providers.simulated import SimulatedLLM
from app.scenario.layout import ANNEX_X0, annex_root, on_pages
from app.scenario.prepare import prepare_scenario
from tests.test_generation import limited
from tests.test_judge import start
from tests.test_s13 import _gen, _started

run = asyncio.run


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch):
    from fastapi.testclient import TestClient

    from app.config import get_settings
    from app.main import app

    monkeypatch.setenv("LLM_PROVIDER", "simule")
    monkeypatch.setenv("ECHANGES_MAX", "20")
    get_settings.cache_clear()
    try:
        with TestClient(app) as c:
            yield c
    finally:
        get_settings.cache_clear()


def _lesson(session: FilSession) -> dict:
    return {
        "header": session.header.model_dump(mode="json", by_alias=True, exclude_none=True),
        "steps": [
            s.model_dump(mode="json", by_alias=True, exclude_none=True) for s in session.steps
        ],
    }


def _layout(raw: dict, pages: dict[str, str] | None) -> dict:
    with on_pages(pages):
        out = prepare_scenario(json.loads(json.dumps(raw)), partial=True)
    assert out["ok"], out.get("problems") or out
    return out["layout"]


def _blocks_of(layout: dict, ids: set[str]) -> list[list[float]]:
    return [b["box"] for b in layout["cahier"]["blocks"] if b.get("id") in ids]


def _drawn(step: dict) -> set[str]:
    return {
        a["el"]["id"]
        for beat in step["beats"]
        for a in beat.get("do", [])
        if a.get("do") == "draw" and isinstance(a.get("el"), dict)
    }


# --- 1. the mini-step is written on the page open ---------------------------------------------


def test_a_question_on_the_open_page_is_written_on_it() -> None:
    async def go():
        g = _gen(limited(SimulatedLLM()))
        session = await _started(g)
        await g.next_step(session, "s1", [])  # s2 prepared
        first = await g.ask(session, "s1", "Montre le calcul", [], keep=True)
        assert first["step"]["id"] == "q1" and "page" not in first
        out = await g.ask(session, "q1", "Et le calcul du volume ?", [], page="q1")
        assert out["type"] == "step" and out["step"]["id"] == "q2"
        assert out["page"] == "q1" and session.pages == {"q2": "q1"}
        assert session.ids() == ["s1", "q1", "q2"]
        assert [p["id"] for p in out["plan"]][:4] == ["s1", "q1", "q2", "s2"]
        # told to the model: the same page, what is written there
        assert "**Même page**" in session.turns[-2].content
        # the step prepared after the page is kept, played after the page
        nxt = await g.next_step(session, "q2", [])
        assert nxt["step"]["id"] == "s2" and not nxt["rewritten"] and session.discarded == 0
        return session

    session = run(go())
    raw = _lesson(session)
    laid = _layout(raw, session.pages)
    pages = laid["cahier"]["annexes"]
    assert len(pages) == 1 and pages[0]["step"] == "q1" and pages[0]["steps"] == ["q1", "q2"]
    top, height = pages[0]["box"][1], pages[0]["box"][3]
    q1 = _blocks_of(laid, _drawn(raw["steps"][1]))
    q2 = _blocks_of(laid, _drawn(raw["steps"][2]))
    assert q1 and q2
    # q2 written under q1, inside the same page (which grows: the camera scrolls it)
    assert min(b[1] for b in q2) >= max(b[1] for b in q1)
    assert all(top <= b[1] and b[1] + b[3] <= top + height + 1 for b in q1 + q2)
    # the camera of q2 stays on the page, never on a second one
    views = [c["view"] for c in laid["cahier"]["camera"] if c["step"] == "q2"]
    assert views and all(top <= v[1] < top + height for v in views)
    # without the mapping (an older lesson): one page each, as before
    alone = _layout(raw, None)["cahier"]["annexes"]
    assert [a["step"] for a in alone] == ["q1", "q2"]


def test_three_questions_in_a_row_on_the_same_page() -> None:
    async def go():
        g = _gen(limited(SimulatedLLM()))
        session = await _started(g)
        await g.next_step(session, "s1", [])
        await g.ask(session, "s1", "Montre le calcul", [], keep=True)
        second = await g.ask(session, "q1", "Et le calcul du volume ?", [], page="q1")
        # the browser names the mini-step it plays: the page is found from it
        third = await g.ask(session, "q2", "Montre la formule du rayon", [], page="q2")
        assert second["page"] == third["page"] == "q1"
        assert session.ids() == ["s1", "q1", "q2", "q3"]
        assert session.pages == {"q2": "q1", "q3": "q1"}
        return session

    session = run(go())
    raw = _lesson(session)
    laid = _layout(raw, session.pages)
    pages = laid["cahier"]["annexes"]
    assert len(pages) == 1 and pages[0]["steps"] == ["q1", "q2", "q3"]
    tops = [min(b[1] for b in _blocks_of(laid, _drawn(s))) for s in raw["steps"][1:]]
    assert tops == sorted(tops)  # in order, in the zone
    lefts = [min(b[0] for b in _blocks_of(laid, _drawn(s))) for s in raw["steps"][1:]]
    assert all(x >= ANNEX_X0 for x in lefts)  # A2: right of the notebook
    with on_pages(session.pages):
        assert annex_root("q3") == "q1"


def test_a_page_question_goes_before_the_rest_of_the_step_cut() -> None:
    async def go():
        g = _gen(limited(SimulatedLLM()))
        session = await _started(g)
        step = session.steps[0]
        assert len(step.beats) >= 2
        first = await g.ask(session, "s1", "Montre le calcul", [], keep=True, cut=0)
        assert first["step"]["id"] == "q1" and "split" in first
        assert session.ids() == ["s1", "q1", "q1t"]
        out = await g.ask(session, "q1", "Et le calcul du volume ?", [], page="q1")
        assert out.get("page") == "q1" and out["step"]["id"] == "q2", out
        # on the page, right after q1; the rest of the step comes after the page
        assert session.ids() == ["s1", "q1", "q2", "q1t"]
        assert [p.id for p in session.header.plan][:4] == ["s1", "q1", "q2", "q1t"]
        return session

    session = run(go())
    laid = _layout(_lesson(session), session.pages)
    pages = laid["cahier"]["annexes"]
    assert len(pages) == 1 and pages[0]["steps"] == ["q1", "q2"]


def test_a_page_that_is_not_the_last_one_is_not_written_on_again() -> None:
    async def go():
        g = _gen(limited(SimulatedLLM()))
        session = await _started(g)
        await g.ask(session, "s1", "Montre le calcul", [], keep=True)
        assert g.open_page(session, "q1") == "q1"
        assert g.open_page(session, "s1") is None and g.open_page(session, "q9") is None

    run(go())


# --- 2. routes: the page open, a change of subject ---------------------------------------------


def _intervene(client, sid: str, after: str, text: str, page: str = "", question: str = ""):
    etat = {"page": page, "question": question}
    return client.post(
        f"/generation/fil/{sid}/intervention", json={"after": after, "text": text, "etat": etat}
    ).json()


def test_route_questions_on_the_open_page(client) -> None:
    sid = start(client)
    client.post(f"/generation/fil/{sid}/suite", json={"after": "s1"})
    out = _intervene(client, sid, "s1", "Tu peux me montrer le calcul ?")
    assert out["forme"] == "tableau" and out["page"] is None
    assert client.get(f"/generation/fil/{sid}/intervention/etape").json()["step"]["id"] == "q1"
    for n, text in enumerate(["Et le calcul du volume ?", "Montre la formule du rayon"], 2):
        out = _intervene(client, sid, f"q{n - 1}", text, page=f"q{n - 1}")
        assert out["forme"] == "tableau" and out["page"] == "q1"
        mini = client.get(f"/generation/fil/{sid}/intervention/etape").json()
        assert mini["step"]["id"] == f"q{n}" and mini["page"] == "q1"
    state = client.get(f"/generation/fil/{sid}").json()
    assert state["pages"] == {"q2": "q1", "q3": "q1"}
    # the browser lays it out with the pages: one page
    body = {"header": state["header"], "steps": state["steps"], "fil": {"pages": state["pages"]}}
    laid = client.post("/scenario/preparer?partiel=1", json=body).json()
    assert [a["steps"] for a in laid["layout"]["cahier"]["annexes"]] == [["q1", "q2", "q3"]]


def test_route_a_change_of_subject_goes_to_the_main_board(client) -> None:
    sid = start(client)
    client.post(f"/generation/fil/{sid}/suite", json={"after": "s1"})
    _intervene(client, sid, "s1", "Tu peux me montrer le calcul ?")
    client.get(f"/generation/fil/{sid}/intervention/etape")
    out = _intervene(client, sid, "q1", "Explique plutôt la loi de Torricelli", page="q1")
    assert out["page"] is None and out["plan"] is not None  # a change of notion, as before
    assert out["plan"].get("titre")
    assert client.get(f"/generation/fil/{sid}").json()["pages"] == {}


# --- 3. « On reprend ? » by the decision ---------------------------------------------------------


def test_route_on_reprend_is_decided_by_the_tutor(client) -> None:
    sid = start(client)
    client.post(f"/generation/fil/{sid}/suite", json={"after": "s1"})
    _intervene(client, sid, "s1", "Tu peux me montrer le calcul ?")
    client.get(f"/generation/fil/{sid}/intervention/etape")
    for text, choice in [
        ("Oui", "oui"),
        ("vas-y", "oui"),
        ("non", "non"),
        ("je veux revoir", "non"),
    ]:
        out = _intervene(client, sid, "q1", text, page="q1", question=RESUME_QUESTION)
        assert out["reprendre"] == choice, text
        assert out["forme"] == "orale" and out["page"] is None
    out = _intervene(
        client,
        sid,
        "q1",
        "attends, encore une chose : montre-moi le calcul du volume",
        page="q1",
        question=RESUME_QUESTION,
    )
    assert out["reprendre"] == "question" and out["forme"] == "tableau" and out["page"] == "q1"
    mini = client.get(f"/generation/fil/{sid}/intervention/etape").json()
    assert mini["page"] == "q1" and mini["step"]["id"] == "q2"


def test_on_reprend_not_asked_says_nothing(client) -> None:
    sid = start(client)
    out = _intervene(client, sid, "s1", "Oui")
    assert out["reprendre"] == ""
