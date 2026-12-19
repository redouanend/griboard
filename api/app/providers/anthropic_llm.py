"""Anthropic adapter (Claude API, official SDK). Reached only through `LimitedLLM`.

- The system prompt is sent as one block with a cache breakpoint (fixed prefix: the scenario
  prompt); in a repair conversation, a second breakpoint on the last assistant turn lets the
  next repair read the whole conversation from the cache.
- `effort` goes to `output_config.effort` (adaptive thinking stays the model's default).
- `schema` (S08k forced format) goes to `output_config.format` (json_schema).
- The SDK's own retries are off: the limiter retries 429/5xx and timeouts.
- SDK errors are translated into `app.providers.errors`; so are the HTTP transport errors
  raised raw while the body of a stream is read (R37: `httpx2.ReadError` after a reset).
- AG1: `tools` go to `tools` (name, description, input_schema; the last one cached with the
  system prompt); a message given as `blocks` is sent as those content blocks; the stream yields
  each `tool_use` block as one `ToolCall`, its `input_json_delta` pieces assembled.
"""

import base64
import json
import time
from collections.abc import AsyncIterator
from dataclasses import replace
from typing import Any

import anthropic
import httpx2

try:  # older SDKs raise httpx errors; httpx is a dev dependency only (not in the image)
    import httpx
except ImportError:  # pragma: no cover - the production image
    httpx = None  # type: ignore[assignment]

from app.providers.errors import (
    ProviderConfigError,
    ProviderConnectionError,
    ProviderHTTPError,
    ProviderPrefillError,
    ProviderRefusalError,
    ProviderTimeoutError,
)
from app.providers.llm import (
    ImagePart,
    LLMRequest,
    LLMResponse,
    StreamItem,
    ToolCall,
    rough_tokens,
)
from app.providers.registry import Usage

DEFAULT_MODEL = "claude-haiku-5-5"
# Per-request HTTP timeout of non-streaming calls (seconds); see AnthropicLLM.complete.
NONSTREAMING_TIMEOUT_S = 600.0
# R37: errors of the HTTP transport (the SDK's httpx2, and httpx), raised raw by the SDK when the
# connection breaks while the body of a stream is read (not an `AnthropicError`)
TRANSPORT_ERRORS: tuple[type[Exception], ...] = (httpx2.TransportError,) + (
    (httpx.TransportError,) if httpx is not None else ()
)
TIMEOUT_ERRORS: tuple[type[Exception], ...] = (httpx2.TimeoutException,) + (
    (httpx.TimeoutException,) if httpx is not None else ()
)


def _retry_after(exc: anthropic.APIStatusError) -> float | None:
    try:
        value = exc.response.headers.get("retry-after")
        return float(value) if value else None
    except (TypeError, ValueError):
        return None


def translate(exc: Exception, usage: Usage | None = None) -> Exception:
    """SDK or transport error -> provider error (returned, to be raised by the caller).
    `usage`: the tokens known spent before a connection broke (R37)."""
    if isinstance(exc, TIMEOUT_ERRORS):
        return ProviderTimeoutError(f"anthropic: {type(exc).__name__}: {exc}")
    if isinstance(exc, TRANSPORT_ERRORS):
        return ProviderConnectionError(f"{type(exc).__name__}: {exc}"[:300], usage)
    if isinstance(exc, anthropic.APITimeoutError):
        return ProviderTimeoutError(f"anthropic: {exc}")
    if isinstance(exc, anthropic.APIStatusError):
        message = getattr(exc, "message", "") or str(exc)
        return ProviderHTTPError(exc.status_code, message[:300], _retry_after(exc))
    if isinstance(exc, anthropic.APIConnectionError):
        return ProviderConnectionError(str(exc)[:300], usage)
    return exc


def cut_usage(stream: Any, parts: list[str]) -> Usage | None:
    """R37: the tokens of a stream cut by the network: the input of its first event (read by
    the provider, billed), the output written so far (counted by the provider only at the
    end: estimated from the text received when it says less)."""
    if stream is None:
        return None
    try:
        snapshot = stream.current_message_snapshot
    except Exception:  # noqa: BLE001 - no first event yet
        snapshot = None
    usage = usage_of(snapshot.usage) if snapshot is not None else Usage()
    written = rough_tokens("".join(parts)) if parts else 0
    if usage.output_tokens < written:
        usage = replace(usage, output_tokens=written)
    return usage if usage.prompt_tokens or usage.output_tokens else None


def usage_of(raw: Any) -> Usage:
    def n(name: str) -> int:
        return int(getattr(raw, name, 0) or 0)

    return Usage(
        input_tokens=n("input_tokens"),
        cache_read_tokens=n("cache_read_input_tokens"),
        cache_write_tokens=n("cache_creation_input_tokens"),
        output_tokens=n("output_tokens"),
    )


def image_block(image: ImagePart) -> dict[str, Any]:
    data = base64.standard_b64encode(image.data).decode("ascii")
    source = {"type": "base64", "media_type": image.media_type, "data": data}
    return {"type": "image", "source": source}


class AnthropicLLM:
    name = "anthropic"

    def __init__(self, api_key: str, *, http_client: Any = None, base_url: str | None = None):
        if not api_key:
            raise ProviderConfigError("ANTHROPIC_API_KEY is empty (see .env.example)")
        kwargs: dict[str, Any] = {"api_key": api_key, "max_retries": 0}
        if http_client is not None:
            kwargs["http_client"] = http_client
        if base_url:
            kwargs["base_url"] = base_url
        self.client = anthropic.AsyncAnthropic(**kwargs)

    def params(self, request: LLMRequest) -> dict[str, Any]:
        if not request.prefill and request.messages and request.messages[-1].role == "assistant":
            raise ProviderPrefillError(
                f"{request.model}: the conversation ends with an assistant message (prefill)"
            )
        messages: list[dict[str, Any]] = []
        last_assistant = max(
            (i for i, m in enumerate(request.messages) if m.role == "assistant"), default=-1
        )
        for i, m in enumerate(request.messages):
            if m.blocks:  # AG1: a turn with tools, sent as its content blocks
                messages.append({"role": m.role, "content": [dict(b) for b in m.blocks]})
                continue
            block: dict[str, Any] = {"type": "text", "text": m.content}
            if i == last_assistant and request.cache_system:
                block["cache_control"] = {"type": "ephemeral"}
            content = [image_block(img) for img in m.images]  # S09: images first
            messages.append({"role": m.role, "content": [*content, block]})
        params: dict[str, Any] = {
            "model": request.model or DEFAULT_MODEL,
            "max_tokens": request.max_tokens,
            "messages": messages,
        }
        if request.system:
            system: dict[str, Any] = {"type": "text", "text": request.system}
            if request.cache_system:
                system["cache_control"] = {"type": "ephemeral"}
            params["system"] = [system]
            if request.system_extra:  # S11d: the tutor's tone, after the shared common part
                extra: dict[str, Any] = {"type": "text", "text": request.system_extra}
                if request.cache_system:
                    extra["cache_control"] = {"type": "ephemeral"}
                params["system"].append(extra)
        if request.tools:  # AG1: the tools, the last one a cache point (a fixed prefix)
            tools = [
                {"name": t.name, "description": t.description, "input_schema": t.input_schema}
                for t in request.tools
            ]
            if request.cache_system:
                tools[-1]["cache_control"] = {"type": "ephemeral"}
            params["tools"] = tools
        output: dict[str, Any] = {}
        # S13r: only Haiku 5.5 accepts `disabled` (Opus / Sonnet 5.5 refuse it: low effort there)
        if request.no_thinking and "haiku" in (request.model or ""):
            params["thinking"] = {"type": "disabled"}
            if request.effort in ("xhigh", "max"):
                request = replace(request, effort="high")
        if request.effort:
            output["effort"] = request.effort
        if request.schema is not None:  # S08k forced format: structured outputs
            output["format"] = {"type": "json_schema", "schema": request.schema}
        if output:
            params["output_config"] = output
        return params

    @staticmethod
    def _check(message: Any) -> None:
        if getattr(message, "stop_reason", "") == "refusal":
            details = getattr(message, "stop_details", None)
            raise ProviderRefusalError("anthropic", str(getattr(details, "category", "") or ""))

    async def complete(self, request: LLMRequest) -> LLMResponse:
        start = time.monotonic()
        try:
            # An explicit timeout skips the SDK guard that refuses non-streaming calls
            # whose max_tokens could exceed 10 minutes; the limiter enforces its own timeout.
            message = await self.client.messages.create(
                **self.params(request), timeout=NONSTREAMING_TIMEOUT_S
            )
        except (anthropic.AnthropicError, *TRANSPORT_ERRORS) as exc:
            raise translate(exc) from exc
        self._check(message)
        elapsed = time.monotonic() - start
        text = "".join(b.text for b in message.content if getattr(b, "type", "") == "text")
        calls = tuple(
            ToolCall(b.id, b.name, dict(b.input) if isinstance(b.input, dict) else {})
            for b in message.content
            if getattr(b, "type", "") == "tool_use"
        )
        return LLMResponse(
            text,
            message.model,
            usage_of(message.usage),
            elapsed,
            elapsed,
            message.stop_reason,
            calls,
        )

    async def stream(self, request: LLMRequest) -> AsyncIterator[StreamItem]:
        start = time.monotonic()
        ttft = 0.0
        parts: list[str] = []
        opened: Any = None
        calls: list[ToolCall] = []
        try:
            async with self.client.messages.stream(**self.params(request)) as stream:
                opened = stream
                if not request.tools:
                    async for text in stream.text_stream:
                        if not text:
                            continue
                        if not parts:
                            ttft = time.monotonic() - start
                        parts.append(text)
                        yield text
                else:  # AG1: text chunks and whole tool calls, in the order written
                    async for item in _items(stream):
                        if isinstance(item, ToolCall):
                            calls.append(item)
                        else:
                            if not parts:
                                ttft = time.monotonic() - start
                            parts.append(item)
                        yield item
                message = await stream.get_final_message()
        except (anthropic.AnthropicError, *TRANSPORT_ERRORS) as exc:
            raise translate(exc, cut_usage(opened, parts)) from exc
        self._check(message)
        yield LLMResponse(
            "".join(parts),
            message.model,
            usage_of(message.usage),
            ttft,
            time.monotonic() - start,
            message.stop_reason or "",
            tuple(calls),
        )


def _tool_args(raw: str) -> dict:
    """The input JSON of a tool call (assembled from its deltas); {} when it is not an object."""
    try:
        value = json.loads(raw) if raw.strip() else {}
    except ValueError:
        return {}
    return value if isinstance(value, dict) else {}


async def _items(stream: Any) -> AsyncIterator[str | ToolCall]:
    """AG1: the raw events of a stream read as text chunks and whole tool calls (a `tool_use`
    block's `input_json_delta` pieces joined at its `content_block_stop`)."""
    open_tools: dict[int, tuple[str, str, list[str]]] = {}
    async for event in stream:
        kind = getattr(event, "type", "")
        if kind == "content_block_start":
            block = event.content_block
            if getattr(block, "type", "") == "tool_use":
                open_tools[event.index] = (block.id, block.name, [])
        elif kind == "content_block_delta":
            delta = event.delta
            what = getattr(delta, "type", "")
            if what == "text_delta" and delta.text:
                yield delta.text
            elif what == "input_json_delta" and event.index in open_tools:
                open_tools[event.index][2].append(delta.partial_json or "")
        elif kind == "content_block_stop" and event.index in open_tools:
            tool_id, name, pieces = open_tools.pop(event.index)
            yield ToolCall(tool_id, name, _tool_args("".join(pieces)))
