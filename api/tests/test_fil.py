"""S08k: lesson « au fil » (start, next step one step ahead, question, plan, repairs, forced
format), with simulated and scripted models: no paid call."""

import asyncio
import copy
import json
from dataclasses import replace
from typing import Any

import pytest

from app.generation.fil import Event, FilGenerator, FilRequestError, FilSession, matters
from app.generation.forced import (
    JSON_MARK,
    MAX_OPTIONAL,
    MAX_UNIONS,
    answer_schema,
    collapsed,
    decode,
    schema_cost,
)
from app.generation.prompts import LessonRequest, system_prompt
from app.providers.simulated import ScriptedLLM, SimulatedLLM, _long_enough
from app.scenario.prompt import EXAMPLES_DIR
from tests.test_generation import HAIKU, REQUEST, SONNET, dumps, limited
from tests.test_generation import RAW as _RAW

# S08o: au fil, a plan of at least 7 steps and steps of at least 3 beats (padded)
RAW = _long_enough(copy.deepcopy(_RAW))

RESERVOIR = _long_enough(json.loads((EXAMPLES_DIR / "reservoir.json").read_text(encoding="utf-8")))
CAHIER_REQ = LessonRequest(
    "Un réservoir conique se remplit d'eau.", "exercise", "terminale", "explique"
)
PLAN = [p["id"] for p in RESERVOIR["header"]["plan"]]  # s1..s7, s3 and s6 questions


def sim_generator(**kw: Any) -> tuple[FilGenerator, SimulatedLLM]:
    sim = SimulatedLLM()
    llm = limited(sim)
    return FilGenerator(replace(HAIKU, forced=False), llm_for=lambda spec: llm, **kw), sim


async def started(mode: str = "interactif") -> tuple[FilGenerator, FilSession, list[dict]]:
    g, _ = sim_generator()
    session = FilSession(CAHIER_REQ, mode)
    events = [e async for e in g.start(session)]
    await g.drain()  # S08k2: the end of the start stream is logged in background
    return g, session, events


class _SlowEnd:
    """A stream that gives the header and step 1 at once, then waits before its end."""

    def __init__(self) -> None:
        self.release = asyncio.Event()

    async def stream(self, request: Any):
        from app.providers.llm import LLMResponse
        from app.providers.registry import Usage

        text = json.dumps({"header": RESERVOIR["header"], "steps": [RESERVOIR["steps"][0]]})
        for k in range(0, len(text), 400):
            yield text[k : k + 400]
        await self.release.wait()
        yield LLMResponse(text, "haiku", Usage(input_tokens=900, output_tokens=700))


async def test_start_ends_as_soon_as_step_1_is_read_and_valid() -> None:
    slow = _SlowEnd()
    g = FilGenerator(replace(HAIKU, forced=False), llm_for=lambda spec: slow)
    session = FilSession(CAHIER_REQ)
    events = [e async for e in g.start(session)]  # returns while the stream still runs
    # C4: the first beat of step 1 alone, then the whole step
    assert [e["type"] for e in events] == ["header", "temps", "step", "end"]
    assert events[-1]["status"] == "valide" and session.ids() == ["s1"]
    assert g.records == [] and g.background  # the usage comes with the end of the stream
    slow.release.set()
    await g.drain()
    assert [(r.step, r.attempt, r.outcome) for r in g.records] == [("s1", "debut", "valide")]
    assert g.records[0].output_tokens == 700 and g.records[0].cost_usd > 0
    assert [m.role for m in session.turns] == ["user", "assistant"]


async def test_start_writes_header_and_step_1_only() -> None:
    g, session, events = await started()
    kinds = [e["type"] for e in events]
    assert kinds == ["header", "temps", "step", "end"]  # C4: step 1's first beat alone first
    assert events[2]["step"]["id"] == "s1" and events[-1]["status"] == "valide"
    assert session.ids() == ["s1"] and len(session.header.plan) == len(PLAN)
    assert [r.step for r in g.records] == ["s1"] and g.records[0].attempt == "debut"


async def test_next_steps_are_written_one_by_one_with_the_context() -> None:
    g, session, _ = await started()
    out = await g.next_step(session, "s1", [])
    assert out["type"] == "step" and out["step"]["id"] == "s2" and not out["rewritten"]
    # s2 starts playing: s2 is committed, s3 written
    out = await g.next_step(session, "s2", [])
    assert out["step"]["id"] == "s3" and session.ids() == ["s1", "s2"]
    # the conversation: start (user, assistant), then one (user, assistant) pair per step
    assert [m.role for m in session.turns] == ["user", "assistant", "user", "assistant"]
    assert json.loads(session.turns[-1].content)["step"]["id"] == "s2"
    assert [r.step for r in g.records] == ["s1", "s2", "s3"]
    assert all(r.attempt in ("debut", "suite") for r in g.records)


async def test_lesson_ends_after_the_last_step() -> None:
    g, session, _ = await started()
    after = "s1"
    for nxt in PLAN[1:]:
        out = await g.next_step(session, after, [])
        assert out["step"]["id"] == nxt
        after = nxt
    assert await g.next_step(session, after, []) == {"type": "end", "revision": 0}
    assert session.ids() == PLAN


async def test_prepared_step_kept_when_the_answer_is_right() -> None:
    g, session, _ = await started()
    await g.next_step(session, "s1", [])
    first = await g.next_step(session, "s2", [])  # s3 prepared while s2 plays
    await g.next_step(session, "s3", [])  # s4 prepared while the student thinks (s3 = question)
    calls = len(g.records)
    events = [Event("s3", "reponse", "12", True)]
    again = await g.next_step(session, "s3", events)
    assert not again["rewritten"] and len(g.records) == calls and first["step"]["id"] == "s3"


async def test_prepared_step_kept_after_a_wrong_answer_after_2_hints() -> None:
    """Q5 (DECISIONS 13/12 1 h 50, point 2): ajouter, jamais remplacer: the step prepared
    before the wrong answers is kept whole, a take-up written alone is added at its head."""
    g, session, _ = await started()
    for after in ("s1", "s2", "s3"):
        prepared = await g.next_step(session, after, [])
    calls = len(g.records)
    events = [
        Event("s3", "reponse", "3", False),
        Event("s3", "indice"),
        Event("s3", "indice"),
        Event("s3", "reponse", "5", False),
        Event("s3", "solution"),
    ]
    out = await g.next_step(session, "s3", events)
    assert out["rewritten"] and out["step"]["id"] == "s4" and session.discarded == 0
    said = [b["say"] for b in out["step"]["beats"]]
    kept = [b["say"] for b in prepared["step"]["beats"]]
    assert said[-len(kept) :] == kept  # the prepared step, whole, at the end
    assert len(g.records) > calls and all("remediation" in r.attempt for r in g.records[calls:])


async def test_rewrite_message_has_the_student_events() -> None:
    sim = SimulatedLLM()

    class Spy:
        name = "spy"

        def __init__(self) -> None:
            self.requests = []

        async def complete(self, request):
            self.requests.append(request)
            return await sim.complete(request)

        def stream(self, request):
            self.requests.append(request)
            return sim.stream(request)

    spy = Spy()
    llm = limited(spy)
    g = FilGenerator(HAIKU.__class__(**{**HAIKU.__dict__, "forced": False}), llm_for=lambda s: llm)
    session = FilSession(CAHIER_REQ)
    _ = [e async for e in g.start(session)]
    for after in ("s1", "s2", "s3"):
        await g.next_step(session, after, [])
    await g.next_step(session, "s3", [Event("s3", "ne_sais_pas"), Event("s3", "solution")])
    text = spy.requests[-1].messages[-1].content
    # R45: « Je ne sais pas » keeps the step prepared: the take-up alone is asked
    assert "« Je ne sais pas »" in text and "telle quelle" in text
    assert session.discarded == 0
    assert (
        spy.requests[-1].messages[0].content == spy.requests[1].messages[0].content
    )  # cached prefix


def test_matters() -> None:
    # Q4 (DECISIONS 12/12 22 h, point 4): any wrong answer, even corrected at the 1st hint
    assert matters([Event("s3", "reponse", "4", False)]) == ("s3:faux:4",)
    assert matters([Event("s3", "reponse", "4", True)]) == ()
    assert matters(
        [Event("s3", "indice"), Event("s3", "indice"), Event("s3", "reponse", "4", False)]
    )
    assert matters([Event("s3", "ne_sais_pas")]) and matters(
        [Event("s3", "question", "pourquoi ?")]
    )
    assert matters([Event("s3", "reponse", "4", True), Event("s3", "solution")]) == ()


async def test_expose_mode_has_no_question_step() -> None:
    g, session, _ = await started("expose")
    assert all(p.kind == "explain" for p in session.header.plan)
    after = "s1"
    for nxt in PLAN[1:]:
        out = await g.next_step(session, after, [])
        assert out["step"]["kind"] == "explain" and "question" not in out["step"]
        after = nxt
    # back to « interactif »: the kinds come back for the steps not written yet
    session2 = FilSession(CAHIER_REQ, "expose")
    g2, _ = sim_generator()
    _ = [e async for e in g2.start(session2)]
    out = await g2.next_step(session2, "s1", [], mode="interactif")
    out = await g2.next_step(session2, "s2", [])
    assert out["step"]["id"] == "s3" and out["step"]["kind"] == "question"


async def test_mode_change_keeps_the_prepared_step() -> None:
    """S13: the player applies the new mode at once; the prepared step keeps its text (no
    new call), the steps written after it are written in the new mode."""
    g, session, _ = await started()
    await g.next_step(session, "s1", [])
    await g.next_step(session, "s2", [])  # s3 (question) prepared
    calls = len(g.records)
    out = await g.next_step(session, "s2", [], mode="expose")
    assert not out["rewritten"] and out["step"]["id"] == "s3" and len(g.records) == calls
    assert session.mode == "expose"


async def test_question_inserts_a_mini_step() -> None:
    g, session, _ = await started()
    await g.next_step(session, "s1", [])  # s2 prepared
    out = await g.ask(session, "s1", "Pourquoi un cône ?", [])
    assert out["type"] == "step" and out["step"]["id"] == "q1"
    ids = [p["id"] for p in out["plan"]]
    # R45: a question about the lesson keeps the step prepared (another subject:
    # tests/test_r45_restes.py)
    assert ids[:3] == ["s1", "q1", "s2"] and session.discarded == 0
    assert session.ids() == ["s1", "q1"]
    nxt = await g.next_step(session, "q1", [])
    assert nxt["step"]["id"] == "s2"
    assert (
        "Pourquoi un cône ?" in session.turns[2].content
        and "<question>" in session.turns[2].content
    )


async def test_a_call_whose_step_is_thrown_away_by_a_question_is_stale() -> None:
    g, session, _ = await started()
    ahead = asyncio.create_task(g.next_step(session, "s1", []))  # s2 being written
    await asyncio.sleep(0)
    out = await g.ask(session, "s1", "Pourquoi ?", [])  # throws s2 away: q1 comes first
    assert out["step"]["id"] == "q1"
    assert await ahead == {"type": "stale"}  # the player drops it (S08k2)


async def test_plan_update_from_the_model() -> None:
    header = RAW["header"]
    step1, step2 = RAW["steps"][0], RAW["steps"][1]
    new_plan = copy.deepcopy(header["plan"][:2]) + [
        {"id": f"s9{k}", "title": "Bilan", "kind": "explain", "dur": 30} for k in range(5)
    ]
    replies = [
        dumps({"header": header, "steps": [step1]}),
        dumps({"plan": new_plan, "step": step2}),
    ]
    script = ScriptedLLM(replies=replies)
    llm = limited(script)
    g = FilGenerator(HAIKU, llm_for=lambda s: llm, system="SYSTEM")
    session = FilSession(REQUEST)
    _ = [e async for e in g.start(session)]
    out = await g.next_step(session, "s1", [])
    assert [p["id"] for p in out["plan"]] == ["s1", "s2", "s90", "s91", "s92", "s93", "s94"]
    # S08o: a plan shorter than the shortest plan is refused
    assert "at least 7" in g._with_plan(session, new_plan[:6], "s2")[1]
    # a plan that changes a step already written is refused (repair asked)
    bad = copy.deepcopy(new_plan)
    bad[0]["id"] = "s0"
    assert g._with_plan(session, bad, "s2")[1]


async def test_repairs_then_fallback_model_for_one_step() -> None:
    header = RAW["header"]
    step1, step2 = RAW["steps"][0], RAW["steps"][1]
    wrong = copy.deepcopy(step2)
    wrong["beats"][0]["do"] = [{"do": "erase", "ids": ["nothing_here"]}]
    main = ScriptedLLM(
        replies=[dumps({"header": header, "steps": [step1]})] + [dumps({"step": wrong})] * 3
    )
    backup = ScriptedLLM(replies=[dumps({"step": step2})])
    llms = {HAIKU.name: limited(main), SONNET.name: limited(backup)}
    g = FilGenerator(HAIKU, SONNET, llm_for=lambda s: llms[s.name], system="SYSTEM")
    session = FilSession(REQUEST)
    _ = [e async for e in g.start(session)]
    out = await g.next_step(session, "s1", [])
    assert out["step"]["id"] == "s2"
    labels = [(r.model, r.attempt, r.outcome) for r in g.records]
    assert labels[1:] == [
        ("haiku", "suite", "invalide"),
        ("haiku", "s2:reprise_1_partielle", "invalide"),  # D3: the faulty part only
        ("haiku", "s2:reprise_2_partielle", "invalide"),
        ("sonnet", "s2:escalade", "valide"),
    ]
    assert all(r.step == "s2" for r in g.records[1:])
    assert "refusé l'étape s2" in main.requests[2].messages[-1].content
    assert '"beats": {"0"' in main.requests[2].messages[-1].content  # D3: that beat only


async def test_next_step_errors() -> None:
    g, session, _ = await started()
    with pytest.raises(FilRequestError):
        await g.next_step(session, "s4", [])  # not written


async def test_concurrent_calls_share_the_prepared_step() -> None:
    g, session, _ = await started()
    a, b = await asyncio.gather(g.next_step(session, "s1", []), g.next_step(session, "s1", []))
    assert a["step"] == b["step"] and len(g.records) == 2


# --- forced format -----------------------------------------------------------------------------


def _walk(node: Any):
    if isinstance(node, dict):
        yield node
        for v in node.values():
            yield from _walk(v)
    elif isinstance(node, list):
        for v in node:
            yield from _walk(v)


def test_forced_schema_is_accepted_by_the_api_rules() -> None:
    schema = answer_schema()
    opt, uni = schema_cost(schema)
    assert opt <= MAX_OPTIONAL and uni <= MAX_UNIONS
    banned = {"minimum", "maximum", "minLength", "maxLength", "maxItems", "oneOf", "not", "pattern"}
    for node in _walk(schema):
        assert not banned & set(node), node
        if node.get("type") == "object":
            assert node.get("additionalProperties") is False
        if "anyOf" in node:
            assert "type" not in node and "properties" not in node
        if "minItems" in node:
            assert node["minItems"] in (0, 1)
    # the envelope is kept: step, its beats and their actions; the elements are JSON strings
    defs = schema["$defs"]
    assert {"Step", "Beat", "Draw", "Question", "PlanItem"} <= set(defs)
    assert defs["Draw"]["properties"]["el"]["description"].startswith(JSON_MARK)
    assert "Text" in collapsed() and "Step" not in collapsed()
    assert json.dumps(schema)  # serialisable, same bytes each call
    assert answer_schema() == schema


def test_forced_answer_is_decoded_before_validation() -> None:
    step = copy.deepcopy(RAW["steps"][0])
    for beat in step["beats"]:
        for action in beat.get("do", []):
            if action.get("do") == "draw":
                action["el"] = json.dumps(action["el"], ensure_ascii=False)
    out = decode({"step": step})
    assert out["step"] == RAW["steps"][0]


async def test_forced_format_goes_with_the_request() -> None:
    forced_step = copy.deepcopy(RAW["steps"][1])
    for beat in forced_step["beats"]:
        for action in beat.get("do", []):
            if action.get("do") == "draw":
                action["el"] = json.dumps(action["el"], ensure_ascii=False)
    replies = [
        dumps({"header": RAW["header"], "steps": [RAW["steps"][0]]}),
        dumps({"step": forced_step}),
    ]
    script = ScriptedLLM(replies=replies)
    llm = limited(script)
    g = FilGenerator(replace(HAIKU, forced=True), llm_for=lambda s: llm, system="SYSTEM")
    session = FilSession(REQUEST)
    _ = [e async for e in g.start(session)]
    assert script.requests[0].schema is None  # the start (header) is not forced
    out = await g.next_step(session, "s1", [])
    assert out["step"]["id"] == "s2"  # JSON strings decoded, then validated
    assert script.requests[1].schema == answer_schema()
    from app.providers.anthropic_llm import AnthropicLLM

    params = AnthropicLLM("k").params(script.requests[1])
    assert params["output_config"]["format"]["type"] == "json_schema"
    assert params["output_config"]["effort"] == HAIKU.effort


def test_prompt_size_and_fil_section() -> None:
    from app.generation.prompts import FIL_NEXT

    text = system_prompt()
    assert "Leçon au fil" in text
    # rough guard; the exact count is in docs (S13z2: follows the 12 000 limit of S13zb)
    assert len(text) / 3.2 < 12000 * 1.6
    assert "{events}" in FIL_NEXT


# --- routes ------------------------------------------------------------------------------------


def test_routes_start_next_and_question(monkeypatch: pytest.MonkeyPatch) -> None:
    from fastapi.testclient import TestClient

    from app.config import get_settings
    from app.main import app

    monkeypatch.setenv("LLM_PROVIDER", "simule")
    get_settings.cache_clear()
    try:
        client = TestClient(app)
        body = {"statement": "Un réservoir conique se remplit.", "fil_mode": "interactif"}
        with client.stream("POST", "/generation/fil", json=body) as res:
            text = "".join(res.iter_text())
            # S13e: never compressed nor buffered by a proxy (the board waited for the plan)
            assert "no-transform" in res.headers["cache-control"]
            assert res.headers["x-accel-buffering"] == "no"
        events = [json.loads(line[5:]) for line in text.splitlines() if line.startswith("data:")]
        assert [e["type"] for e in events] == ["session", "header", "temps", "step", "end"]
        sid = events[0]["id"]
        out = client.post(f"/generation/fil/{sid}/suite", json={"after": "s1", "events": []}).json()
        assert out["type"] == "step" and out["step"]["id"] == "s2"
        q = client.post(
            f"/generation/fil/{sid}/question", json={"after": "s1", "text": "Pourquoi ?"}
        ).json()
        assert q["step"]["id"] == "q1"
        assert client.post(f"/generation/fil/{sid}/suite", json={"after": "s5"}).status_code == 422
        assert client.post("/generation/fil/nope/suite", json={"after": "s1"}).status_code == 404
    finally:
        get_settings.cache_clear()
