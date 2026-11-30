"""Real adapters (Anthropic, Gemini, OpenRouter) against recorded-shape HTTP answers.

No network: every adapter gets an `httpx2.MockTransport`. The answers follow the shapes of
the official documentation (Messages API stream events, generateContent SSE, OpenRouter chat
completion chunks with usage on the last chunk).
"""

import asyncio
import json
from collections.abc import AsyncIterator, Callable
from typing import Any

import anthropic
import httpx2 as httpx
import pytest

from app.config import Settings
from app.providers.anthropic_llm import AnthropicLLM
from app.providers.errors import (
    ProviderConfigError,
    ProviderHTTPError,
    ProviderRefusalError,
    ProviderRetriesExhaustedError,
    ProviderTimeoutError,
)
from app.providers.gemini_llm import GeminiLLM
from app.providers.limits import CallLimiter
from app.providers.llm import LimitedLLM, LLMMessage, LLMRequest, LLMResponse, StreamItem
from app.providers.openrouter_llm import OpenRouterLLM

REQUEST = LLMRequest(
    messages=[LLMMessage("user", "énoncé")],
    system="PROMPT FIXE",
    model="m",
    max_tokens=100,
    effort="low",
    thinking="MINIMAL",
    json=True,
    providers=("mistral",),
)


def settings(**kw: Any) -> Settings:
    values: dict[str, Any] = {
        "provider_timeout_s": 1.0,
        "llm_first_chunk_timeout_s": 1.0,
        "provider_max_retries": 2,
        "provider_backoff_base_s": 0.001,
        "provider_backoff_max_s": 0.002,
    }
    values.update(kw)
    return Settings(_env_file=None, **values)


def limited(inner: Any, **kw: Any) -> LimitedLLM:
    return LimitedLLM(inner, CallLimiter.from_settings("llm", settings(**kw)))


def sse(events: list[tuple[str, dict]]) -> bytes:
    return "".join(f"event: {name}\ndata: {json.dumps(data)}\n\n" for name, data in events).encode()


def data_lines(payloads: list[Any]) -> bytes:
    out = []
    for p in payloads:
        out.append(": keep-alive\n\n" if p is None else f"data: {json.dumps(p)}\n\n")
    return "".join(out).encode() + b"data: [DONE]\n\n"


class Recorder:
    """A MockTransport handler answering scripted responses in order."""

    def __init__(self, *responses: httpx.Response) -> None:
        self.responses = list(responses)
        self.requests: list[httpx.Request] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        return self.responses.pop(0)

    def body(self, i: int = 0) -> dict:
        return json.loads(self.requests[i].content)


async def collect(stream: AsyncIterator[StreamItem]) -> tuple[str, LLMResponse]:
    text, final = "", None
    async for item in stream:
        if isinstance(item, LLMResponse):
            final = item
        else:
            text += item
    assert final is not None
    return text, final


# --- Anthropic ---------------------------------------------------------------------------


def anthropic_stream(texts: list[str], stop: str = "end_turn") -> bytes:
    events: list[tuple[str, dict]] = [
        (
            "message_start",
            {
                "type": "message_start",
                "message": {
                    "id": "msg_1",
                    "type": "message",
                    "role": "assistant",
                    "model": "claude-haiku-5-5",
                    "content": [],
                    "stop_reason": None,
                    "stop_sequence": None,
                    "usage": {
                        "input_tokens": 12,
                        "cache_creation_input_tokens": 0,
                        "cache_read_input_tokens": 9000,
                        "output_tokens": 1,
                    },
                },
            },
        ),
        (
            "content_block_start",
            {
                "type": "content_block_start",
                "index": 0,
                "content_block": {"type": "text", "text": ""},
            },
        ),
    ]
    for t in texts:
        events.append(
            (
                "content_block_delta",
                {
                    "type": "content_block_delta",
                    "index": 0,
                    "delta": {"type": "text_delta", "text": t},
                },
            )
        )
    events += [
        ("content_block_stop", {"type": "content_block_stop", "index": 0}),
        (
            "message_delta",
            {
                "type": "message_delta",
                "delta": {"stop_reason": stop, "stop_sequence": None},
                "usage": {"output_tokens": 345},
            },
        ),
        ("message_stop", {"type": "message_stop"}),
    ]
    return sse(events)


def anthropic_llm(handler: Callable) -> AnthropicLLM:
    client = anthropic.DefaultAsyncHttpxClient(transport=httpx.MockTransport(handler))
    return AnthropicLLM("sk-test", http_client=client)


def sse_response(body: bytes, status: int = 200, headers: dict | None = None) -> httpx.Response:
    return httpx.Response(
        status, content=body, headers={"content-type": "text/event-stream", **(headers or {})}
    )


async def test_anthropic_stream_text_usage_cache_and_effort() -> None:
    rec = Recorder(sse_response(anthropic_stream(['{"header"', ": 1}"])))
    text, final = await collect(limited(anthropic_llm(rec)).stream(REQUEST))
    assert text == '{"header": 1}'
    assert final.text == text
    assert final.usage.cache_read_tokens == 9000
    assert final.usage.input_tokens == 12
    assert final.usage.output_tokens == 345
    assert final.stop_reason == "end_turn"
    assert final.total_s >= final.ttft_s >= 0
    body = rec.body()
    assert body["system"] == [
        {"type": "text", "text": "PROMPT FIXE", "cache_control": {"type": "ephemeral"}}
    ]
    assert body["output_config"] == {"effort": "low"}
    assert body["stream"] is True
    assert "sk-test" in (
        rec.requests[0].headers.get("x-api-key", "")
        + rec.requests[0].headers.get("authorization", "")
    )


async def test_anthropic_repair_conversation_caches_the_last_assistant_turn() -> None:
    llm = anthropic_llm(Recorder())
    request = LLMRequest(
        messages=[
            LLMMessage("user", "énoncé"),
            LLMMessage("assistant", "{scénario}"),
            LLMMessage("user", "reprise"),
        ],
        system="P",
    )
    messages = llm.params(request)["messages"]
    assert "cache_control" in messages[1]["content"][0]
    assert "cache_control" not in messages[0]["content"][0]
    assert "cache_control" not in messages[2]["content"][0]


async def test_anthropic_429_is_retried_with_retry_after() -> None:
    error = {"type": "error", "error": {"type": "rate_limit_error", "message": "slow"}}
    rec = Recorder(
        httpx.Response(429, json=error, headers={"retry-after": "0"}),
        httpx.Response(
            529, json={"type": "error", "error": {"type": "overloaded_error", "message": "x"}}
        ),
        sse_response(anthropic_stream(["ok"])),
    )
    text, _ = await collect(limited(anthropic_llm(rec)).stream(REQUEST))
    assert text == "ok"
    assert len(rec.requests) == 3


async def test_anthropic_client_error_is_not_retried() -> None:
    error = {"type": "error", "error": {"type": "invalid_request_error", "message": "bad"}}
    rec = Recorder(httpx.Response(400, json=error))
    with pytest.raises(ProviderHTTPError, match="400"):
        await limited(anthropic_llm(rec)).complete(REQUEST)
    assert len(rec.requests) == 1


async def test_anthropic_refusal_is_an_error() -> None:
    rec = Recorder(sse_response(anthropic_stream(["…"], stop="refusal")))
    with pytest.raises(ProviderRefusalError):
        await collect(limited(anthropic_llm(rec)).stream(REQUEST))


async def test_anthropic_complete() -> None:
    message = {
        "id": "msg_2",
        "type": "message",
        "role": "assistant",
        "model": "claude-sonnet-5-5",
        "content": [{"type": "text", "text": "pong"}],
        "stop_reason": "end_turn",
        "stop_sequence": None,
        "usage": {"input_tokens": 5, "cache_creation_input_tokens": 700, "output_tokens": 3},
    }
    rec = Recorder(httpx.Response(200, json=message))
    response = await limited(anthropic_llm(rec)).complete(REQUEST)
    assert response.text == "pong"
    assert response.usage.cache_write_tokens == 700


def test_missing_keys_are_explained() -> None:
    with pytest.raises(ProviderConfigError, match="ANTHROPIC_API_KEY"):
        AnthropicLLM("")
    with pytest.raises(ProviderConfigError, match="GEMINI_API_KEY"):
        GeminiLLM("")
    with pytest.raises(ProviderConfigError, match="OPENROUTER_API_KEY"):
        OpenRouterLLM("")


# --- Gemini ------------------------------------------------------------------------------


def gemini_chunk(text: str, thought: bool = False, finish: str = "", usage: dict | None = None):
    part: dict[str, Any] = {"text": text}
    if thought:
        part["thought"] = True
    cand: dict[str, Any] = {"content": {"role": "model", "parts": [part]}}
    if finish:
        cand["finishReason"] = finish
    out: dict[str, Any] = {"candidates": [cand], "modelVersion": "gemini-3.1-flash-lite"}
    if usage:
        out["usageMetadata"] = usage
    return out


async def test_gemini_stream_skips_thoughts_and_reads_usage() -> None:
    usage = {
        "promptTokenCount": 10000,
        "cachedContentTokenCount": 8000,
        "candidatesTokenCount": 300,
        "thoughtsTokenCount": 50,
    }
    body = data_lines(
        [
            gemini_chunk("je réfléchis", thought=True),
            gemini_chunk('{"a":'),
            gemini_chunk(" 1}", finish="STOP", usage=usage),
        ]
    )
    rec = Recorder(sse_response(body))
    llm = GeminiLLM("g-key", transport=httpx.MockTransport(rec))
    text, final = await collect(limited(llm).stream(REQUEST))
    assert text == '{"a": 1}'
    assert final.usage.input_tokens == 2000
    assert final.usage.cache_read_tokens == 8000
    assert final.usage.output_tokens == 350
    assert final.usage.thinking_tokens == 50
    request = rec.requests[0]
    assert str(request.url).endswith("/v1beta/models/m:streamGenerateContent?alt=sse")
    assert request.headers["x-goog-api-key"] == "g-key"
    sent = rec.body()
    assert sent["generationConfig"]["thinkingConfig"] == {"thinkingLevel": "MINIMAL"}
    assert sent["generationConfig"]["responseMimeType"] == "application/json"
    assert sent["systemInstruction"] == {"parts": [{"text": "PROMPT FIXE"}]}


async def test_gemini_5xx_then_success_and_safety_block() -> None:
    rec = Recorder(
        httpx.Response(503, json={"error": {"message": "unavailable"}}),
        httpx.Response(200, json=gemini_chunk("ok", finish="STOP", usage={"promptTokenCount": 3})),
    )
    llm = GeminiLLM("k", transport=httpx.MockTransport(rec))
    response = await limited(llm).complete(REQUEST)
    assert response.text == "ok"
    assert len(rec.requests) == 2
    blocked = Recorder(httpx.Response(200, json={"promptFeedback": {"blockReason": "SAFETY"}}))
    llm = GeminiLLM("k", transport=httpx.MockTransport(blocked))
    with pytest.raises(ProviderRefusalError):
        await limited(llm).complete(REQUEST)


async def test_gemini_retries_run_out() -> None:
    rec = Recorder(*[httpx.Response(429, json={}) for _ in range(3)])
    llm = GeminiLLM("k", transport=httpx.MockTransport(rec))
    with pytest.raises(ProviderRetriesExhaustedError):
        await limited(llm).complete(REQUEST)
    assert len(rec.requests) == 3


# --- OpenRouter --------------------------------------------------------------------------


async def test_openrouter_stream_privacy_and_usage() -> None:
    usage = {
        "prompt_tokens": 10000,
        "prompt_tokens_details": {"cached_tokens": 6000, "cache_write_tokens": 0},
        "completion_tokens": 400,
        "completion_tokens_details": {"reasoning_tokens": 0},
        "cost": 0.001,
    }
    body = data_lines(
        [
            None,  # an SSE comment
            {"model": "mistralai/mistral-large-4-0", "choices": [{"delta": {"content": '{"x"'}}]},
            {"choices": [{"delta": {"content": ":2}"}, "finish_reason": "stop"}]},
            {"choices": [], "usage": usage},
        ]
    )
    rec = Recorder(sse_response(body))
    llm = OpenRouterLLM("or-key", transport=httpx.MockTransport(rec))
    text, final = await collect(limited(llm).stream(REQUEST))
    assert text == '{"x":2}'
    assert final.usage.input_tokens == 4000
    assert final.usage.cache_read_tokens == 6000
    assert final.usage.output_tokens == 400
    sent = rec.body()
    assert sent["provider"] == {
        "data_collection": "deny",
        "zdr": True,
        "only": ["mistral"],
        "allow_fallbacks": False,
    }
    assert sent["messages"][0] == {"role": "system", "content": "PROMPT FIXE"}
    assert rec.requests[0].headers["authorization"] == "Bearer or-key"
    assert str(rec.requests[0].url) == "https://openrouter.ai/api/v1/chat/completions"


async def test_openrouter_error_chunk_before_data_is_retried() -> None:
    rec = Recorder(
        sse_response(data_lines([{"error": {"code": 502, "message": "upstream"}}])),
        sse_response(data_lines([{"choices": [{"delta": {"content": "ok"}}]}])),
    )
    llm = OpenRouterLLM("k", transport=httpx.MockTransport(rec))
    text, _ = await collect(limited(llm).stream(REQUEST))
    assert text == "ok"
    assert len(rec.requests) == 2


# --- timeouts: one new attempt, only before the first chunk -------------------------------


class SlowStart:
    """Streams after `delays[n]` seconds on call n (the delay before the first chunk)."""

    name = "slow"

    def __init__(self, delays: list[float], stall_after_first: bool = False) -> None:
        self.delays = delays
        self.calls = 0
        self.stall_after_first = stall_after_first

    async def complete(self, request: LLMRequest) -> LLMResponse:
        raise NotImplementedError

    async def stream(self, request: LLMRequest) -> AsyncIterator[StreamItem]:
        delay = self.delays[min(self.calls, len(self.delays) - 1)]
        self.calls += 1
        await asyncio.sleep(delay)
        yield "a"
        if self.stall_after_first:
            await asyncio.sleep(1)
        yield LLMResponse("a", "slow")


async def test_timeout_before_first_chunk_is_retried_once() -> None:
    inner = SlowStart([1.0, 0.0])
    text, _ = await collect(limited(inner, llm_first_chunk_timeout_s=0.05).stream(REQUEST))
    assert text == "a"
    assert inner.calls == 2


async def test_second_timeout_before_first_chunk_raises() -> None:
    inner = SlowStart([1.0])
    with pytest.raises(ProviderTimeoutError, match="first chunk"):
        await collect(limited(inner, llm_first_chunk_timeout_s=0.05).stream(REQUEST))
    assert inner.calls == 2


async def test_timeout_after_first_chunk_is_not_retried() -> None:
    inner = SlowStart([0.0], stall_after_first=True)
    with pytest.raises(ProviderTimeoutError, match="next chunk"):
        await collect(limited(inner, provider_timeout_s=0.05).stream(REQUEST))
    assert inner.calls == 1
