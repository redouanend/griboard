"""Progressive generation: the student watches the first steps while the next ones are written.

The model streams `{"header": …, "steps": [...]}`. A producer task reads the stream and cuts
it into the header and the steps as each object closes (`StreamSplitter`); the consumer
validates them one by one and yields events (sent as SSE by the API):

- `{"type": "wait", "position": n}`: the call waits for a slot (place in the queue);
- `{"type": "header", "header": …}`: the header, checked first (an invalid header: the next
  model of the chain starts over, nothing has been shown yet);
- `{"type": "step", "step": …, "fixes": n}`: a validated step (`validate_step`, automatic
  fixes applied); a refused step gets up to `max_repairs` repairs of that single step, while
  the stream keeps being read;
- `{"type": "plan", "plan": …, "removed": id}`: a step was removed after its 3rd error (later
  steps did not depend on it);
- `{"type": "end", "status": "valide"|"partiel"|"echec", ...}`: the lesson ends; `partiel`
  when a step was removed or the lesson stopped early (a later step depended on a failing
  one, or the stream broke): nothing is counted for the failed part.

S08j, « Réessayer la suite »: `events(..., resume=(header, steps))` starts from a lesson that
stopped early (`check_resume`); the model is shown what was written and writes only the missing
steps of the plan (the header it copies back and the steps already written are skipped).
"""

import asyncio
import contextlib
import json
import re
import time
import uuid
from collections.abc import AsyncIterator
from dataclasses import dataclass, field, replace
from typing import Any

from app.generation.extract import ExtractError, StreamSplitter, extract_json
from app.generation.journal import CallRecord, Journal, MemoryJournal, error_messages
from app.generation.loop import LLMFor, _llm_for_real, compact, depends_on
from app.generation.prompts import (
    LessonRequest,
    continue_message,
    lesson_extra,
    lesson_message,
    repair_message,
    system_prompt,
)
from app.providers.errors import ProviderError
from app.providers.limits import Priority, call_context
from app.providers.llm import LimitedLLM, LLMMessage, LLMResponse, request_for
from app.providers.registry import ModelSpec, Usage, cost
from app.scenario.check import ScenarioInvalid, validate_header
from app.scenario.models import Header, Step
from app.scenario.report import Problem
from app.scenario.validate import validate_step

_ID = r'"id"\s*:\s*"([^"]+)"'


def _dump(model: Any) -> dict[str, Any]:
    return model.model_dump(mode="json", exclude_unset=True, by_alias=True)


class ResumeInvalid(ValueError):
    """The lesson sent back for « Réessayer la suite » is not a valid start."""


def check_resume(raw: Any) -> tuple[Header, list[Step]]:
    """The header and steps a lesson stopped with, checked again (they come from the browser):
    every step valid, at least one, and at least one step of the plan still missing."""
    if not isinstance(raw, dict) or not isinstance(raw.get("steps"), list) or not raw["steps"]:
        raise ResumeInvalid("reprise : en-tête et étapes attendus")
    try:
        header = validate_header(raw.get("header"))
    except ScenarioInvalid as err:
        raise ResumeInvalid(f"reprise : en-tête invalide ({len(err.issues)} erreur(s))") from err
    steps: list[Step] = []
    for i, step in enumerate(raw["steps"]):
        report = validate_step(step, header, steps)
        if not report.ok:
            raise ResumeInvalid(f"reprise : étape {i + 1} invalide")
        steps.append(report.step)
    done = {s.id for s in steps}
    if all(p.id in done for p in header.plan):
        raise ResumeInvalid("reprise : la leçon est déjà complète")
    return header, steps


@dataclass
class ProgressiveGenerator:
    chain: list[ModelSpec]
    llm_for: LLMFor = _llm_for_real
    journal: Journal = field(default_factory=MemoryJournal)
    max_repairs: int = 2
    system: str = ""
    priority: Priority = Priority.LESSON
    records: list[CallRecord] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.system = self.system or system_prompt()

    async def _log(
        self,
        lesson: str,
        spec: ModelSpec,
        role: str,
        label: str,
        response: LLMResponse | None,
        outcome: str,
        errors: list[Problem] = (),
        fixes: int = 0,
        reason: str = "",
    ) -> None:
        usage = response.usage if response else Usage()
        record = CallRecord(
            lesson=lesson,
            role=role,
            model=spec.name,
            model_id=spec.id,
            attempt=label,
            input_tokens=usage.input_tokens,
            cache_read_tokens=usage.cache_read_tokens,
            cache_write_tokens=usage.cache_write_tokens,
            output_tokens=usage.output_tokens,
            thinking_tokens=usage.thinking_tokens,
            cost_usd=round(cost(spec, usage), 6),
            ttft_s=round(response.ttft_s, 3) if response else 0.0,
            total_s=round(response.total_s, 3) if response else 0.0,
            outcome=outcome,
            fixes=fixes,
            errors=len(errors),
            error_types=",".join(sorted({e.type for e in errors})),
            error_messages=error_messages(errors),
            escalation_reason=reason,
        )
        self.records.append(record)
        await self.journal.add(record)

    def _request(self, spec: ModelSpec, messages: list[LLMMessage], extra: str):
        """L1: the base system prompt (cached), then the lesson's own lines (its domains)."""
        return replace(request_for(spec, self.system, messages), system_extra=extra)

    async def _produce(
        self,
        llm: LimitedLLM,
        spec: ModelSpec,
        messages: list[LLMMessage],
        out: asyncio.Queue,
        extra: str = "",
    ) -> None:
        splitter = StreamSplitter()
        try:
            async for item in llm.stream(self._request(spec, messages, extra)):
                if isinstance(item, LLMResponse):
                    await out.put(("final", item))
                else:
                    for part in splitter.feed(item):
                        await out.put(part)
        except ProviderError as err:
            await out.put(("error", err))
        finally:
            await out.put(("done", None))

    async def _repair_step(
        self,
        llm: LimitedLLM,
        spec: ModelSpec,
        lesson: str,
        user: LLMMessage,
        header: Header,
        accepted: list[Step],
        raw: Any,
        step_id: str,
        errors: list[Problem],
        role: str,
        extra: str = "",
    ):
        """Up to max_repairs repairs of one step. Returns (report or None, last errors)."""
        for n in range(1, self.max_repairs + 1):
            label = f"{step_id}:reprise_{n}"
            draft = {"header": _dump(header), "steps": [*map(_dump, accepted), raw]}
            messages = [
                user,
                LLMMessage("assistant", compact(draft)),
                LLMMessage("user", repair_message(errors, [step_id])),
            ]
            try:
                response = await llm.complete(self._request(spec, messages, extra))
            except ProviderError as err:
                await self._log(lesson, spec, role, label, None, "erreur", reason=str(err))
                return None, errors
            try:
                answer = extract_json(response.text)
                steps = answer.get("steps") or []
                raw = next(s for s in steps if isinstance(s, dict) and s.get("id") == step_id)
            except (ExtractError, StopIteration, AttributeError):
                errors = [Problem("schema", step_id, "", (), "repair answer without this step")]
                await self._log(lesson, spec, role, label, response, "illisible", errors)
                continue
            report = validate_step(raw, header, accepted)
            outcome = "valide" if report.ok else "invalide"
            await self._log(lesson, spec, role, label, response, outcome, report.errors)
            if report.ok:
                return report, []
            errors = report.errors
        return None, errors

    async def events(
        self,
        request: LessonRequest,
        lesson: str = "",
        resume: tuple[Header, list[Step]] | None = None,
    ) -> AsyncIterator[dict]:
        lesson = lesson or uuid.uuid4().hex[:12]
        start = time.monotonic()
        user = LLMMessage("user", lesson_message(request))
        extra = lesson_extra(request)  # L1: the symbols of the lesson's domains
        messages = [user]
        if resume:
            done = [s.id for s in resume[1]]
            missing = [p.id for p in resume[0].plan if p.id not in done]
            draft = {"header": _dump(resume[0]), "steps": [_dump(s) for s in resume[1]]}
            messages = [
                user,
                LLMMessage("assistant", compact(draft)),
                LLMMessage("user", continue_message(done, missing)),
            ]
        reason = ""
        for rank, spec in enumerate(self.chain):
            role = "scenario" if rank == 0 else "escalade"
            llm = self.llm_for(spec)
            parts: asyncio.Queue = asyncio.Queue()
            on_wait = lambda position, q=parts: q.put_nowait(("wait", position))  # noqa: E731
            with call_context(priority=self.priority, on_wait=on_wait):
                producer = asyncio.create_task(self._produce(llm, spec, messages, parts, extra))
            header: Header | None = resume[0] if resume else None
            accepted: list[Step] = list(resume[1]) if resume else []
            removed: dict[str, dict] = {}  # removed step id -> its raw step
            stopped = ""
            final: LLMResponse | None = None
            draft_errors: list[Problem] = []
            fixes = 0
            first_step_s = 0.0
            try:
                while True:
                    kind, value = await parts.get()
                    if kind == "wait":
                        yield {"type": "wait", "position": value}
                        continue
                    if kind == "done":
                        break
                    if kind == "final":
                        final = value
                        continue
                    if kind == "error":
                        reason = f"{spec.name}: erreur du fournisseur ({value})"
                        if header is None:
                            break
                        stopped = accepted[-1].id if accepted else ""
                        break
                    if stopped:
                        continue  # the lesson stopped: the rest of the stream is ignored
                    if resume and kind == "header":
                        continue  # the header copied back: the lesson keeps its own
                    if header is None:
                        if kind != "header":
                            reason = f"{spec.name}: le flux ne commence pas par l'en-tête"
                            break
                        try:
                            header = validate_header(value)
                        except ScenarioInvalid as err:
                            draft_errors = [
                                Problem("schema", "", "", (), str(i)) for i in err.issues
                            ]  # noqa: E501
                            reason = f"{spec.name}: en-tête invalide ({len(err.issues)} erreur(s))"
                            break
                        yield {"type": "header", "header": _dump(header)}
                        continue
                    if kind == "bad":
                        m = re.search(_ID, value)
                        raw: Any = {"id": m.group(1)} if m else {}
                        report = None
                        errors = [Problem("schema", raw.get("id", "?"), "", (), "unreadable step")]
                    else:
                        raw = value
                        if resume and any(s.id == raw.get("id") for s in accepted):
                            continue  # a step already written, copied back
                        if any(depends_on([raw], r) for r in removed.values()):
                            stopped = accepted[-1].id if accepted else ""
                            continue
                        report = validate_step(raw, header, accepted)
                        errors = report.errors
                    step_id = raw.get("id", "?") if isinstance(raw, dict) else "?"
                    if report is None or not report.ok:
                        draft_errors += errors
                        report, errors = await self._repair_step(
                            llm,
                            spec,
                            lesson,
                            user,
                            header,
                            accepted,
                            raw,
                            step_id,
                            errors,
                            role,
                            extra,
                        )
                    if report is not None and report.ok:
                        fixes += len(report.fixes)
                        accepted.append(report.step)
                        if not first_step_s:
                            first_step_s = round(time.monotonic() - start, 3)
                        step_json = _dump(report.step)
                        yield {"type": "step", "step": step_json, "fixes": len(report.fixes)}
                        continue
                    # 3rd error on this step: remove it (later steps are checked against it)
                    if not accepted:
                        stopped = "-"
                        reason = f"{spec.name}: première étape refusée après les reprises"
                        continue
                    plan = [p for p in header.plan if p.id != step_id]
                    header = header.model_copy(update={"plan": plan})
                    removed[step_id] = raw if isinstance(raw, dict) else {}
                    yield {"type": "plan", "plan": [_dump(p) for p in plan], "removed": step_id}
            finally:
                if not producer.done():
                    producer.cancel()
                with contextlib.suppress(asyncio.CancelledError):
                    await producer
            outcome = "valide" if not draft_errors and header is not None else "invalide"
            if final is None and header is None:
                outcome = "erreur"
            await self._log(
                lesson,
                spec,
                role,
                "suite" if resume else "premier_jet",
                final,
                outcome,
                draft_errors,
                fixes,
                reason,
            )
            if header is None and rank < len(self.chain) - 1:
                continue  # nothing shown yet: the next model starts over
            if header is None or not accepted:
                status = "echec"
            elif removed or stopped or len(accepted) < len(header.plan):
                status = "partiel"
            else:
                status = "valide"
            spent = sum(r.cost_usd for r in self.records)
            yield {
                "type": "end",
                "status": status,
                "lesson": lesson,
                "model": spec.name,
                "steps": len(accepted),
                "removed": list(removed),
                "stopped_after": stopped if stopped != "-" else "",
                "reason": reason,
                "first_step_s": first_step_s,
                "total_s": round(time.monotonic() - start, 3),
                "cost_usd": round(spent, 6),
            }
            return
        yield {"type": "end", "status": "echec", "lesson": lesson, "reason": reason}


def sse(event: dict) -> str:
    return f"event: {event['type']}\ndata: {json.dumps(event, ensure_ascii=False)}\n\n"
