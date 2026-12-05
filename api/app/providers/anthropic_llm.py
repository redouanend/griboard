"""Anthropic adapter (Claude API, official SDK). Reached only through `LimitedLLM`.

- The system prompt is sent as one block with a cache breakpoint (fixed prefix: the scenario
  prompt); in a repair conversation, a second breakpoint on the last assistant turn lets the
  next repair read the whole conversation from the cache.
- `effort` goes to `output_config.effort` (adaptive thinking stays the model's default).
- `schema` (S08k forced format) goes to `output_config.format` (json_schema).
- The SDK's own retries are off: the limiter retries 429/5xx and timeouts.
- SDK errors are translated into `app.providers.errors`.
"""

import base64
import time
from collections.abc import AsyncIterator
from dataclasses import replace
from typing import Any

import anthropic

from app.providers.errors import (
    ProviderConfigError,
    ProviderHTTPError,
    ProviderPrefillError,
    ProviderRefusalError,
    ProviderTimeoutError,
)
from app.providers.llm import ImagePart, LLMRequest, LLMResponse, StreamItem
from app.providers.registry import Usage

DEFAULT_MODEL = "claude-haiku-5-5"
# Per-request HTTP timeout of non-streaming calls (seconds); see AnthropicLLM.complete.
NONSTREAMING_TIMEOUT_S = 600.0


def _retry_after(exc: anthropic.APIStatusError) -> float | None:
    try:
        value = exc.response.headers.get("retry-after")
        return float(value) if value else None
    except (TypeError, ValueError):
        return None


def translate(exc: Exception) -> Exception:
    """SDK error -> provider error (returned, to be raised by the caller)."""
    if isinstance(exc, anthropic.APITimeoutError):
        return ProviderTimeoutError(f"anthropic: {exc}")
    if isinstance(exc, anthropic.APIStatusError):
        message = getattr(exc, "message", "") or str(exc)
        return ProviderHTTPError(exc.status_code, message[:300], _retry_after(exc))
    if isinstance(exc, anthropic.APIConnectionError):
        return ProviderHTTPError(503, f"connection error: {exc}")
    return exc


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
        except anthropic.AnthropicError as exc:
            raise translate(exc) from exc
        self._check(message)
        elapsed = time.monotonic() - start
        text = "".join(b.text for b in message.content if getattr(b, "type", "") == "text")
        return LLMResponse(
            text, message.model, usage_of(message.usage), elapsed, elapsed, message.stop_reason
        )

    async def stream(self, request: LLMRequest) -> AsyncIterator[StreamItem]:
        start = time.monotonic()
        ttft = 0.0
        parts: list[str] = []
        try:
            async with self.client.messages.stream(**self.params(request)) as stream:
                async for text in stream.text_stream:
                    if not text:
                        continue
                    if not parts:
                        ttft = time.monotonic() - start
                    parts.append(text)
                    yield text
                message = await stream.get_final_message()
        except anthropic.AnthropicError as exc:
            raise translate(exc) from exc
        self._check(message)
        yield LLMResponse(
            "".join(parts),
            message.model,
            usage_of(message.usage),
            ttft,
            time.monotonic() - start,
            message.stop_reason or "",
        )
