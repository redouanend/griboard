"""OpenRouter adapter (OpenAI-compatible chat completions), for Mistral Large 4.

Reached only through `LimitedLLM`. Every request asks OpenRouter for providers that do not
collect data and keep none (`provider.data_collection = "deny"`, `provider.zdr = true`),
limited to the model's listed upstream providers without fallback. The EU route is a base
URL (`OPENROUTER_BASE_URL=https://eu.openrouter.ai/api/v1`, Business plan).

Usage: `prompt_tokens` includes `prompt_tokens_details.cached_tokens` (read) and
`cache_write_tokens`; `completion_tokens` includes `completion_tokens_details.
reasoning_tokens`. Usage arrives with the last streamed chunk.
"""

import base64
import time
from collections.abc import AsyncIterator
from typing import Any

import httpx2 as httpx

from app.providers._http import new_client, post_json, post_sse
from app.providers.errors import ProviderConfigError, ProviderHTTPError, ProviderRefusalError
from app.providers.llm import LLMMessage, LLMRequest, LLMResponse, StreamItem
from app.providers.registry import Usage

DEFAULT_MODEL = "mistralai/mistral-large-4-0"


def usage_of(raw: dict[str, Any] | None) -> Usage:
    raw = raw or {}
    prompt = int(raw.get("prompt_tokens", 0))
    details = raw.get("prompt_tokens_details") or {}
    read = int(details.get("cached_tokens", 0) or 0)
    write = int(details.get("cache_write_tokens", 0) or 0)
    completion = int(raw.get("completion_tokens", 0))
    reasoning = int((raw.get("completion_tokens_details") or {}).get("reasoning_tokens", 0) or 0)
    return Usage(
        input_tokens=max(0, prompt - read - write),
        cache_read_tokens=read,
        cache_write_tokens=write,
        output_tokens=completion,
        thinking_tokens=reasoning,
    )


def _error(payload: dict[str, Any]) -> None:
    err = payload.get("error")
    if err:
        code = err.get("code", 500) if isinstance(err, dict) else 500
        message = err.get("message", "") if isinstance(err, dict) else str(err)
        raise ProviderHTTPError(int(code) if str(code).isdigit() else 500, f"openrouter: {message}")


def _content(m: LLMMessage) -> Any:
    """Text, or (S09, with images) parts: the images as data URLs, then the text."""
    if not m.images:
        return m.content
    parts: list[dict[str, Any]] = [
        {
            "type": "image_url",
            "image_url": {
                "url": f"data:{i.media_type};base64,"
                + base64.standard_b64encode(i.data).decode("ascii")
            },
        }
        for i in m.images
    ]
    return [*parts, {"type": "text", "text": m.content}]


class OpenRouterLLM:
    name = "openrouter"

    def __init__(
        self,
        api_key: str,
        base_url: str = "https://openrouter.ai/api/v1",
        *,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        if not api_key:
            raise ProviderConfigError("OPENROUTER_API_KEY is empty (see .env.example)")
        self.api_key = api_key
        self.url = base_url.rstrip("/") + "/chat/completions"
        self.client = new_client(transport)

    def body(self, request: LLMRequest, stream: bool) -> dict[str, Any]:
        messages = [{"role": "system", "content": request.full_system}] if request.system else []
        messages += [{"role": m.role, "content": _content(m)} for m in request.messages]
        provider: dict[str, Any] = {"data_collection": "deny", "zdr": True}
        if request.providers:
            provider["only"] = list(request.providers)
            provider["allow_fallbacks"] = False
        body: dict[str, Any] = {
            "model": request.model or DEFAULT_MODEL,
            "messages": messages,
            "max_tokens": request.max_tokens,
            "stream": stream,
            "provider": provider,
        }
        if request.temperature is not None:
            body["temperature"] = request.temperature
        return body

    @property
    def _headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self.api_key}", "X-Title": "Griboard"}

    @staticmethod
    def _check(reason: str) -> None:
        if reason == "content_filter":
            raise ProviderRefusalError("openrouter", reason)

    async def complete(self, request: LLMRequest) -> LLMResponse:
        start = time.monotonic()
        payload = await post_json(
            self.client, self.name, self.url, self.body(request, False), self._headers
        )
        _error(payload)
        choice = (payload.get("choices") or [{}])[0]
        reason = choice.get("finish_reason") or ""
        self._check(reason)
        text = (choice.get("message") or {}).get("content") or ""
        elapsed = time.monotonic() - start
        return LLMResponse(
            text,
            payload.get("model") or request.model or DEFAULT_MODEL,
            usage_of(payload.get("usage")),
            elapsed,
            elapsed,
            reason,
        )

    async def stream(self, request: LLMRequest) -> AsyncIterator[StreamItem]:
        start = time.monotonic()
        ttft = 0.0
        parts: list[str] = []
        usage: dict[str, Any] | None = None
        reason = ""
        model = request.model or DEFAULT_MODEL
        async for payload in post_sse(
            self.client, self.name, self.url, self.body(request, True), self._headers
        ):
            _error(payload)
            usage = payload.get("usage") or usage
            model = payload.get("model") or model
            for choice in payload.get("choices") or []:
                reason = choice.get("finish_reason") or reason
                text = (choice.get("delta") or {}).get("content") or ""
                if text:
                    if not parts:
                        ttft = time.monotonic() - start
                    parts.append(text)
                    yield text
        self._check(reason)
        yield LLMResponse(
            "".join(parts), model, usage_of(usage), ttft, time.monotonic() - start, reason
        )
