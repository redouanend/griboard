"""T1: the scripted model, the cases and the player of the simulated acceptance test.

A case (`Case`) is one lesson of a real trial: the request of the student, the answers the
model gave (with their defects) keyed by what was asked, the corrected answers it gives when
asked again, and the answers the student types. `play` runs the whole lesson « au fil » through
`FilGenerator` (the real chain: validation, repairs by the code, refusals, plan rules) and
returns the final scenario with every call counted. No real call: `RecetteLLM` only.
"""

from __future__ import annotations

import asyncio
import copy
import json
import re
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from app.generation import judge
from app.generation.fil import Event, FilGenerator, FilSession
from app.generation.prompts import REPRISE_MARK, LessonRequest
from app.providers.llm import LLMRequest, LLMResponse
from app.providers.simulated import _Paced
from tests.test_generation import HAIKU, limited

START, HEADER, TAKE_UP = "debut", "entete", "reprise"
_ASKED = re.compile(r"écris l'étape `([^`]+)`")
_MINI = re.compile(r"Écris une \*\*mini-étape\*\* `([^`]+)`")  # R49: an aside asked
_REFUSED = re.compile(r"refusé l'étape ([A-Za-z0-9_]+)")
_PARTS = re.compile(r"refusé l'étape \S+, seulement dans ([^\n]*)\.")


class OverCap(AssertionError):
    """More calls than the case allows: a refusal in a loop would cost money."""


@dataclass
class Call:
    key: str  # START, HEADER, TAKE_UP or the id of the step asked
    rank: int  # 0: first time this key is asked, 1: asked again (a refusal)…
    partial: bool = False  # only some beats asked again
    at: float = 0.0  # when it was asked (time.monotonic)


@dataclass
class RecetteLLM(_Paced):
    """Answers by what is asked (never by order of arrival: the code may add calls or steps):
    `replies[key][rank]`. A call nobody wrote an answer for, or over `cap`, is recorded in
    `unexpected` and raises: the test fails with the name of the call."""

    replies: dict[str, list[dict]] = field(default_factory=dict)
    cap: int = 0
    stubborn: bool = False  # the last answer of a key is given again for ever (loop tests)
    name: str = "recette"
    calls: list[Call] = field(default_factory=list)
    requests: list[LLMRequest] = field(default_factory=list)
    unexpected: list[str] = field(default_factory=list)

    def key_of(self, request: LLMRequest) -> tuple[str, bool]:
        last = request.messages[-1].content if request.messages else ""
        if len(request.messages) == 1:
            return START, False
        if REPRISE_MARK in last:
            return TAKE_UP, False
        if "refusé l'en-tête de ta réponse" in last:
            return HEADER, False
        if m := _ASKED.search(last) or _MINI.search(last):
            return m.group(1), False
        if m := _REFUSED.search(last):
            return m.group(1), bool(_PARTS.search(last))
        return "?", False

    def _next(self, request: LLMRequest) -> str:
        key, partial = self.key_of(request)
        rank = sum(1 for c in self.calls if c.key == key)
        self.calls.append(Call(key, rank, partial, time.monotonic()))
        self.requests.append(request)
        if self.cap and len(self.calls) > self.cap:
            self.unexpected.append(f"over the cap of {self.cap} calls: {key} (rank {rank})")
            raise OverCap(self.unexpected[-1])
        answers = self.replies.get(key) or []
        if rank >= len(answers) and not (self.stubborn and answers):
            last = request.messages[-1].content[:600]
            self.unexpected.append(f"no answer written for {key} (rank {rank}): {last}")
            raise OverCap(self.unexpected[-1])
        reply = copy.deepcopy(answers[min(rank, len(answers) - 1)])
        if partial and "step" in reply:  # only the faulty beats are asked again
            asked = _PARTS.search(request.messages[-1].content)
            beats = reply["step"]["beats"]
            wanted = re.findall(r"beats\[(\d+)\]", asked.group(1) if asked else "")
            out: dict[str, Any] = {
                "beats": {i: beats[int(i)] for i in wanted if int(i) < len(beats)}
            }
            if "question" in (asked.group(1) if asked else "") and reply["step"].get("question"):
                out["question"] = reply["step"]["question"]
            reply = out
        return json.dumps(reply, ensure_ascii=False)

    async def complete(self, request: LLMRequest) -> LLMResponse:
        return await self._complete(request, self._next(request))

    def stream(self, request: LLMRequest):
        return self._emit(request, self._next(request))


@dataclass
class Case:
    """One lesson of a trial, replayed."""

    name: str
    source: str  # where the defects were seen (a file of docs/retours/)
    request: LessonRequest
    fil_mode: str  # "interactif" (« Je participe ») or "expose" (« J'écoute »)
    replies: dict[str, list[dict]]  # key -> the answers of the model, in the order asked
    cap: int  # the most calls to the model the lesson may cost
    answers: dict[str, str] = field(default_factory=dict)  # step -> what the student types
    wrong: dict[str, str] = field(default_factory=dict)  # step -> a wrong answer typed first
    refused: tuple[str, ...] = ()  # the refusals expected (codes), each at least once
    # what the model's own answers break (names of `invariants.INVARIANTS`): the proof that
    # the case holds the defect (checked on the raw answers, before the chain)
    defects: tuple[str, ...] = ()
    # checks of this case alone on the final scenario: the list of what is wrong
    final: Callable[[Played], list[str]] | None = None


@dataclass
class Played:
    case: Case
    llm: RecetteLLM
    generator: FilGenerator
    session: FilSession
    start_events: list[dict]
    outs: list[dict]  # what `next_step` answered, in order
    verdicts: dict[str, str]  # question step -> verdict of the answer typed (judged by code)
    asked_after: dict[str, float]  # step -> seconds from its start to the writing of the next
    after_answer: dict[str, list[str]]  # question step -> what the model wrote after the answer

    @property
    def header(self) -> dict:
        return self.session.header.model_dump(mode="json", exclude_unset=True, by_alias=True)

    @property
    def steps(self) -> list[dict]:
        return [
            s.model_dump(mode="json", exclude_unset=True, by_alias=True) for s in self.session.steps
        ]

    @property
    def scenario(self) -> dict:
        """The final scenario, as the reader gets it (header with the plan of the code)."""
        return {"header": self.header, "steps": self.steps}

    def refusals(self) -> list[str]:
        return [
            m for r in self.generator.records if r.outcome != "valide" for m in r.error_messages
        ]

    def summary(self) -> str:
        rows = [
            f"{r.attempt} {r.step} {r.outcome} {[m[:160] for m in r.error_messages]}"
            for r in self.generator.records
        ]
        return "\n".join(
            [*rows, *(f"{c.key}#{c.rank}{'~' if c.partial else ''}" for c in self.llm.calls)]
        )


def walk(node: Any):
    """Every dict of a JSON tree."""
    if isinstance(node, dict):
        yield node
        for v in node.values():
            yield from walk(v)
    elif isinstance(node, list):
        for v in node:
            yield from walk(v)


async def _play(
    case: Case, stubborn: bool = False, play_s: float = 0.0, write_s: float = 0.0
) -> Played:
    """`play_s`: how long a step plays; `write_s`: how long the model takes to answer."""
    llm = RecetteLLM(replies=case.replies, cap=case.cap, stubborn=stubborn, ttft_s=write_s)
    wrapped = limited(llm)
    g = FilGenerator(HAIKU, llm_for=lambda spec: wrapped, system="SYSTEM")
    session = FilSession(case.request, case.fil_mode)
    start_events = [e async for e in g.start(session)]
    await g.drain()
    outs: list[dict] = []
    verdicts: dict[str, str] = {}
    waits: dict[str, float] = {}
    again: dict[str, list[str]] = {}
    if session.header is None or not session.steps:
        return Played(case, llm, g, session, start_events, outs, verdicts, waits, again)
    after = session.steps[0].id
    for _ in range(40):  # never more steps than that
        # R42: the reader asks the next step as soon as `after` starts playing
        calls, started = len(llm.calls), time.monotonic()
        asked = asyncio.create_task(g.next_step(session, after, []))
        await asyncio.sleep(play_s)
        out = await asked
        if len(llm.calls) > calls:
            waits[after] = llm.calls[calls].at - started
        events: list[Event] = []
        step = session.find_step(after)
        question = getattr(step, "question", None)
        if question is not None and case.fil_mode == "interactif":
            for text in (case.wrong.get(after), case.answers.get(after)):
                if text is None:
                    continue
                found = judge.by_code(question, text)
                verdict = found.verdict if found is not None else "non_juge"
                verdicts[after] = verdict
                events.append(Event(after, "reponse", text, verdict == "juste", verdict))
            if events:  # the answer given once the step is played: asked again with it
                calls = len(llm.calls)
                out = await g.next_step(session, after, events)
                again[after] = [c.key for c in llm.calls[calls:]]
        outs.append(out)
        if out.get("type") != "step":
            break
        after = out["step"]["id"]
    await g.drain()
    return Played(case, llm, g, session, start_events, outs, verdicts, waits, again)


def play(case: Case, **kw: Any) -> Played:
    return asyncio.run(_play(case, **kw))
