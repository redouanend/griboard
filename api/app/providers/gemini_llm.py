"""Gemini adapter (Gemini API, REST `generateContent` / `streamGenerateContent?alt=sse`).

Reached only through `LimitedLLM`. Thinking is set by `generationConfig.thinkingConfig.
thinkingLevel` (MINIMAL on 3.1 Flash-Lite, LOW on 3.8 Flash: their lowest levels). Thought
parts are skipped. Implicit caching is reported in `cachedContentTokenCount` (part of
`promptTokenCount`); thoughts in `thoughtsTokenCount` (billed as output).
"""

import base64
import time
from collections.abc import AsyncIterator
from typing import Any

import httpx2 as httpx

from app.providers._http import new_client, post_json, post_sse
from app.providers.errors import ProviderConfigError, ProviderRefusalError
from app.providers.llm import LLMRequest, LLMResponse, StreamItem, VideoPart
from app.providers.registry import Usage

DEFAULT_MODEL = "gemini-3.1-flash-lite"
BLOCKED = {"SAFETY", "PROHIBITED_CONTENT", "BLOCKLIST", "SPII", "RECITATION"}


def usage_of(meta: dict[str, Any] | None) -> Usage:
    meta = meta or {}
    prompt = int(meta.get("promptTokenCount", 0))
    cached = int(meta.get("cachedContentTokenCount", 0))
    thoughts = int(meta.get("thoughtsTokenCount", 0))
    answer = int(meta.get("candidatesTokenCount", 0))
    return Usage(
        input_tokens=max(0, prompt - cached),
        cache_read_tokens=cached,
        output_tokens=answer + thoughts,
        thinking_tokens=thoughts,
    )


def _texts(payload: dict[str, Any]) -> tuple[str, str]:
    """(answer text, finish reason) of one response chunk; thought parts skipped."""
    candidates = payload.get("candidates") or []
    if not candidates:
        block = (payload.get("promptFeedback") or {}).get("blockReason")
        if block:
            raise ProviderRefusalError("gemini", block)
        return "", ""
    cand = candidates[0]
    parts = (cand.get("content") or {}).get("parts") or []
    text = "".join(p.get("text", "") for p in parts if not p.get("thought"))
    return text, cand.get("finishReason", "") or ""


def b64(data: bytes) -> str:
    return base64.standard_b64encode(data).decode("ascii")


def video_part(v: VideoPart) -> dict[str, Any]:
    """S10: a public YouTube video read by Gemini (doc « Video understanding », read on
    02/12/2026: `fileData.fileUri`, `videoMetadata` with `startOffset` / `endOffset` as "60s"
    and `fps` in (0, 24]; preview, public videos only)."""
    meta: dict[str, Any] = {}
    if v.start_s:
        meta["startOffset"] = f"{int(v.start_s)}s"
    if v.end_s is not None:
        meta["endOffset"] = f"{int(v.end_s)}s"
    if v.fps:
        meta["fps"] = v.fps
    part: dict[str, Any] = {"fileData": {"fileUri": v.url}}
    if meta:
        part["videoMetadata"] = meta
    return part


class GeminiLLM:
    name = "gemini"

    def __init__(
        self,
        api_key: str,
        base_url: str = "https://generativelanguage.googleapis.com",
        *,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        if not api_key:
            raise ProviderConfigError("GEMINI_API_KEY is empty (see .env.example)")
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.client = new_client(transport)

    def body(self, request: LLMRequest) -> dict[str, Any]:
        config: dict[str, Any] = {"maxOutputTokens": request.max_tokens}
        if request.json:
            config["responseMimeType"] = "application/json"
        if request.temperature is not None:
            config["temperature"] = request.temperature
        if request.thinking:
            config["thinkingConfig"] = {"thinkingLevel": request.thinking}
        if request.media_resolution:
            config["mediaResolution"] = request.media_resolution
        body: dict[str, Any] = {
            "contents": [
                {
                    "role": "model" if m.role == "assistant" else "user",
                    "parts": [  # S09: images first, inline (base64); S10: videos too
                        *(video_part(v) for v in m.videos),
                        *(
                            {"inlineData": {"mimeType": i.media_type, "data": b64(i.data)}}
                            for i in m.images
                        ),
                        {"text": m.content},
                    ],
                }
                for m in request.messages
            ],
            "generationConfig": config,
        }
        if request.system:
            body["systemInstruction"] = {"parts": [{"text": request.full_system}]}
        return body

    def _url(self, request: LLMRequest, method: str) -> str:
        return f"{self.base_url}/v1beta/models/{request.model or DEFAULT_MODEL}:{method}"

    @property
    def _headers(self) -> dict[str, str]:
        return {"x-goog-api-key": self.api_key}

    @staticmethod
    def _check(reason: str) -> None:
        if reason in BLOCKED:
            raise ProviderRefusalError("gemini", reason)

    async def complete(self, request: LLMRequest) -> LLMResponse:
        start = time.monotonic()
        url = self._url(request, "generateContent")
        payload = await post_json(self.client, self.name, url, self.body(request), self._headers)
        text, reason = _texts(payload)
        self._check(reason)
        elapsed = time.monotonic() - start
        model = payload.get("modelVersion") or request.model or DEFAULT_MODEL
        return LLMResponse(
            text, model, usage_of(payload.get("usageMetadata")), elapsed, elapsed, reason
        )

    async def stream(self, request: LLMRequest) -> AsyncIterator[StreamItem]:
        start = time.monotonic()
        ttft = 0.0
        parts: list[str] = []
        meta: dict[str, Any] | None = None
        reason = ""
        model = request.model or DEFAULT_MODEL
        url = self._url(request, "streamGenerateContent") + "?alt=sse"
        async for payload in post_sse(
            self.client, self.name, url, self.body(request), self._headers
        ):
            text, finish = _texts(payload)
            reason = finish or reason
            meta = payload.get("usageMetadata") or meta  # cumulative: keep the last one
            model = payload.get("modelVersion") or model
            if text:
                if not parts:
                    ttft = time.monotonic() - start
                parts.append(text)
                yield text
        self._check(reason)
        yield LLMResponse(
            "".join(parts), model, usage_of(meta), ttft, time.monotonic() - start, reason
        )
