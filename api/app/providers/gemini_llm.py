"""Gemini adapter (Gemini API, REST `generateContent` / `streamGenerateContent?alt=sse`).

Reached only through `LimitedLLM`. Thinking is set by `generationConfig.thinkingConfig.
thinkingLevel` (MINIMAL on 3.1 Flash-Lite, LOW on 3.8 Flash: their lowest levels). Thought
parts are skipped. Implicit caching is reported in `cachedContentTokenCount` (part of
`promptTokenCount`); thoughts in `thoughtsTokenCount` (billed as output).
"""

import asyncio
import base64
import os
import time
from collections.abc import AsyncIterator
from pathlib import Path
from typing import Any

import httpx2 as httpx

from app.providers._http import _raise_for, _translate, get_json, new_client, post_json, post_sse
from app.providers.errors import ProviderConfigError, ProviderRefusalError
from app.providers.llm import LLMRequest, LLMResponse, StreamItem, UploadedFile, VideoPart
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


async def _chunks(path: Path, size: int = 1 << 20) -> AsyncIterator[bytes]:
    """The file sent piece by piece (up to 200 MB: not all in memory)."""
    with path.open("rb") as fh:
        while chunk := fh.read(size):
            yield chunk


def _file(data: dict[str, Any]) -> UploadedFile:
    return UploadedFile(
        data.get("name", ""), data.get("uri", ""), data.get("mimeType", ""), data.get("state", "")
    )


def video_part(v: VideoPart) -> dict[str, Any]:
    """S10: a public YouTube video read by Gemini (doc « Video understanding », read on
    02/12/2026: `fileData.fileUri`, `videoMetadata` with `startOffset` / `endOffset` as "60s"
    and `fps` in (0, 24]; preview, public videos only)."""
    if v.mime_type:  # S10b: a file of the Files API
        part: dict[str, Any] = {"fileData": {"mimeType": v.mime_type, "fileUri": v.url}}
    else:
        part = {"fileData": {"fileUri": v.url}}
    if not v.clip:  # an audio file: no offsets nor frames
        return part
    meta: dict[str, Any] = {}
    if v.start_s:
        meta["startOffset"] = f"{int(v.start_s)}s"
    if v.end_s is not None:
        meta["endOffset"] = f"{int(v.end_s)}s"
    if v.fps:
        meta["fps"] = v.fps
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

    # --- S10b: the Files API (doc « Files API », read on 02/12/2026: resumable upload to
    # /upload/v1beta/files, `X-Goog-Upload-*` headers, the upload URL in `x-goog-upload-url`;
    # state PROCESSING -> ACTIVE or FAILED, GET /v1beta/{name}; DELETE /v1beta/{name}; files
    # kept 48 h at most, 2 GB per file, 20 GB per project) -------------------------------------

    async def upload_file(self, path: Path, mime_type: str, display_name: str) -> UploadedFile:
        size = await asyncio.to_thread(os.path.getsize, path)
        start = {
            **self._headers,
            "X-Goog-Upload-Protocol": "resumable",
            "X-Goog-Upload-Command": "start",
            "X-Goog-Upload-Header-Content-Length": str(size),
            "X-Goog-Upload-Header-Content-Type": mime_type,
        }
        body = {"file": {"display_name": display_name[:500] or "video"}}
        try:
            res = await self.client.post(
                f"{self.base_url}/upload/v1beta/files", json=body, headers=start
            )
            await _raise_for(res, self.name)
            target = res.headers.get("x-goog-upload-url", "")
            if not target:
                raise ProviderConfigError("gemini: no x-goog-upload-url in the answer")
            send = {
                "Content-Length": str(size),
                "X-Goog-Upload-Offset": "0",
                "X-Goog-Upload-Command": "upload, finalize",
            }
            res = await self.client.post(target, content=_chunks(path), headers=send)
            await _raise_for(res, self.name)
        except httpx.HTTPError as exc:
            raise _translate(exc, self.name) from exc
        return _file(res.json().get("file") or {})

    async def file_state(self, name: str) -> UploadedFile:
        url = f"{self.base_url}/v1beta/{name}"
        return _file(await get_json(self.client, self.name, url, self._headers))

    async def delete_file(self, name: str) -> None:
        try:
            res = await self.client.delete(f"{self.base_url}/v1beta/{name}", headers=self._headers)
            if res.status_code != 404:  # already gone: fine
                await _raise_for(res, self.name)
        except httpx.HTTPError as exc:
            raise _translate(exc, self.name) from exc
