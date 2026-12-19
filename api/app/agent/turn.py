"""AG1: one turn of the agent, streamed. The model's text is said sentence by sentence (as soon
as each one is whole); each tool call is carried out where the model wrote it, after the text
before it (`Executor`). One model call per message (docs/recherche/AG0-agent.md § 1.3).

Yields ("phrase", text), ("outil", Done) in order, then ("fin", Spent). Never raises for a
failure of the model: the turn ends with `Spent.ok` false and its cause."""

import time
from collections.abc import AsyncIterator
from dataclasses import dataclass, field, replace
from typing import Any

from app.agent.execute import Done, Executor
from app.agent.prompt import AGENT_SYSTEM
from app.agent.tools import specs
from app.generation.parole import Splitter
from app.providers.llm import LLMMessage, LLMRequest, LLMResponse, ToolCall, request_for
from app.providers.registry import ModelSpec, Usage, cost
from app.safety.content import REFUSAL_HAND

AGENT_MAX_TOKENS = 700  # a few sentences and a few tool calls
MAX_SENTENCES = 6


@dataclass
class Spent:
    """The model call of the turn (cost journal) and what was said."""

    model: str
    said: list[str] = field(default_factory=list)
    usage: Usage = field(default_factory=Usage)
    cost_usd: float = 0.0
    latency_s: float = 0.0
    first_s: float = 0.0  # the first sentence, from the call (0: none)
    ok: bool = True
    cause: str = ""
    stop_reason: str = ""


def request(spec: ModelSpec, message: str, tone: str = "") -> LLMRequest:
    base = request_for(spec, AGENT_SYSTEM, [LLMMessage("user", message)], json=False)
    return replace(
        base,
        max_tokens=min(base.max_tokens, AGENT_MAX_TOKENS),
        system_extra=tone,
        schema=None,
        tools=specs(),
        no_thinking=True,  # the first words at once
    )


def _same(a: str, b: str) -> bool:
    def norm(s: str) -> str:
        return " ".join(s.lower().rstrip(" ?.!").split())

    return norm(a) == norm(b)


async def run(
    req: LLMRequest, spec: ModelSpec, llm: Any, executor: Executor
) -> AsyncIterator[tuple[str, Any]]:
    t0 = time.monotonic()
    out = Spent(model=spec.name)
    splitter = Splitter()

    def take(sentences: list[str]) -> list[str]:
        kept = []
        for s in sentences:
            if len(out.said) >= MAX_SENTENCES:
                break
            if not out.said:
                out.first_s = round(time.monotonic() - t0, 3)
            out.said.append(s)
            executor.said.append(s)
            kept.append(s)
        return kept

    final: LLMResponse | None = None
    try:
        async for item in llm.stream(req):
            if isinstance(item, str):
                for s in take(splitter.feed(item)):
                    yield "phrase", s
            elif isinstance(item, ToolCall):
                for s in take(splitter.rest()):  # the text before the tool, said first
                    yield "phrase", s
                done: Done = await executor.run(item)
                yield "outil", done
                question = executor.out.question
                if done.name == "attendre_eleve" and question:
                    if not out.said or not _same(out.said[-1], question):
                        for s in take([question]):
                            yield "phrase", s
            elif isinstance(item, LLMResponse):
                final = item
        for s in take(splitter.rest()):
            yield "phrase", s
    except Exception as err:  # noqa: BLE001 - the turn ends, its cause logged
        out.ok = False
        out.cause = f"{type(err).__name__}: {err}"[:300]
    if executor.out.refused and not out.said:
        for s in take([REFUSAL_HAND]):
            yield "phrase", s
    out.latency_s = round(time.monotonic() - t0, 3)
    if final is not None:
        out.usage = final.usage
        out.cost_usd = round(cost(spec, final.usage), 6)
        out.stop_reason = final.stop_reason
    elif out.ok:
        out.ok, out.cause = False, "réponse incomplète"
    yield "fin", out
