"""S08m: Haiku « au fil » after the measure: escalation without prefill, error texts in the
journal and the synthesis, length reminder, forced format off, acceptance run « au fil »."""

import copy
import json
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest

from app.generation.fil import Event, FilGenerator, FilSession
from app.generation.fil_compare import compare_fil, frequent_errors, hidden_solutions, render
from app.generation.journal import CallRecord, JsonlJournal, error_messages
from app.generation.prompts import fil_next_message
from app.providers.anthropic_llm import AnthropicLLM
from app.providers.errors import ProviderHTTPError, ProviderPrefillError
from app.providers.llm import LLMRequest, request_for
from app.providers.registry import get_registry
from app.providers.simulated import ScriptedLLM, SimulatedLLM, _long_enough
from app.scenario.recette import with_fil
from app.scenario.report import Problem
from tests.test_generation import HAIKU, REQUEST, SONNET, dumps, limited
from tests.test_generation import RAW as _RAW

# S08o: au fil, a plan of at least 7 steps and steps of at least 3 beats (padded)
RAW = _long_enough(copy.deepcopy(_RAW))


class _NoPrefill(ScriptedLLM):
    """A scripted model that refuses a conversation ending with an assistant message, like
    the 5.5 models do (HTTP 400)."""

    def _next(self, request: LLMRequest) -> str:
        if request.messages and request.messages[-1].role == "assistant":
            self.requests.append(request)
            raise ProviderHTTPError(400, "This model does not support assistant message prefill")
        return super()._next(request)


def _wrong(step: dict) -> dict:
    bad = copy.deepcopy(step)
    bad["beats"][0]["do"] = [{"do": "erase", "ids": ["nothing_here"]}]
    return bad


# --- prefill ---------------------------------------------------------------------------------


def test_prefill_setting_per_model() -> None:
    reg = get_registry()
    for name in ("haiku", "sonnet", "opus", "sonnet-bas", "opus-bas"):
        assert reg.get(name).prefill is False, name
    assert reg.get("gemini-flash").prefill is True  # not set: allowed
    assert not reg.get("haiku").forced  # S08m: format_force = false everywhere
    assert not any(m.forced for m in reg.models.values())


def test_the_anthropic_adapter_never_sends_a_prefill_to_a_model_that_refuses_it() -> None:
    from app.providers.llm import LLMMessage

    convo = [LLMMessage("user", "u"), LLMMessage("assistant", "{")]
    with pytest.raises(ProviderPrefillError):
        AnthropicLLM("k").params(request_for(SONNET, "S", convo))
    allowed = replace(SONNET, prefill=True)
    assert AnthropicLLM("k").params(request_for(allowed, "S", convo))["messages"][-1]["role"] == (
        "assistant"
    )


async def test_escalation_of_step_1_ends_with_a_user_message() -> None:
    """Énoncé 04 of the measure: step 1 refused 3 times by Haiku, then Sonnet got the start
    conversation ending with the start answer (HTTP 400). It now ends with the errors."""
    header, step1 = RAW["header"], RAW["steps"][0]
    bad = _wrong(step1)
    main = ScriptedLLM(
        replies=[dumps({"header": header, "steps": [bad]})] + [dumps({"step": bad})] * 2
    )
    backup = _NoPrefill(replies=[dumps({"step": step1})])
    llms = {HAIKU.name: limited(main), SONNET.name: limited(backup)}
    g = FilGenerator(HAIKU, SONNET, llm_for=lambda s: llms[s.name], system="SYSTEM")
    session = FilSession(REQUEST)
    events = [e async for e in g.start(session)]
    await g.drain()
    assert events[-1]["status"] == "valide", events[-1]
    assert [(r.model, r.attempt, r.outcome) for r in g.records][-1] == (
        "sonnet",
        "s1:escalade",
        "valide",
    )
    sent = backup.requests[-1].messages
    assert sent[-1].role == "user" and "refusé l'étape s1" in sent[-1].content
    assert "nothing_here" in sent[-1].content  # the errors of the start answer
    assert sent[-2].role == "assistant"  # the start answer stays as context
    for req in main.requests:  # Haiku's repairs end with a user message too
        assert req.messages[-1].role == "user"


async def test_escalation_of_a_next_step_with_a_refusing_fake() -> None:
    header, step1, step2 = RAW["header"], RAW["steps"][0], RAW["steps"][1]
    main = _NoPrefill(
        replies=[dumps({"header": header, "steps": [step1]})] + [dumps({"step": _wrong(step2)})] * 3
    )
    backup = _NoPrefill(replies=[dumps({"step": step2})])
    llms = {HAIKU.name: limited(main), SONNET.name: limited(backup)}
    g = FilGenerator(HAIKU, SONNET, llm_for=lambda s: llms[s.name], system="SYSTEM")
    session = FilSession(REQUEST)
    _ = [e async for e in g.start(session)]
    out = await g.next_step(session, "s1", [])
    assert out["step"]["id"] == "s2"
    assert all(r.outcome != "erreur" for r in g.records)


# --- error texts -----------------------------------------------------------------------------


def test_error_messages_are_cut_and_limited() -> None:
    errors = [Problem("schema", "s2", f"beats[{k}]", (), "x" * 400) for k in range(7)]
    out = error_messages(errors)
    assert len(out) == 5 and all(len(m) == 300 for m in out)
    assert out[0].startswith("schema beats[0]: xxx")
    assert error_messages([Problem("overlap", "s1", "", ("a",), "a touches b")]) == [
        "overlap: a touches b"
    ]


async def test_the_journal_keeps_the_error_texts(tmp_path: Path) -> None:
    header, step1, step2 = RAW["header"], RAW["steps"][0], RAW["steps"][1]
    main = ScriptedLLM(
        replies=[dumps({"header": header, "steps": [step1]}), dumps({"step": _wrong(step2)})]
        + [dumps({"step": step2})]
    )
    journal = JsonlJournal(tmp_path / "journal.jsonl")
    g = FilGenerator(HAIKU, llm_for=lambda s: limited(main), system="SYSTEM", journal=journal)
    session = FilSession(REQUEST)
    _ = [e async for e in g.start(session)]
    await g.next_step(session, "s1", [])
    await g.drain()
    back = JsonlJournal.read(tmp_path / "journal.jsonl")
    refused = [r for r in back if r.outcome == "invalide"]
    assert refused and refused[0].error_messages
    assert any("nothing_here" in m for m in refused[0].error_messages)
    assert all(not r.error_messages for r in back if r.outcome == "valide")


def test_old_journal_lines_still_read(tmp_path: Path) -> None:
    line = {"lesson": "l", "role": "scenario", "model": "haiku", "model_id": "x", "attempt": "a"}
    (tmp_path / "j.jsonl").write_text(json.dumps(line) + "\n", encoding="utf-8")
    assert JsonlJournal.read(tmp_path / "j.jsonl")[0].error_messages == []


def test_frequent_errors_in_the_synthesis() -> None:
    def rec(*msgs: str) -> CallRecord:
        return CallRecord("l", "scenario", "haiku", "x", "a", error_messages=list(msgs))

    records = [rec("overlap: a at y=120", "schema: bad | size"), rec("overlap: a at y=340")]
    top = frequent_errors(records)
    assert top[0] == ("overlap: a at y=#", 2)
    text = render([], top)
    assert "## Erreurs les plus fréquentes" in text
    assert "| 2 | overlap: a at y=# |" in text and "bad \\| size" in text


# --- length reminder -------------------------------------------------------------------------


async def test_next_message_reminds_the_length_and_names_short_steps() -> None:
    header, step1 = RAW["header"], RAW["steps"][0]
    main = ScriptedLLM(replies=[dumps({"header": header, "steps": [step1]})])
    g = FilGenerator(HAIKU, llm_for=lambda s: limited(main), system="SYSTEM")
    session = FilSession(REQUEST)
    _ = [e async for e in g.start(session)]
    expect = session.header.plan[1].id
    text = fil_next_message(session, "s1", expect)
    assert "4 à 6 temps de 1 ou 2 phrases" in text and "15 à 25 mots" in text
    short = len(session.steps[0].beats) < 3
    assert ("Trop court jusqu'ici (s1" in text) is short
    # a step of 1 beat: accepted, then named in the next message
    one = session.steps[0].model_copy(update={"beats": session.steps[0].beats[:1]})
    session.steps[0] = one
    assert "Trop court jusqu'ici (s1 : moins de 3 temps)" in fil_next_message(session, "s1", expect)
    mini = one.model_copy(update={"id": "q1"})  # a mini-step is short on purpose
    session.steps = [mini]
    assert "Trop court" not in fil_next_message(session, "q1", expect)


# --- comparer --fil and the acceptance run « au fil » -----------------------------------------


async def test_compare_fil_default_follows_the_config_and_keeps_hidden_solutions(
    tmp_path: Path,
) -> None:
    sim = limited(SimulatedLLM())
    rows, complete = await compare_fil(
        get_registry(), ["haiku"], [1], tmp_path, budget_usd=1.0, llm_for=lambda s: sim,
        say=lambda _: None,
    )  # fmt: skip
    assert complete
    slug, f = rows[0]
    assert slug == "haiku-fil-sans-format" and f.forced is False
    lesson = json.loads((tmp_path / slug / f.file).read_text(encoding="utf-8"))
    questions = [s["id"] for s in lesson["steps"] if s.get("question")]
    # the simulated student: right at every question (no solution) but the 2nd (R7)
    hidden = [q for k, q in enumerate(questions) if k != 1]
    assert f.sans_solution == hidden
    state = json.loads((tmp_path / slug / "fil.json").read_text(encoding="utf-8"))
    assert state["1"]["sans_solution"] == hidden
    # the acceptance run serves the lesson with the player's layout
    served = with_fil(lesson, tmp_path / slug, 1)
    assert served["fil"] == {"sans_solution": hidden}


def test_hidden_solutions_rule() -> None:
    class S:
        def __init__(self, id_: str, q: bool) -> None:
            self.id, self.question = id_, (object() if q else None)

    steps = [S("s1", False), S("s2", True), S("s3", True), S("q1", False)]
    assert hidden_solutions(steps, [Event("s3", "solution")]) == ["s2"]


def test_with_fil_without_the_key_and_untouched_cases(tmp_path: Path) -> None:
    data: dict[str, Any] = {
        "header": {},
        "steps": [{"id": "s1"}, {"id": "s2", "question": None}, {"id": "s3", "question": {"x": 1}}],
    }
    assert with_fil(data, tmp_path, 1) is data  # no fil.json: a full lesson, unchanged
    (tmp_path / "fil.json").write_text(json.dumps({"1": {"status": "valide"}}), encoding="utf-8")
    # older fil.json (S08k2, S08l): the 1st question was answered right, the others solved
    assert with_fil(data, tmp_path, 1)["fil"] == {"sans_solution": ["s3"]}
    assert with_fil(data, tmp_path, 2) is data  # not played au fil
    kept = {**data, "fil": {"sans_solution": []}}
    assert with_fil(kept, tmp_path, 1) is kept


def test_recette_route_adds_the_fil_layout(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from fastapi.testclient import TestClient

    from app.config import get_settings
    from app.main import app

    lesson = {"header": RAW["header"], "steps": RAW["steps"]}
    (tmp_path / "01-equation.json").write_text(json.dumps(lesson), encoding="utf-8")
    (tmp_path / "fil.json").write_text(
        json.dumps({"1": {"sans_solution": ["s2"]}}), encoding="utf-8"
    )
    monkeypatch.setenv("RECETTE_DIR", str(tmp_path))
    get_settings.cache_clear()
    try:
        body = TestClient(app).get("/scenario/recette/01").json()
    finally:
        get_settings.cache_clear()
    assert body["fil"] == {"sans_solution": ["s2"]}
