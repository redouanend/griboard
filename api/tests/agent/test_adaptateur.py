"""AG1: the adaptation module takes tools: Anthropic (recorded-shape stream), the scripted and
simulated models of the tests; Gemini and OpenRouter refuse them clearly."""

import json

import pytest

from app.providers.limits import CallLimiter
from app.providers.llm import (
    LimitedLLM,
    LLMMessage,
    LLMRequest,
    LLMResponse,
    ToolCall,
    ToolSpec,
    ToolsUnsupportedError,
)
from app.providers.simulated import ScriptedLLM, SimulatedLLM
from tests.test_adapters import Recorder, anthropic_llm, limited, settings, sse, sse_response

TOOL = ToolSpec(
    "effacer", "Effacer.", {"type": "object", "properties": {"tout": {"type": "boolean"}}}
)
REQUEST = LLMRequest(
    messages=[LLMMessage("user", "efface tout")], system="SYS", model="m", tools=(TOOL,)
)


def tool_stream() -> bytes:
    start = {
        "type": "message_start",
        "message": {
            "id": "msg_1",
            "type": "message",
            "role": "assistant",
            "model": "claude-haiku-5-5",
            "content": [],
            "stop_reason": None,
            "stop_sequence": None,
            "usage": {"input_tokens": 10, "output_tokens": 1},
        },
    }

    def delta(i: int, d: dict) -> tuple[str, dict]:
        return "content_block_delta", {"type": "content_block_delta", "index": i, "delta": d}

    events = [
        ("message_start", start),
        (
            "content_block_start",
            {
                "type": "content_block_start",
                "index": 0,
                "content_block": {"type": "text", "text": ""},
            },
        ),
        delta(0, {"type": "text_delta", "text": "D'accord, "}),
        delta(0, {"type": "text_delta", "text": "j'efface."}),
        ("content_block_stop", {"type": "content_block_stop", "index": 0}),
        (
            "content_block_start",
            {
                "type": "content_block_start",
                "index": 1,
                "content_block": {
                    "type": "tool_use",
                    "id": "toolu_1",
                    "name": "effacer",
                    "input": {},
                },
            },
        ),
        delta(1, {"type": "input_json_delta", "partial_json": '{"to'}),
        delta(1, {"type": "input_json_delta", "partial_json": 'ut": true}'}),
        ("content_block_stop", {"type": "content_block_stop", "index": 1}),
        (
            "content_block_start",
            {
                "type": "content_block_start",
                "index": 2,
                "content_block": {"type": "text", "text": ""},
            },
        ),
        delta(2, {"type": "text_delta", "text": " Voilà."}),
        ("content_block_stop", {"type": "content_block_stop", "index": 2}),
        (
            "message_delta",
            {
                "type": "message_delta",
                "delta": {"stop_reason": "tool_use", "stop_sequence": None},
                "usage": {"output_tokens": 40},
            },
        ),
        ("message_stop", {"type": "message_stop"}),
    ]
    return sse(events)


async def items_of(stream) -> list:
    return [item async for item in stream]


async def test_anthropic_streams_text_and_whole_tool_calls_in_order() -> None:
    rec = Recorder(sse_response(tool_stream()))
    items = await items_of(limited(anthropic_llm(rec)).stream(REQUEST))
    assert items[:2] == ["D'accord, ", "j'efface."]
    assert items[2] == ToolCall("toolu_1", "effacer", {"tout": True})
    assert items[3] == " Voilà."
    final = items[-1]
    assert isinstance(final, LLMResponse) and final.stop_reason == "tool_use"
    assert final.tool_calls == (ToolCall("toolu_1", "effacer", {"tout": True}),)
    assert final.text == "D'accord, j'efface. Voilà." and final.usage.output_tokens == 40
    body = rec.body()
    assert body["tools"][0]["name"] == "effacer"
    assert body["tools"][0]["input_schema"]["properties"]["tout"]["type"] == "boolean"
    assert body["tools"][-1]["cache_control"] == {"type": "ephemeral"}  # a fixed prefix


async def test_anthropic_sends_a_message_given_as_blocks() -> None:
    from dataclasses import replace

    from tests.test_adapters import anthropic_stream

    blocks = ({"type": "tool_use", "id": "toolu_1", "name": "effacer", "input": {"tout": True}},)
    request = replace(
        REQUEST,
        messages=[
            LLMMessage("user", "efface"),
            LLMMessage("assistant", "", blocks=blocks),
            LLMMessage(
                "user",
                "",
                blocks=({"type": "tool_result", "tool_use_id": "toolu_1", "content": "fait"},),
            ),
        ],
    )
    rec = Recorder(sse_response(anthropic_stream(["ok"])))
    await items_of(limited(anthropic_llm(rec)).stream(request))
    sent = rec.body()["messages"]
    assert sent[1]["content"] == [dict(blocks[0])]
    assert sent[2]["content"][0]["type"] == "tool_result"


async def test_the_same_limits_retry_a_429_before_the_first_item() -> None:
    import httpx2 as httpx

    rec = Recorder(
        httpx.Response(
            429, json={"type": "error", "error": {"type": "rate_limit_error", "message": "x"}}
        ),
        sse_response(tool_stream()),
    )
    items = await items_of(limited(anthropic_llm(rec)).stream(REQUEST))
    assert any(isinstance(i, ToolCall) for i in items) and len(rec.requests) == 2


async def test_a_bad_tool_input_is_an_empty_object() -> None:
    from app.providers.anthropic_llm import _tool_args

    assert _tool_args('{"a": 1') == {} and _tool_args("[1]") == {} and _tool_args("") == {}


@pytest.mark.parametrize("name", ["gemini", "openrouter"])
def test_providers_without_tools_refuse_them_clearly(name: str) -> None:
    class Inner:
        def __init__(self) -> None:
            self.name = name

    llm = LimitedLLM(Inner(), CallLimiter.from_settings("llm", settings()))  # type: ignore[arg-type]
    assert not llm.supports_tools
    with pytest.raises(ToolsUnsupportedError, match="outils non pris en charge"):
        llm.stream(REQUEST)
    plain = LLMRequest(messages=[LLMMessage("user", "x")])
    llm._tools(plain)  # no tools: nothing refused


async def test_the_scripted_model_writes_a_turn_of_texts_and_tools() -> None:
    call = ToolCall("t1", "pause", {})
    llm = limited(ScriptedLLM(replies=[["D'accord. ", call, "Je m'arrête."]]))
    items = await items_of(llm.stream(REQUEST))
    assert items[:3] == ["D'accord. ", call, "Je m'arrête."]
    final = items[-1]
    assert final.tool_calls == (call,) and final.stop_reason == "tool_use"
    assert final.usage.output_tokens > 0


async def test_the_simulated_model_answers_the_agent_with_tools() -> None:
    from app.agent.turn import request
    from app.providers.registry import get_registry

    spec = get_registry().get("haiku")
    req = request(spec, "<eleve>\nc'est bon passe à la division\n</eleve>")
    items = await items_of(limited(SimulatedLLM()).stream(req))
    calls = [i for i in items if isinstance(i, ToolCall)]
    assert calls[0].name == "programme_refaire" and "division" in calls[0].args["titre"]
    assert json.dumps(calls[0].args)
