"""Shared HTTP helpers of the REST adapters (Gemini, OpenRouter, the voices): JSON posts,
server-sent events, and translation of HTTP failures into provider errors."""

import json
import re
from collections.abc import AsyncIterator
from typing import Any

import httpx2 as httpx

from app.providers.errors import ProviderCreditError, ProviderHTTPError, ProviderTimeoutError

# R21: what a provider says when the account has no credit left (never a 429: a rate limit or a
# quota per minute keeps its new attempts)
_NO_CREDIT = (
    r"payment[_ ]required|insufficient[_ ](?:credits?|balance|funds)|out of credits?"
    r"|credits? (?:exhausted|depleted)|billing[_ ]disabled"
)


def is_credit_error(status: int, body: str = "") -> bool:
    """R21: HTTP 402, or another 4xx (not 429) whose body says the credit is gone."""
    if status == 402:
        return True
    return (
        400 <= status < 500 and status != 429 and bool(re.search(_NO_CREDIT, body, re.IGNORECASE))
    )


def _retry_after(response: httpx.Response) -> float | None:
    value = response.headers.get("retry-after")
    try:
        return float(value) if value else None
    except ValueError:
        return None


async def _raise_for(response: httpx.Response, provider: str) -> None:
    if response.status_code < 400:
        return
    body = (await response.aread()).decode("utf-8", "replace")
    if is_credit_error(response.status_code, body):
        raise ProviderCreditError(response.status_code, f"{provider}: {body[:300]}")
    raise ProviderHTTPError(
        response.status_code, f"{provider}: {body[:300]}", _retry_after(response)
    )


def _translate(exc: httpx.HTTPError, provider: str) -> Exception:
    if isinstance(exc, httpx.TimeoutException):
        return ProviderTimeoutError(f"{provider}: {exc!r}")
    return ProviderHTTPError(503, f"{provider}: connection error {exc!r}")


async def post_json(
    client: httpx.AsyncClient, provider: str, url: str, body: dict, headers: dict[str, str]
) -> dict[str, Any]:
    try:
        response = await client.post(url, json=body, headers=headers)
        await _raise_for(response, provider)
        return response.json()
    except httpx.HTTPError as exc:
        raise _translate(exc, provider) from exc


async def get_json(
    client: httpx.AsyncClient,
    provider: str,
    url: str,
    headers: dict[str, str],
    params: dict[str, str] | None = None,
) -> dict[str, Any]:
    try:
        response = await client.get(url, headers=headers, params=params)
        await _raise_for(response, provider)
        return response.json()
    except httpx.HTTPError as exc:
        raise _translate(exc, provider) from exc


async def post_sse(
    client: httpx.AsyncClient, provider: str, url: str, body: dict, headers: dict[str, str]
) -> AsyncIterator[dict[str, Any]]:
    """The JSON payload of each `data:` event (`[DONE]` ends the stream; comments skipped)."""
    try:
        async with client.stream("POST", url, json=body, headers=headers) as response:
            await _raise_for(response, provider)
            async for line in response.aiter_lines():
                if not line.startswith("data:"):
                    continue
                data = line[5:].strip()
                if not data:
                    continue
                if data == "[DONE]":
                    return
                try:
                    yield json.loads(data)
                except json.JSONDecodeError:
                    continue
    except httpx.HTTPError as exc:
        raise _translate(exc, provider) from exc


async def post_stream(
    client: httpx.AsyncClient,
    provider: str,
    url: str,
    body: dict,
    headers: dict[str, str],
    lines: bool = False,
) -> AsyncIterator[bytes]:
    """SV5: the body of a streamed answer as it comes: raw bytes (Speechify's chunked audio), or
    one line at a time (`lines`: newline-delimited JSON, Inworld's `voice:stream`)."""
    try:
        async with client.stream("POST", url, json=body, headers=headers) as response:
            await _raise_for(response, provider)
            if lines:
                async for line in response.aiter_lines():
                    if line.strip():
                        yield line.encode("utf-8")
            else:
                async for chunk in response.aiter_bytes():
                    if chunk:
                        yield chunk
    except httpx.HTTPError as exc:
        raise _translate(exc, provider) from exc


def new_client(transport: httpx.AsyncBaseTransport | None = None) -> httpx.AsyncClient:
    # The limiter owns the timeouts; the client's own read timeout stays generous.
    return httpx.AsyncClient(transport=transport, timeout=httpx.Timeout(600.0, connect=15.0))
