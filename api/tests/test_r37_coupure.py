"""R37: a network cut in the middle of a stream, the bench that goes on, the Pydantic warning.

Everything simulated: the Anthropic adapter answers through an `httpx2.MockTransport`, the
lessons are written by the simulated models (no call, no cost)."""

import asyncio
import json
import typing
import warnings
from collections.abc import AsyncIterator
from pathlib import Path
from typing import Any

import anthropic
import httpx2
import pytest
from pydantic import BaseModel

from app.config import Settings, get_settings
from app.generation import banc_contenu as bc
from app.generation.fil import FilGenerator, FilSession, StreamCut
from app.generation.journal import MemoryJournal
from app.generation.prompts import LessonRequest
from app.providers.anthropic_llm import AnthropicLLM, translate
from app.providers.errors import ProviderConnectionError, ProviderHTTPError
from app.providers.limits import CallLimiter
from app.providers.llm import LimitedLLM, LLMMessage, LLMRequest, LLMResponse, get_llm
from app.providers.registry import get_registry
from app.scenario import models as scenario_models
from app.scenario.models import Group

REQUEST = LLMRequest(messages=[LLMMessage("user", "énoncé")], system="P", model="m")


def fast_limiter() -> CallLimiter:
    values: dict[str, Any] = {
        "provider_timeout_s": 2.0,
        "llm_first_chunk_timeout_s": 2.0,
        "provider_max_retries": 2,
        "provider_backoff_base_s": 0.001,
        "provider_backoff_max_s": 0.002,
    }
    return CallLimiter.from_settings("llm", Settings(_env_file=None, **values))


# --- 1. the adapter: a transport error becomes a provider error -----------------------------


def sse(events: list[tuple[str, dict]]) -> list[bytes]:
    return [f"event: {n}\ndata: {json.dumps(d)}\n\n".encode() for n, d in events]


START = [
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
        {"type": "content_block_start", "index": 0, "content_block": {"type": "text", "text": ""}},
    ),
]


def delta(text: str) -> tuple[str, dict]:
    return (
        "content_block_delta",
        {"type": "content_block_delta", "index": 0, "delta": {"type": "text_delta", "text": text}},
    )


END = [
    ("content_block_stop", {"type": "content_block_stop", "index": 0}),
    (
        "message_delta",
        {
            "type": "message_delta",
            "delta": {"stop_reason": "end_turn", "stop_sequence": None},
            "usage": {"output_tokens": 5},
        },
    ),
    ("message_stop", {"type": "message_stop"}),
]


class Body(httpx2.AsyncByteStream):
    """An SSE body that breaks (`httpx2.ReadError`) after `cut_after` events, if set."""

    def __init__(self, events: list[tuple[str, dict]], cut_after: int | None = None) -> None:
        self.chunks = sse(events)
        self.cut_after = cut_after

    async def __aiter__(self) -> AsyncIterator[bytes]:
        for i, chunk in enumerate(self.chunks):
            if self.cut_after is not None and i == self.cut_after:
                raise httpx2.ReadError("[WinError 10054] connection reset by peer")
            yield chunk
        if self.cut_after is not None and self.cut_after >= len(self.chunks):
            raise httpx2.ReadError("[WinError 10054] connection reset by peer")


def adapter(*bodies: Body) -> tuple[LimitedLLM, list]:
    seen: list = []
    queue = list(bodies)

    def handler(request: httpx2.Request) -> httpx2.Response:
        seen.append(request)
        return httpx2.Response(
            200, headers={"content-type": "text/event-stream"}, stream=queue.pop(0)
        )

    client = anthropic.DefaultAsyncHttpxClient(transport=httpx2.MockTransport(handler))
    return LimitedLLM(AnthropicLLM("sk-test", http_client=client), fast_limiter()), seen


async def read(stream) -> tuple[str, LLMResponse | None]:
    text, final = "", None
    async for item in stream:
        if isinstance(item, LLMResponse):
            final = item
        else:
            text += item
    return text, final


def test_transport_errors_are_translated_like_a_connection_error() -> None:
    for exc in (httpx2.ReadError("x"), httpx2.RemoteProtocolError("x")):
        err = translate(exc)
        assert isinstance(err, ProviderConnectionError) and isinstance(err, ProviderHTTPError)
        assert err.status == 503 and err.retryable and "connection error" in str(err)
    assert isinstance(translate(anthropic.APIConnectionError(request=None)), ProviderHTTPError)


async def test_a_cut_before_the_first_chunk_is_retried_by_the_limiter() -> None:
    whole = [*START, delta("ok"), *END]
    llm, seen = adapter(Body(whole, cut_after=0), Body(whole))
    text, final = await read(llm.stream(REQUEST))
    assert text == "ok" and final is not None
    assert len(seen) == 2


async def test_a_cut_in_the_stream_is_a_provider_error_with_its_tokens() -> None:
    llm, seen = adapter(Body([*START, delta('{"step": '), delta('{"id"'), *END], cut_after=4))
    got: list[str] = []
    with pytest.raises(ProviderConnectionError) as info:
        async for item in llm.stream(REQUEST):
            got.append(item)
    assert got == ['{"step": ', '{"id"']  # never retried once data was given
    assert len(seen) == 1
    usage = info.value.usage
    assert usage.input_tokens == 12 and usage.cache_read_tokens == 9000
    assert usage.output_tokens >= 1


# --- 2. the step cut in the middle of its stream is written again once ------------------------


class CutLLM:
    """The simulated model whose stream of a next step (a conversation, not the start) breaks
    after 2 small chunks, `cuts` times; `before`: breaks before its first chunk instead."""

    name = "simule"

    def __init__(self, cuts: int, before: bool = False) -> None:
        self.inner = get_llm(provider="simule").inner
        self.cuts = cuts
        self.before = before
        self.streams = 0
        self.cut = 0

    async def complete(self, request: LLMRequest) -> LLMResponse:
        return await self.inner.complete(request)

    async def stream(self, request: LLMRequest) -> AsyncIterator:
        self.streams += 1
        if len(request.messages) > 1 and self.cut < self.cuts:
            self.cut += 1
            if self.before:
                raise ProviderConnectionError("ReadError: reset")
            whole = await self.inner.complete(request)
            yield whole.text[:4]
            yield whole.text[4:8]
            raise ProviderConnectionError("ReadError: [WinError 10054] reset")
        async for item in self.inner.stream(request):
            yield item


def generator(inner: CutLLM, *, fallback: bool = False) -> FilGenerator:
    settings = get_settings()
    registry = get_registry(settings)
    llm = LimitedLLM(inner, fast_limiter())
    backup = registry.get(settings.role_escalade) if fallback else None
    return FilGenerator(
        registry.get(settings.role_scenario),
        backup,
        llm_for=lambda spec: llm,
        journal=MemoryJournal(),
        max_repairs=settings.max_reprises,
    )


async def lesson(gen: FilGenerator) -> tuple[FilSession, dict]:
    session = FilSession(LessonRequest("la dérivée (1re)", "notion"))
    async for ev in gen.start(session):
        if ev["type"] == "end":
            assert ev["status"] == "valide", ev
    await gen.drain()
    out = await gen.next_step(session, session.steps[0].id, [])
    return session, out


def test_a_step_cut_in_its_stream_is_written_again_and_both_tries_are_counted() -> None:
    inner = CutLLM(cuts=1)
    gen = generator(inner)
    session, out = asyncio.run(lesson(gen))
    assert out["type"] == "step", out
    assert inner.cut == 1
    suite = [r for r in gen.records if r.step == out["step"]["id"]]
    assert [r.outcome for r in suite][:2] == ["coupure", "valide"], [r.outcome for r in suite]
    cut = suite[0]
    assert "coupure en plein flux" in cut.escalation_reason
    assert cut.input_tokens > 0 and cut.output_tokens > 0 and cut.cost_usd > 0
    assert cut.error_messages  # the reason kept in the journal
    # never a beat of the cut try published: the step is the second answer, whole
    assert out["step"]["beats"]


def test_the_same_cut_twice_fails_as_before() -> None:
    inner = CutLLM(cuts=2)
    gen = generator(inner)
    _, out = asyncio.run(lesson(gen))
    assert out["type"] != "step", out
    assert inner.cut == 2
    outcomes = [r.outcome for r in gen.records if r.attempt == "suite"]
    assert outcomes == ["coupure", "erreur"]
    failed = [r for r in gen.records if r.attempt == "suite"][-1]
    assert failed.cost_usd > 0  # the second cut try is counted too


def test_a_cut_before_the_first_chunk_of_a_step_is_retried_by_the_limiter() -> None:
    inner = CutLLM(cuts=1, before=True)
    gen = generator(inner)
    _, out = asyncio.run(lesson(gen))
    assert out["type"] == "step", out
    assert not [r for r in gen.records if r.outcome in ("coupure", "erreur")]


def test_a_cut_after_a_beat_published_is_not_written_again() -> None:
    from app.generation.flux import Flux

    cut = StreamCut(ProviderConnectionError("reset"), LLMResponse("x", "m"))
    assert cut.retryable
    assert FilGenerator._cut_unseen(cut, Flux(), None)
    assert not FilGenerator._cut_unseen(cut, Flux(sent=[{"say": "Bonjour."}]), None)
    assert not FilGenerator._cut_unseen(cut, Flux(), {"say": "Bonjour."})
    refused = StreamCut(ProviderHTTPError(400, "bad"), LLMResponse("x", "m"))
    assert not FilGenerator._cut_unseen(refused, Flux(), None)


# --- 3. the bench goes on after a lesson that raises -----------------------------------------


def two(tmp_path: Path) -> list[bc.ContentStatement]:
    path = tmp_path / "ENONCES.md"
    path.write_text(
        "| id | domaine | niveau | mode | énoncé |\n|---|---|---|---|---|\n"
        "| maths-lycee | Maths | lycée | Une notion | la dérivée (1re) |\n"
        "| svt-college | SVT | collège | Mon exercice | la photosynthèse |\n",
        encoding="utf-8",
    )
    return bc.read_statements(path)


def test_a_lesson_that_raises_is_noted_and_the_next_one_is_written(tmp_path, monkeypatch):
    statements = two(tmp_path)
    real = bc.write_lesson

    async def broken(statement, llm_for, student="juste", model="", calls=None):
        if statement.id == "maths-lycee":
            from app.generation.journal import CallRecord

            calls.append(
                CallRecord(
                    lesson="x",
                    role="scenario",
                    model="haiku",
                    model_id="m",
                    attempt="suite",
                    outcome="coupure",
                    cost_usd=0.01,
                )
            )
            raise RuntimeError("httpx2.ReadError: [WinError 10054] | reset")
        return await real(statement, llm_for, student, model, calls)

    monkeypatch.setattr(bc, "write_lesson", broken)
    out = tmp_path / "out"
    said: list[str] = []
    simulated = lambda spec: get_llm(provider="simule")  # noqa: E731
    assert asyncio.run(bc.run(statements, out, simulated, say=said.append))
    state = json.loads((out / "etat.json").read_text(encoding="utf-8"))
    assert state["maths-lycee"]["status"] == "erreur"
    assert "ReadError" in state["maths-lycee"]["reason"]
    assert state["maths-lycee"]["cost_usd"] == pytest.approx(0.01)
    assert state["svt-college"]["status"] == "valide"
    assert (out / "svt-college.md").exists() and not (out / "maths-lycee.md").exists()
    summary = (out / "SYNTHESE.md").read_text(encoding="utf-8")
    line = next(x for x in summary.splitlines() if x.startswith("| [maths-lycee]"))
    assert "| erreur : RuntimeError: httpx2.ReadError" in line
    assert line.count("|") == 13  # the message never breaks the table
    assert said[0].startswith("maths-lycee : erreur (")
    # the budget counts the lesson that raised: no room left for another one
    monkeypatch.setattr(bc, "write_lesson", real)
    said.clear()
    spent = state["maths-lycee"]["cost_usd"] + state["svt-college"]["cost_usd"]
    assert not asyncio.run(
        bc.run(statements, out, simulated, budget_usd=spent + 0.001, say=said.append)
    )
    assert said[-1].startswith("arrêt avant maths-lycee")


# --- 4. no Pydantic serialization warning ---------------------------------------------------


def test_default_coordinates_serialize_without_a_warning() -> None:
    group = Group.model_validate(
        {
            "type": "group",
            "id": "g",
            "items": [{"type": "line", "id": "l", "x1": 0, "y1": 0, "x2": 10, "y2": 10}],
        }
    )
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        dumped = group.model_dump(mode="json", by_alias=True, exclude_none=True)
        group.model_dump_json()
    assert (dumped["dx"], dumped["dy"], dumped["rotate"], dumped["scale"]) == (0, 0, 0, 1)
    assert dumped["items"][0]["x1"] == 0


def _numbers_and_text(annotation: Any) -> bool:
    args = typing.get_args(annotation)
    return float in args and int not in args and any(a is not float for a in args)


def test_no_union_field_has_an_int_default() -> None:
    """An int default of a `float | Expr` field is never validated: serialized with a
    warning (R37)."""
    found = [
        f"{name}.{field}"
        for name, cls in vars(scenario_models).items()
        if isinstance(cls, type) and issubclass(cls, BaseModel)
        for field, info in cls.model_fields.items()
        if type(info.default) is int and _numbers_and_text(info.annotation)
    ]
    assert found == []
