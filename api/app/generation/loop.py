"""Generation of a whole scenario: first draft, validation, targeted repairs, cascade.

`generate()`:
1. the model writes the scenario (streamed: delays measured, including the moment the first
   step is complete);
2. the JSON is extracted and fully validated (`validate_scenario`, automatic fixes);
3. while it is invalid, at most `max_repairs` targeted repairs (docs/PROMPT_REPRISE.md): only
   the failing steps (or the header) are asked for; the returned steps replace those with the
   same `id`, then a new full validation;
4. cascade: if the scenario is still invalid after the repairs of a model (or at its first
   invalid draft, `cascade_mode="premiere_erreur"`), the next model of the chain starts over;
   the reason is logged;
5. if every model fails: the failing steps are removed when no later step depends on them,
   otherwise the lesson stops cleanly before the first failing step (`salvage`).

Every call goes to the journal (tokens, cost, delays, outcome).
"""

import json
import re
import time
import uuid
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from typing import Any

from app.generation.budget import Budget
from app.generation.extract import ExtractError, StreamSplitter, extract_json
from app.generation.journal import CallRecord, Journal, MemoryJournal, error_messages
from app.generation.prompts import (
    LessonRequest,
    lesson_extra,
    lesson_message,
    repair_message,
    system_prompt,
    unreadable_message,
)
from app.providers.errors import ProviderError
from app.providers.llm import LimitedLLM, LLMMessage, LLMResponse, request_for
from app.providers.registry import ModelSpec, Usage, cost
from app.scenario.check import ScenarioInvalid
from app.scenario.check import validate_scenario as check_scenario
from app.scenario.clock import build_lesson
from app.scenario.report import Problem
from app.scenario.validate import Report, validate_scenario

CASCADE_MODES = ("reprises", "premiere_erreur", "non")
_STEP_PATH = r"steps\[(\d+)\](?:\{([^}]+)\})?"

# provider of a model -> its LLM (limited); injected so tests and `--simule` use fakes
LLMFor = Callable[[ModelSpec], LimitedLLM]


def _llm_for_real(spec: ModelSpec) -> LimitedLLM:
    from app.providers.llm import get_llm

    return get_llm(provider=spec.provider)


@dataclass
class Attempt:
    model: str
    label: str
    outcome: str
    fixes: int = 0
    errors: int = 0
    error_types: list[str] = field(default_factory=list)


@dataclass
class GenerationResult:
    lesson: str
    ok: bool
    scenario: dict[str, Any] | None
    status: str  # "valide", "partiel" (steps removed or lesson cut), "echec"
    attempts: list[Attempt] = field(default_factory=list)
    records: list[CallRecord] = field(default_factory=list)
    repairs: int = 0
    escalated: bool = False
    escalation_reason: str = ""
    removed_steps: list[str] = field(default_factory=list)
    stopped_after: str = ""  # last kept step when the lesson stops early
    valid_first_draft: bool = False
    first_step_s: float = 0.0  # delay before the first complete step of the first draft
    total_s: float = 0.0
    model: str = ""  # model of the scenario kept
    report_errors: list[dict] = field(default_factory=list)
    minutes: float = 0.0  # estimated duration of the scenario kept

    @property
    def cost_usd(self) -> float:
        return sum(r.cost_usd for r in self.records)

    @property
    def usage(self) -> Usage:
        total = Usage()
        for r in self.records:
            total = total + Usage(
                r.input_tokens,
                r.cache_read_tokens,
                r.cache_write_tokens,
                r.output_tokens,
                r.thinking_tokens,
            )
        return total

    @property
    def cost_per_minute(self) -> float:
        m = self.minutes
        return self.cost_usd / m if m else 0.0


def minutes_of(report: Report) -> float:
    """Estimated duration of a validated scenario (rhythm without voice, docs/LECTEUR.md)."""
    if report.scenario is None:
        return 0.0
    return round(sum(s.dur for s in build_lesson(report.scenario)) / 60, 3)


def failing_steps(errors: list[Problem], raw: dict[str, Any]) -> tuple[list[str], bool]:
    """(ids of the failing steps in plan order, whether the header fails)."""
    steps = raw.get("steps") if isinstance(raw.get("steps"), list) else []
    ids = [s.get("id") if isinstance(s, dict) else None for s in steps]
    found: set[str] = set()
    header = False
    for e in errors:
        if e.step:
            found.add(e.step)
            continue
        m = re.search(_STEP_PATH, e.msg)
        if m:
            sid = m.group(2) or (ids[int(m.group(1))] if int(m.group(1)) < len(ids) else None)
            if sid:
                found.add(str(sid))
                continue
        header = True
    order = [i for i in ids if i in found] + sorted(found - set(ids))
    return order, header


def merge(raw: dict[str, Any], patch: dict[str, Any]) -> dict[str, Any]:
    """Returned steps replace those with the same id; a returned header replaces the header."""
    out = json.loads(json.dumps(raw))
    if isinstance(patch.get("header"), dict):
        out["header"] = patch["header"]
    new_steps = patch.get("steps")
    if isinstance(new_steps, list):
        by_id = {s.get("id"): s for s in new_steps if isinstance(s, dict)}
        steps = out.get("steps") or []
        for i, s in enumerate(steps):
            if isinstance(s, dict) and s.get("id") in by_id:
                steps[i] = by_id.pop(s.get("id"))
        steps.extend(by_id.values())  # steps missing from the draft come at the end
        out["steps"] = steps
    return out


def fixed_raw(report: Report, raw: dict[str, Any]) -> dict[str, Any]:
    """The scenario with the validator's automatic fixes, sent back in a repair conversation
    (the repairs start from the right colors and sides). The saved scenario stays the raw
    one: the fixes are applied again at each validation. Falls back to the raw scenario when
    the dump is not a valid input (symbols already expanded into too many actions...)."""
    if report.scenario is None:
        return raw
    dump = report.scenario.model_dump(mode="json", exclude_unset=True, by_alias=True)
    try:
        check_scenario(dump, complete=False)
    except ScenarioInvalid:
        return raw
    return dump


def compact(raw: dict[str, Any]) -> str:
    return json.dumps(raw, ensure_ascii=False, separators=(",", ":"))


def _defined_ids(step: dict[str, Any]) -> set[str]:
    out: set[str] = set()

    def walk(v: Any) -> None:
        if isinstance(v, dict):
            if isinstance(v.get("id"), str) and v is not step:
                out.add(v["id"])
            for x in v.values():
                walk(x)
        elif isinstance(v, list):
            for x in v:
                walk(x)

    walk(step)
    return out


def _references(step: dict[str, Any], ids: set[str]) -> bool:
    found = False

    def walk(v: Any) -> None:
        nonlocal found
        if found:
            return
        if isinstance(v, str):
            if v in ids:
                found = True
        elif isinstance(v, dict):
            for x in v.values():
                walk(x)
        elif isinstance(v, list):
            for x in v:
                walk(x)

    walk(step)
    return found


def depends_on(later: list[dict[str, Any]], step: dict[str, Any]) -> bool:
    """Whether a later step refers to an element drawn by `step` (an exact id value)."""
    ids = _defined_ids(step)
    return bool(ids) and any(_references(s, ids) for s in later)


def drop_step(raw: dict[str, Any], step_id: str) -> dict[str, Any]:
    out = json.loads(json.dumps(raw))
    out["steps"] = [s for s in out.get("steps", []) if s.get("id") != step_id]
    plan = out.get("header", {}).get("plan", [])
    out["header"]["plan"] = [p for p in plan if p.get("id") != step_id]
    return out


def cut_before(raw: dict[str, Any], step_id: str) -> dict[str, Any]:
    out = json.loads(json.dumps(raw))
    steps = out.get("steps", [])
    index = next((i for i, s in enumerate(steps) if s.get("id") == step_id), len(steps))
    kept = steps[:index]
    out["steps"] = kept
    keep = {s.get("id") for s in kept}
    out["header"]["plan"] = [p for p in out["header"].get("plan", []) if p.get("id") in keep]
    return out


def salvage(raw: dict[str, Any]) -> tuple[dict[str, Any] | None, list[str], str, float]:
    """Remove the failing steps no later step depends on; otherwise stop the lesson before
    the first failing step. Returns (valid scenario or None, removed steps, last kept step,
    minutes)."""
    removed: list[str] = []
    for _ in range(len(raw.get("steps", [])) + 1):
        report = validate_scenario(raw)
        if report.ok:
            return raw, removed, "", minutes_of(report)
        bad, header_bad = failing_steps(report.errors, raw)
        if header_bad or not bad:
            return None, removed, "", 0.0
        steps = raw.get("steps", [])
        index = next(i for i, s in enumerate(steps) if s.get("id") == bad[0])
        if index == 0:
            return None, removed, "", 0.0
        if depends_on(steps[index + 1 :], steps[index]):
            cut = cut_before(raw, bad[0])
            report = validate_scenario(cut)
            if report.ok:
                return cut, removed, cut["steps"][-1]["id"], minutes_of(report)
            raw = cut  # an earlier problem remains: go on
            continue
        removed.append(bad[0])
        raw = drop_step(raw, bad[0])
    return None, removed, "", 0.0


@dataclass
class Generator:
    """One lesson generation with a chain of models (one model, or a cascade)."""

    chain: list[ModelSpec]
    llm_for: LLMFor = _llm_for_real
    journal: Journal = field(default_factory=MemoryJournal)
    max_repairs: int = 2
    cascade_mode: str = "reprises"
    system: str = ""
    budget: Budget | None = None  # paid runs: estimate before each call, stop before excess

    def __post_init__(self) -> None:
        if self.cascade_mode not in CASCADE_MODES:
            raise ValueError(f"cascade_mode must be one of {CASCADE_MODES}")
        if not self.chain:
            raise ValueError("empty model chain")
        self.system = self.system or system_prompt()

    async def _log(
        self,
        result: GenerationResult,
        spec: ModelSpec,
        role: str,
        label: str,
        response: LLMResponse | None,
        outcome: str,
        report: Report | None = None,
        reason: str = "",
    ) -> None:
        usage = response.usage if response else Usage()
        errors = report.errors if report else []
        record = CallRecord(
            lesson=result.lesson,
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
            fixes=len(report.fixes) if report else 0,
            errors=len(errors),
            error_types=",".join(sorted({e.type for e in errors})),
            error_messages=error_messages(errors),
            escalation_reason=reason,
        )
        result.records.append(record)
        types = sorted({e.type for e in errors})
        attempt = Attempt(spec.name, label, outcome, record.fixes, record.errors, types)
        result.attempts.append(attempt)
        await self.journal.add(record)

    async def _draft(
        self,
        llm: LimitedLLM,
        spec: ModelSpec,
        messages: list[LLMMessage],
        first: bool,
        extra: str = "",
    ) -> tuple[LLMResponse, float]:
        """Stream one answer; the delay before the first complete step when `first`."""
        start = time.monotonic()
        splitter = StreamSplitter() if first else None
        first_step = 0.0
        final: LLMResponse | None = None
        # L1: the base system prompt (cached), then the lesson's own lines (its domains)
        request = replace(request_for(spec, self.system, messages), system_extra=extra)
        if spec is not self.chain[0]:  # G1: an escalation does not write the cache (no re-read)
            request = replace(request, cache_system=False)
        if self.budget is not None:
            self.budget.check(spec, request)  # raises BudgetExceeded
        async for item in llm.stream(request):
            if isinstance(item, LLMResponse):
                final = item
            elif splitter is not None and not first_step:
                if any(kind == "step" for kind, _ in splitter.feed(item)):
                    first_step = time.monotonic() - start
        assert final is not None, "a stream ends with its final response"
        if self.budget is not None:
            self.budget.spend(spec, final.usage)
        return final, first_step

    async def run(self, request: LessonRequest, lesson: str = "") -> GenerationResult:
        result = GenerationResult(lesson or uuid.uuid4().hex[:12], False, None, "echec")
        start = time.monotonic()
        user = LLMMessage("user", lesson_message(request))
        extra = lesson_extra(request)  # L1: the symbols of the lesson's domains
        best: dict[str, Any] | None = None
        reason = ""
        for rank, spec in enumerate(self.chain):
            role = "scenario" if rank == 0 else "escalade"
            prefix = "" if rank == 0 else "escalade:"
            if rank:
                result.escalated = True
                result.escalation_reason = reason
            llm = self.llm_for(spec)
            messages = [user]
            raw: dict[str, Any] | None = None
            report: Report | None = None
            last_model = rank == len(self.chain) - 1
            for n in range(self.max_repairs + 1):
                label = prefix + ("premier_jet" if n == 0 else f"reprise_{n}")
                try:
                    response, first_step = await self._draft(llm, spec, messages, n == 0, extra)
                except ProviderError as err:
                    await self._log(result, spec, role, label, None, "erreur", reason=str(err))
                    reason = f"{spec.name}: erreur du fournisseur ({type(err).__name__})"
                    break
                if n == 0 and rank == 0:
                    result.first_step_s = round(first_step, 3)
                try:
                    answer = extract_json(response.text)
                except ExtractError as err:
                    await self._log(result, spec, role, label, response, "illisible")
                    reason = f"{spec.name}: réponse illisible ({err})"
                    messages = [*messages, LLMMessage("assistant", response.text)]
                    messages.append(LLMMessage("user", unreadable_message(str(err))))
                    continue
                raw = answer if raw is None else merge(raw, answer)
                report = validate_scenario(raw)
                outcome = "valide" if report.ok else "invalide"
                await self._log(result, spec, role, label, response, outcome, report)
                if n:
                    result.repairs += 1
                if report.ok:
                    result.ok, result.status, result.model = True, "valide", spec.name
                    result.scenario, result.minutes = raw, minutes_of(report)
                    result.valid_first_draft = n == 0 and rank == 0
                    result.total_s = round(time.monotonic() - start, 3)
                    return result
                best, result.model = raw, spec.name
                result.report_errors = [e.to_dict() for e in report.errors]
                types = ",".join(sorted({e.type for e in report.errors}))
                reason = (
                    f"{spec.name}: invalide après {n} reprise(s), "
                    f"{len(report.errors)} erreur(s) ({types})"
                )
                if n == self.max_repairs:
                    break
                if self.cascade_mode == "premiere_erreur" and not last_model:
                    break
                corrected = fixed_raw(report, raw)
                steps, header_bad = failing_steps(report.errors, corrected)
                messages = [
                    user,
                    LLMMessage("assistant", compact(corrected)),
                    LLMMessage("user", repair_message(report.errors, steps, header_bad)),
                ]
            if self.cascade_mode == "non":
                break
        # every model failed: keep what can be kept
        if best is not None:
            kept, removed, stopped, minutes = salvage(best)
            if kept is not None and kept.get("steps"):
                result.scenario, result.status, result.minutes = kept, "partiel", minutes
                result.removed_steps, result.stopped_after = removed, stopped
        if not result.escalation_reason and result.escalated:
            result.escalation_reason = reason
        result.total_s = round(time.monotonic() - start, 3)
        return result
