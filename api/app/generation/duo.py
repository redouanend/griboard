"""Duo generation (S08c): an architect plans the lesson, a cheaper executor writes the JSON.

- The **architect** (default `sonnet`, medium effort) streams the scene plan with
  docs/PROMPT_SCENARIO.md + docs/PROMPT_PLAN.md as its system prompt; `PlanSplitter` cuts it
  into sections (`# EN-TÊTE`, `# ÉTAPE n`, `# ÉTAT FINAL`) as they complete.
- The **executor** (default `haiku`, low effort) writes the scenario JSON with
  docs/PROMPT_SCENARIO.md + docs/PROMPT_EXECUTANT.md. Two strategies:
  - `etapes` (default): one executor call for the header + step 1 as soon as the section
    « ÉTAPE 1 » is complete, then one call per step, in one conversation (the header and the
    steps already written stay in the prompt cache); the first step does not wait for the
    whole plan.
  - `bloc`: the executor waits for the whole plan, then writes the whole scenario in one
    streamed call (steps validated as they close).
- Each part is validated as in S08 (`validate_header`, `validate_step`); a refused step gets
  `max_repairs` targeted repairs **by the executor**, with the plan of the step in the repair
  message; then the step is **escalated to the architect**, who writes its JSON itself (reason
  noted); then it is removed (later steps that depend on it stop the lesson) as in S08.
- The code owns `header.plan`: one entry per plan section (`s1`, `s2`… with the title, kind and
  duration of the heading); it grows while the plan streams (`plan` events).

Events (SSE) are those of `ProgressiveGenerator`: `wait`, `header`, `step`, `plan`, `end`;
`run()` collects them into a `DuoResult` (whole scenario, plan text, costs split by role).
"""

import asyncio
import contextlib
import json
import time
import uuid
from collections.abc import AsyncIterator, Callable
from dataclasses import dataclass, field
from typing import Any

from app.generation.budget import Budget, BudgetExceeded
from app.generation.extract import ExtractError, StreamSplitter, extract_json
from app.generation.journal import CallRecord, Journal, MemoryJournal, error_messages
from app.generation.loop import (
    GenerationResult,
    LLMFor,
    _llm_for_real,
    compact,
    depends_on,
    minutes_of,
    salvage,
)
from app.generation.plan import FINAL, HEADER, STEP, PlanSplitter, Section
from app.generation.prompts import (
    LessonRequest,
    architect_prompt,
    escalation_message,
    executor_block_message,
    executor_first_message,
    executor_header_repair_message,
    executor_prompt,
    executor_repair_message,
    executor_step_message,
    lesson_message,
)
from app.providers.errors import ProviderError
from app.providers.limits import Priority, call_context
from app.providers.llm import LLMMessage, LLMResponse, request_for
from app.providers.registry import ModelSpec, Usage, cost
from app.scenario.check import ScenarioInvalid, validate_header
from app.scenario.models import Header, PlanItem, Step
from app.scenario.report import Problem
from app.scenario.validate import validate_scenario, validate_step

STRATEGIES = ("etapes", "bloc")
ARCHITECT, EXECUTOR, ESCALATION = "architecte", "executant", "escalade"


def _dump(model: Any) -> dict[str, Any]:
    return model.model_dump(mode="json", exclude_unset=True, by_alias=True)


def _plan_item(section: Section) -> PlanItem:
    try:
        return PlanItem(**section.plan_item())
    except ValueError:  # a title the schema refuses: a neutral one
        item = section.plan_item()
        return PlanItem(**{**item, "title": f"Étape {section.num}"})


def _pick_step(answer: dict[str, Any], step_id: str) -> Any:
    steps = answer.get("steps")
    if not isinstance(steps, list) or not steps:
        raise ExtractError("no step in the answer")
    for s in steps:
        if isinstance(s, dict) and s.get("id") == step_id:
            return s
    return steps[0]


def _with_id(raw: Any, step_id: str) -> Any:
    """The code imposes step ids (`s1`, `s2`…): nothing else refers to them."""
    if isinstance(raw, dict) and raw.get("id") != step_id:
        raw = {**raw, "id": step_id}
    return raw


def _schema_errors(err: ScenarioInvalid) -> list[Problem]:
    return [Problem("schema", "", "", (), str(i)) for i in err.issues]


@dataclass
class _Run:
    """The state of one duo generation."""

    lesson: str
    request: LessonRequest
    start: float
    queue: asyncio.Queue = field(default_factory=asyncio.Queue)
    header_section: Section | None = None
    steps: list[Section] = field(default_factory=list)  # step sections received
    final_section: Section | None = None
    plan_text: str = ""
    plan_done: bool = False
    final_started: bool = False  # the heading « ÉTAT FINAL » was read
    plan_error: str = ""
    plan_first_step_s: float = 0.0  # section ÉTAPE 1 complete
    plan_s: float = 0.0  # whole plan received
    header: Header | None = None
    header_raw: dict[str, Any] | None = None
    shown_plan: int = 0  # plan entries already sent to the client
    accepted: list[Step] = field(default_factory=list)
    raw_steps: list[dict[str, Any]] = field(default_factory=list)
    removed: dict[str, dict] = field(default_factory=dict)
    escalations: list[str] = field(default_factory=list)  # "s3: reason"
    repairs: int = 0
    fixes: int = 0
    first_step_s: float = 0.0
    stopped: str = ""
    reason: str = ""
    status: str = "echec"
    budget_error: BudgetExceeded | None = None

    def elapsed(self) -> float:
        return round(time.monotonic() - self.start, 3)

    def items(self) -> list[PlanItem]:
        return [_plan_item(s) for s in self.steps if s.step_id not in self.removed]


@dataclass
class DuoResult(GenerationResult):
    plan: str = ""
    plan_s: float = 0.0
    plan_first_step_s: float = 0.0
    escalations: list[str] = field(default_factory=list)

    def cost_of(self, *roles: str) -> float:
        return sum(r.cost_usd for r in self.records if r.role in roles)

    @property
    def architect_cost_usd(self) -> float:
        return self.cost_of(ARCHITECT, ESCALATION)

    @property
    def executor_cost_usd(self) -> float:
        return self.cost_of(EXECUTOR)


@dataclass
class DuoGenerator:
    architect: ModelSpec
    executor: ModelSpec
    llm_for: LLMFor = _llm_for_real
    journal: Journal = field(default_factory=MemoryJournal)
    max_repairs: int = 2
    strategy: str = "etapes"
    priority: Priority = Priority.LESSON
    budget: Budget | None = None
    architect_system: str = ""
    executor_system: str = ""
    records: list[CallRecord] = field(default_factory=list)
    last: _Run | None = None

    def __post_init__(self) -> None:
        if self.strategy not in STRATEGIES:
            raise ValueError(f"strategy must be one of {STRATEGIES}")
        self.architect_system = self.architect_system or architect_prompt()
        self.executor_system = self.executor_system or executor_prompt()

    @property
    def name(self) -> str:
        return f"{self.architect.name}+{self.executor.name}"

    # --- calls and journal -------------------------------------------------------------

    async def _log(
        self,
        run: _Run,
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
            lesson=run.lesson,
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

    async def _stream(
        self,
        spec: ModelSpec,
        system: str,
        messages: list[LLMMessage],
        on_text: Callable[[str], Any] | None = None,
        json_out: bool = True,
    ) -> LLMResponse:
        """One streamed call (streaming also for short answers: no SDK limit on long
        non-streamed requests, and the limiter's timeout applies per chunk)."""
        request = request_for(spec, system, messages, json=json_out)
        if self.budget is not None:
            self.budget.check(spec, request)  # raises BudgetExceeded
        final: LLMResponse | None = None
        with call_context(priority=self.priority):
            async for item in self.llm_for(spec).stream(request):
                if isinstance(item, LLMResponse):
                    final = item
                elif on_text is not None:
                    result = on_text(item)
                    if asyncio.iscoroutine(result):
                        await result
        assert final is not None, "a stream ends with its final response"
        if self.budget is not None:
            self.budget.spend(spec, final.usage)
        return final

    async def _ask(
        self,
        run: _Run,
        spec: ModelSpec,
        system: str,
        messages: list[LLMMessage],
        role: str,
        label: str,
    ) -> tuple[LLMResponse | None, dict[str, Any] | None]:
        """A call whose JSON answer is read; provider errors and unreadable answers are logged
        here (the caller logs the validation outcome)."""
        try:
            response = await self._stream(spec, system, messages)
        except ProviderError as err:
            await self._log(run, spec, role, label, None, "erreur", reason=str(err))
            return None, None
        try:
            return response, extract_json(response.text)
        except ExtractError as err:
            errors = [Problem("schema", "", "", (), f"unreadable answer: {err}")]
            await self._log(run, spec, role, label, response, "illisible", errors)
            return response, None

    # --- the architect -----------------------------------------------------------------

    def _architect_messages(self, run: _Run) -> list[LLMMessage]:
        return [LLMMessage("user", lesson_message(run.request))]

    async def _architect(self, run: _Run) -> None:
        splitter = PlanSplitter()
        response: LLMResponse | None = None

        async def feed(chunk: str) -> None:
            for section in splitter.feed(chunk):
                if section.kind == STEP and section.num == 1:
                    run.plan_first_step_s = run.elapsed()
                await run.queue.put(("section", section))
            if splitter.current_kind == FINAL and not run.final_started:
                run.final_started = True  # the last step is known: it waits for the final state

        try:
            response = await self._stream(
                self.architect,
                self.architect_system,
                self._architect_messages(run),
                on_text=feed,
                json_out=False,
            )
            for section in splitter.close():
                await run.queue.put(("section", section))
            cut = response.stop_reason in ("max_tokens", "length", "MAX_TOKENS")
            await self._log(
                run, self.architect, ARCHITECT, "plan", response, "coupe" if cut else "plan"
            )
            if cut:
                await run.queue.put(("error", f"{self.architect.name}: plan coupé (max_tokens)"))
        except ProviderError as err:
            await self._log(run, self.architect, ARCHITECT, "plan", None, "erreur", reason=str(err))
            await run.queue.put(("error", f"{self.architect.name}: erreur du fournisseur ({err})"))
        except BudgetExceeded as err:
            await run.queue.put(("budget", err))
        finally:
            run.plan_text = splitter.text
            run.plan_s = run.elapsed()
            await run.queue.put(("done", None))

    async def _pull(self, run: _Run) -> None:
        kind, value = await run.queue.get()
        if kind == "section":
            if value.kind == HEADER and run.header_section is None:
                run.header_section = value
            elif value.kind == STEP:
                run.steps.append(value)
            elif value.kind != HEADER:
                run.final_section = value
        elif kind == "error":
            run.plan_error = value
        elif kind == "budget":
            run.budget_error = value
        elif kind == "done":
            run.plan_done = True

    async def _wait_step(self, run: _Run, num: int) -> Section | None:
        while len(run.steps) < num and not run.plan_done:
            await self._pull(run)
        if run.budget_error is not None:
            raise run.budget_error
        return run.steps[num - 1] if len(run.steps) >= num else None

    async def _wait_plan(self, run: _Run) -> None:
        while not run.plan_done:
            await self._pull(run)
        if run.budget_error is not None:
            raise run.budget_error

    def _grow(self, run: _Run) -> list[dict]:
        """`plan` events when new step sections arrived after the header was shown."""
        if run.header is None:
            return []
        items = run.items()
        if len(items) == run.shown_plan:
            return []
        run.header = run.header.model_copy(update={"plan": items})
        run.shown_plan = len(items)
        return [{"type": "plan", "plan": [_dump(p) for p in items]}]

    async def _escalate(
        self,
        run: _Run,
        section: Section,
        errors: list[Problem],
        refused: Any,
        with_header: bool = False,
    ) -> dict[str, Any] | None:
        """The architect writes the step itself (and the header with step 1 if asked)."""
        context = {"header": run.header_raw or {}, "steps": run.raw_steps}
        reason = (
            f"{section.step_id}: {self.executor.name} invalide après {self.max_repairs} "
            f"reprise(s), {len(errors)} erreur(s) ({','.join(sorted({e.type for e in errors}))})"
        )
        run.escalations.append(reason)
        messages = [
            *self._architect_messages(run),
            LLMMessage("assistant", run.plan_text.strip() or "(plan)"),
            LLMMessage(
                "user",
                escalation_message(
                    section.step_id,
                    section.text,
                    errors,
                    compact(context),
                    compact(refused) if isinstance(refused, dict) else str(refused),
                    with_header,
                ),
            ),
        ]
        label = f"{section.step_id}:escalade"
        response, answer = await self._ask(
            run, self.architect, self.architect_system, messages, ESCALATION, label
        )
        if answer is None:
            return None
        answer["_response"] = response
        answer["_reason"] = reason
        return answer

    # --- header and steps --------------------------------------------------------------

    async def _settle_header(self, run: _Run, raw: Any, base: list[LLMMessage], step1: Any) -> Any:
        """Validate the executor's header (repairs, then escalation with step 1). Returns the
        step 1 to use (the architect's when it rewrote the header), or None on failure."""
        errors: list[Problem] = []
        for n in range(self.max_repairs + 2):
            if isinstance(raw, dict):
                raw = {**raw, "plan": [_dump(p) for p in run.items()]}
                try:
                    run.header = validate_header(raw)
                    run.header_raw = raw
                    run.shown_plan = len(run.header.plan)
                    return step1
                except ScenarioInvalid as err:
                    errors = _schema_errors(err)
            else:
                errors = [Problem("schema", "", "", (), "no header in the answer")]
            run.reason = f"en-tête invalide ({len(errors)} erreur(s))"
            if n < self.max_repairs:
                label = f"en-tete:reprise_{n + 1}"
                messages = [
                    *base,
                    LLMMessage("user", executor_header_repair_message(errors)),
                ]
                response, answer = await self._ask(
                    run, self.executor, self.executor_system, messages, EXECUTOR, label
                )
                run.repairs += 1
                if answer is not None:
                    await self._log(run, self.executor, EXECUTOR, label, response, "reprise")
                    raw = answer.get("header")
                    base = [*base[:-1], LLMMessage("assistant", compact(answer))]
                continue
            if n == self.max_repairs:
                section = run.steps[0]
                answer = await self._escalate(run, section, errors, raw, with_header=True)
                if answer is None:
                    return None
                response = answer.pop("_response")
                answer.pop("_reason")
                await self._log(
                    run, self.architect, ESCALATION, "en-tete:escalade", response, "reprise"
                )
                raw = answer.get("header")
                try:
                    step1 = _pick_step(answer, "s1")
                except ExtractError:
                    pass
        return None

    async def _settle_step(
        self,
        run: _Run,
        section: Section,
        raw: Any,
        base: Callable[[Any], list[LLMMessage]],
        label: str,
        response: LLMResponse | None,
    ) -> tuple[Step | None, Any, int]:
        """Validate one step: executor repairs, then escalation to the architect.
        Returns (accepted step or None, its raw form, number of fixes)."""
        sid = section.step_id
        assert run.header is not None
        raw = _with_id(raw, sid)

        def check(value: Any) -> tuple[Step | None, list[Problem], int]:
            if not isinstance(value, dict):
                return None, [Problem("schema", sid, "", (), "unreadable step")], 0
            report = validate_step(value, run.header, run.accepted)
            return (report.step if report.ok else None), report.errors, len(report.fixes)

        step, errors, fixes = check(raw)
        if response is not None:
            outcome = "valide" if step is not None else "invalide"
            await self._log(run, self.executor, EXECUTOR, label, response, outcome, errors, fixes)
        n = 0
        while step is None and n < self.max_repairs:
            n += 1
            run.repairs += 1
            rlabel = f"{sid}:reprise_{n}"
            messages = [
                *base(raw),
                LLMMessage("user", executor_repair_message(errors, sid, section.text)),
            ]
            response, answer = await self._ask(
                run, self.executor, self.executor_system, messages, EXECUTOR, rlabel
            )
            if answer is None:
                continue
            try:
                raw = _with_id(_pick_step(answer, sid), sid)
            except ExtractError:
                errors = [Problem("schema", sid, "", (), "repair answer without this step")]
                await self._log(run, self.executor, EXECUTOR, rlabel, response, "illisible", errors)
                continue
            step, errors, fixes = check(raw)
            outcome = "valide" if step is not None else "invalide"
            await self._log(run, self.executor, EXECUTOR, rlabel, response, outcome, errors, fixes)
        if step is None:
            answer = await self._escalate(run, section, errors, raw)
            if answer is not None:
                response = answer.pop("_response")
                reason = answer.pop("_reason")
                try:
                    raw = _with_id(_pick_step(answer, sid), sid)
                    step, errors, fixes = check(raw)
                    outcome = "valide" if step is not None else "invalide"
                except ExtractError:
                    outcome = "illisible"
                await self._log(
                    run,
                    self.architect,
                    ESCALATION,
                    f"{sid}:escalade",
                    response,
                    outcome,
                    errors,
                    fixes,
                    reason,
                )
        return step, raw, fixes

    async def _place(
        self, run: _Run, section: Section, step: Step | None, raw: Any, fixes: int
    ) -> list[dict]:
        """Accept, or remove, a settled step; the events to send."""
        if step is not None:
            run.accepted.append(step)
            run.raw_steps.append(raw)
            run.fixes += fixes
            if not run.first_step_s:
                run.first_step_s = run.elapsed()
            return [{"type": "step", "step": _dump(step), "fixes": fixes}]
        if not run.accepted:
            run.stopped = "-"
            run.reason = f"{section.step_id}: première étape refusée après reprises et escalade"
            return []
        run.removed[section.step_id] = raw if isinstance(raw, dict) else {}
        items = run.items()
        assert run.header is not None
        run.header = run.header.model_copy(update={"plan": items})
        run.shown_plan = len(items)
        return [{"type": "plan", "plan": [_dump(p) for p in items], "removed": section.step_id}]

    def _depends_on_removed(self, run: _Run, raw: Any) -> bool:
        return isinstance(raw, dict) and any(depends_on([raw], r) for r in run.removed.values())

    # --- strategy `etapes` -------------------------------------------------------------

    async def _etapes(self, run: _Run) -> AsyncIterator[dict]:
        first = await self._wait_step(run, 1)
        if run.header_section is None or first is None:
            run.reason = run.plan_error or "plan sans en-tête ou sans étape"
            return
        user = LLMMessage(
            "user", executor_first_message(run.request, run.header_section.text, first.text)
        )
        label = "s1:premier_jet"
        response, answer = await self._ask(
            run, self.executor, self.executor_system, [user], EXECUTOR, label
        )
        if answer is None:  # an unreadable first answer: one more try, then the architect
            response, answer = await self._ask(
                run, self.executor, self.executor_system, [user], EXECUTOR, "s1:premier_jet_2"
            )
        if answer is None:
            answer = await self._escalate(
                run, first, [Problem("schema", "s1", "", (), "unreadable")], "", with_header=True
            )
            if answer is None:
                run.reason = "en-tête et étape 1 illisibles"
                return
            await self._log(
                run,
                self.architect,
                ESCALATION,
                "s1:escalade",
                answer.pop("_response"),
                "reprise",
                reason=answer.pop("_reason"),
            )
            response = None  # the architect's answer is logged: not as the executor's
        try:
            step1 = _pick_step(answer, "s1")
        except ExtractError:
            step1 = None
        draft = LLMMessage("assistant", compact(answer))
        step1 = await self._settle_header(run, answer.get("header"), [user, draft], step1)
        if run.header is None:
            if response is not None:
                await self._log(run, self.executor, EXECUTOR, label, response, "invalide")
            return
        yield {"type": "header", "header": _dump(run.header)}
        history: list[LLMMessage] = [user]

        def base_first(raw: Any) -> list[LLMMessage]:
            return [
                user,
                LLMMessage("assistant", compact({"header": run.header_raw, "steps": [raw]})),
            ]

        step, raw, fixes = await self._settle_step(run, first, step1, base_first, label, response)
        for event in await self._place(run, first, step, raw, fixes):
            yield event
        if step is None:
            return
        history.append(LLMMessage("assistant", compact({"header": run.header_raw, "steps": [raw]})))
        pending_removed: list[str] = []
        num = 1
        while True:
            num += 1
            section = await self._wait_step(run, num)
            for event in self._grow(run):
                yield event
            if section is None:
                break
            final = ""
            if run.final_started and num == len(run.steps):
                await self._wait_plan(run)  # a few lines: the last step gets the final state
            if run.plan_done and num == len(run.steps) and run.final_section is not None:
                final = run.final_section.text
            ask = LLMMessage(
                "user", executor_step_message(num, section.text, final, pending_removed)
            )
            label = f"{section.step_id}:premier_jet"
            response, answer = await self._ask(
                run, self.executor, self.executor_system, [*history, ask], EXECUTOR, label
            )
            raw: Any = None
            if answer is not None:
                with contextlib.suppress(ExtractError):
                    raw = _pick_step(answer, section.step_id)
            if self._depends_on_removed(run, raw):
                run.stopped = run.accepted[-1].id
                run.reason = f"{section.step_id} dépend d'une étape retirée"
                break
            prefix = [*history, ask]

            def base(value: Any, prefix=prefix) -> list[LLMMessage]:
                return [*prefix, LLMMessage("assistant", compact({"steps": [value]}))]

            step, raw, fixes = await self._settle_step(run, section, raw, base, label, response)
            for event in await self._place(run, section, step, raw, fixes):
                yield event
            if run.stopped:
                break
            if step is not None:
                history += [ask, LLMMessage("assistant", compact({"steps": [raw]}))]
                pending_removed = []
            else:
                history += [ask, LLMMessage("assistant", '{"steps": []}')]
                pending_removed.append(section.step_id)

    # --- strategy `bloc` ---------------------------------------------------------------

    async def _bloc(self, run: _Run) -> AsyncIterator[dict]:
        await self._wait_plan(run)
        if run.header_section is None or not run.steps:
            run.reason = run.plan_error or "plan sans en-tête ou sans étape"
            return
        user = LLMMessage("user", executor_block_message(run.request, run.plan_text))
        parts: asyncio.Queue = asyncio.Queue()
        splitter = StreamSplitter()

        async def produce() -> None:
            try:
                response = await self._stream(
                    self.executor,
                    self.executor_system,
                    [user],
                    on_text=lambda chunk: [parts.put_nowait(p) for p in splitter.feed(chunk)],
                )
                await parts.put(("final", response))
            except ProviderError as err:
                await parts.put(("error", err))
            except BudgetExceeded as err:
                await parts.put(("budget", err))
            finally:
                await parts.put(("done", None))

        producer = asyncio.create_task(produce())
        final: LLMResponse | None = None
        header_raw: Any = None
        num = 0
        try:
            while True:
                kind, value = await parts.get()
                if kind == "done":
                    break
                if kind == "final":
                    final = value
                    continue
                if kind == "budget":
                    raise value
                if kind == "error":
                    run.reason = f"{self.executor.name}: erreur du fournisseur ({value})"
                    if not run.accepted:
                        run.stopped = "-"
                    else:
                        run.stopped = run.accepted[-1].id
                    break
                if run.stopped:
                    continue
                if run.header is None and kind == "header":
                    header_raw = value
                    continue
                if run.header is None:
                    step1 = value if kind == "step" else None
                    draft = LLMMessage(
                        "assistant", compact({"header": header_raw, "steps": [step1]})
                    )
                    step1 = await self._settle_header(run, header_raw, [user, draft], step1)
                    if run.header is None:
                        break
                    yield {"type": "header", "header": _dump(run.header)}
                    value, kind = step1, "step"
                num += 1
                if num > len(run.steps):
                    continue  # a step that is not in the plan
                section = run.steps[num - 1]
                raw = value if kind == "step" else None
                if self._depends_on_removed(run, raw):
                    run.stopped = run.accepted[-1].id
                    run.reason = f"{section.step_id} dépend d'une étape retirée"
                    continue

                def base(v: Any) -> list[LLMMessage]:
                    steps = [*run.raw_steps, v]
                    return [
                        user,
                        LLMMessage(
                            "assistant", compact({"header": run.header_raw, "steps": steps})
                        ),
                    ]

                step, raw, fixes = await self._settle_step(
                    run, section, raw, base, f"{section.step_id}:premier_jet", None
                )
                for event in await self._place(run, section, step, raw, fixes):
                    yield event
        finally:
            if not producer.done():
                producer.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await producer
        outcome = "valide" if not run.repairs and not run.escalations else "invalide"
        await self._log(run, self.executor, EXECUTOR, "bloc", final, outcome if final else "erreur")

    # --- entry points ------------------------------------------------------------------

    async def events(self, request: LessonRequest, lesson: str = "") -> AsyncIterator[dict]:
        run = _Run(lesson or uuid.uuid4().hex[:12], request, time.monotonic())
        self.last = run
        with call_context(priority=self.priority):
            producer = asyncio.create_task(self._architect(run))
        try:
            source = self._bloc(run) if self.strategy == "bloc" else self._etapes(run)
            async for event in source:
                yield event
            if not run.stopped and run.header is not None:
                await self._wait_plan(run)  # the plan ends before its last step anyway
                for event in self._grow(run):
                    yield event
                if run.plan_error and run.accepted:  # a cut plan: the lesson stops here
                    run.stopped = run.accepted[-1].id
                    run.reason = run.plan_error
        finally:
            if not producer.done():
                producer.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await producer
        if run.header is None or not run.accepted:
            run.status = "echec"
        elif run.removed or run.stopped or len(run.accepted) < len(run.header.plan):
            run.status = "partiel"
        else:
            run.status = "valide"
        records = [r for r in self.records if r.lesson == run.lesson]
        yield {
            "type": "end",
            "status": run.status,
            "lesson": run.lesson,
            "model": self.name,
            "steps": len(run.accepted),
            "removed": list(run.removed),
            "stopped_after": run.stopped if run.stopped != "-" else "",
            "reason": run.reason,
            "escalations": run.escalations,
            "first_step_s": run.first_step_s,
            "plan_first_step_s": run.plan_first_step_s,
            "plan_s": run.plan_s,
            "total_s": run.elapsed(),
            "cost_usd": round(sum(r.cost_usd for r in records), 6),
            "architect_cost_usd": round(
                sum(r.cost_usd for r in records if r.role in (ARCHITECT, ESCALATION)), 6
            ),
            "executor_cost_usd": round(sum(r.cost_usd for r in records if r.role == EXECUTOR), 6),
        }

    def scenario(self) -> dict[str, Any] | None:
        """The whole scenario of the last run, as written (the code's `header.plan`)."""
        run = self.last
        if run is None or run.header_raw is None or not run.raw_steps:
            return None
        plan = [_dump(p) for p in run.items() if p.id in {s.id for s in run.accepted}]
        header = {**run.header_raw, "plan": plan}
        return json.loads(json.dumps({"header": header, "steps": run.raw_steps}))

    async def run(self, request: LessonRequest, lesson: str = "") -> DuoResult:
        """The whole lesson (`comparer`, `generer`): the events, then a full validation."""
        lesson = lesson or uuid.uuid4().hex[:12]
        start = time.monotonic()
        self.records = []
        end: dict = {}
        async for event in self.events(request, lesson):
            if event["type"] == "end":
                end = event
        run = self.last
        assert run is not None
        result = DuoResult(lesson, False, None, "echec", records=list(self.records))
        result.model = self.name
        result.plan = run.plan_text
        result.plan_s = run.plan_s
        result.plan_first_step_s = run.plan_first_step_s
        result.first_step_s = run.first_step_s
        result.repairs = run.repairs
        result.escalations = run.escalations
        result.escalated = bool(run.escalations)
        result.escalation_reason = "; ".join(run.escalations)
        result.removed_steps = list(run.removed)
        result.stopped_after = end.get("stopped_after", "")
        scenario = self.scenario()
        if scenario is not None:
            report = validate_scenario(scenario)
            if report.ok:
                result.scenario, result.minutes = scenario, minutes_of(report)
                result.status = end.get("status", "partiel")
                result.ok = result.status == "valide"
            else:  # should not happen: every step was validated after the previous ones
                result.report_errors = [e.to_dict() for e in report.errors]
                kept, removed, stopped, minutes = salvage(scenario)
                if kept is not None and kept.get("steps"):
                    result.scenario, result.status, result.minutes = kept, "partiel", minutes
                    result.removed_steps += removed
                    result.stopped_after = stopped or result.stopped_after
        result.valid_first_draft = result.ok and not run.repairs and not run.escalations
        if not result.escalation_reason and end.get("reason"):
            result.escalation_reason = end["reason"]
        result.total_s = round(time.monotonic() - start, 3)
        return result
