"""Simulated LLMs (no network, no cost): `--simule` runs of the CLI, tests, load tests.

- `SimulatedLLM` answers a lesson request with the acceptance scenario of the same statement
  (docs/recette/scenarios/NN-*.json, matched on the statement text), or the `cone` example;
  token counts are estimated (3.2 chars per token, system prompt written to the cache on the
  first call then read), latencies are optional (`ttft_s`, `tokens_per_s`).
- `ScriptedLLM` returns scripted replies in order (tests: invalid draft, repair, ...).
"""

import asyncio
import hashlib
import json
import time
from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

from app.providers.llm import LLMRequest, LLMResponse, StreamItem, rough_tokens
from app.providers.registry import Usage

CHUNK = 400  # characters per streamed chunk


def estimate_usage(request: LLMRequest, text: str, cached: bool) -> Usage:
    system = rough_tokens(request.system) if request.system else 0
    rest = sum(rough_tokens(m.content) for m in request.messages)
    return Usage(
        input_tokens=rest,
        cache_read_tokens=system if cached else 0,
        cache_write_tokens=0 if cached else system,
        output_tokens=rough_tokens(text),
    )


@dataclass
class _Paced:
    ttft_s: float = 0.0
    tokens_per_s: float = 0.0  # 0: no delay between chunks
    _seen: set[str] = field(default_factory=set)

    def _cached(self, request: LLMRequest) -> bool:
        # caches are per model: the same prompt on another model is written again
        key = hashlib.sha256(f"{request.model}|{request.system}".encode()).hexdigest()
        hit = key in self._seen
        self._seen.add(key)
        return hit

    async def _emit(self, request: LLMRequest, text: str) -> AsyncIterator[StreamItem]:
        start = time.monotonic()
        cached = self._cached(request)
        if self.ttft_s:
            await asyncio.sleep(self.ttft_s)
        ttft = time.monotonic() - start
        for i in range(0, len(text), CHUNK):
            chunk = text[i : i + CHUNK]
            if self.tokens_per_s and i:
                await asyncio.sleep(rough_tokens(chunk) / self.tokens_per_s)
            yield chunk
        yield LLMResponse(
            text,
            request.model or "simule",
            estimate_usage(request, text, cached),
            ttft,
            time.monotonic() - start,
            "end_turn",
        )

    async def _complete(self, request: LLMRequest, text: str) -> LLMResponse:
        final = None
        async for item in self._emit(request, text):
            if isinstance(item, LLMResponse):
                final = item
        assert final is not None
        return final


@lru_cache
def _recette_scenarios() -> tuple[tuple[str, Path], ...]:
    from app.scenario import recette

    files = recette.scenario_files(recette.SCENARIOS_DIR)
    return tuple((s.text, files[s.num]) for s in recette.read_statements() if s.num in files)


@dataclass
class SimulatedLLM(_Paced):
    name: str = "simule"

    def reply_for(self, request: LLMRequest) -> str:
        first = request.messages[0].content if request.messages else ""
        if len(request.messages) > 1:
            return json.dumps({"steps": []})  # a repair: the simulated drafts are valid
        for statement, path in _recette_scenarios():
            if statement and statement in first:
                return path.read_text(encoding="utf-8")
        from app.scenario.prompt import EXAMPLES_DIR

        return (EXAMPLES_DIR / "cone.json").read_text(encoding="utf-8")

    async def complete(self, request: LLMRequest) -> LLMResponse:
        return await self._complete(request, self.reply_for(request))

    def stream(self, request: LLMRequest) -> AsyncIterator[StreamItem]:
        return self._emit(request, self.reply_for(request))


@dataclass
class ScriptedLLM(_Paced):
    replies: list[str] = field(default_factory=list)
    name: str = "scripted"
    requests: list[LLMRequest] = field(default_factory=list)

    def _next(self, request: LLMRequest) -> str:
        self.requests.append(request)
        if not self.replies:
            raise AssertionError("ScriptedLLM: no reply left")
        return self.replies.pop(0)

    async def complete(self, request: LLMRequest) -> LLMResponse:
        return await self._complete(request, self._next(request))

    def stream(self, request: LLMRequest) -> AsyncIterator[StreamItem]:
        return self._emit(request, self._next(request))
