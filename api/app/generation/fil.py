"""Lesson « au fil » (S08k): only what the student sees is written, step by step, knowing what
the student did.

- `start`: one call writes the header (whole plan) and step 1 only (streamed: `header`, `step`).
- `next_step(after, events)`: the step after `after`, written by a new call that gets, after the
  cached start of the conversation (system prompt, statement, header and steps already written,
  compact), what the student did (`Event`: answer right or wrong, « Je ne sais pas », hints,
  solution shown or not, question asked). Asked as soon as `after` starts playing (one step
  ahead); for a question step it is written as if the answer were right. Called again once the
  student answered: when the answer changes the game (`matters`: any wrong answer (Q4),
  « Je ne sais pas », a question asked, the mode changed) the prepared step is **thrown away
  and written again** with that context; otherwise the same step comes back. Q5, R45: after a
  wrong answer or « Je ne sais pas » at a question, the prepared step is kept and only a short
  take-up is written at its head.
  A step is committed (it joins the conversation) when the next one is asked after it.
- `ask(after, text, events)`: the student's question during a pause: a short **mini-step**
  inserted after `after` in the plan (`q1`, `q2`…), then the lesson goes on (R45: the step
  prepared after `after` is kept and played after the mini-step; a question on another subject
  throws it away as before: the next one is asked after the mini-step).
- Modes: `interactif` (stops and questions) and `expose` (no stop: the remaining steps of the
  plan become `explain`; back to `interactif` gives them their kind back). Applies to the next
  step written.
- A step answer is `{"step": …}` or `{"plan": […], "step": …}` (the plan changed: steps already
  written unchanged). Each step: validator, up to `max_repairs` repairs, then the fallback model
  (`ROLE_ESCALADE`) for this step only. Forced format (`ModelSpec.forced`): the call carries
  the JSON schema of an answer (`forced.answer_schema`).
- Every call is in the journal (`llm_calls`) with its step id; `discarded` counts the prepared
  steps thrown away.
"""

import asyncio
import contextlib
import copy
import json
import logging
import math
import re
import time
import uuid
from collections.abc import AsyncIterator, Callable
from dataclasses import dataclass, field, replace
from typing import Any, Literal

from app.config import get_settings
from app.generation import (
    anime,
    calculs,
    controls,
    demandes,
    ecrit_oral,
    forme,
    mistakes,
    montrer,
    nommes,
    ordre,
    pedagogie,
    propres,
    rappels,
    structure,
    tolerance,
    tournures,
)
from app.generation.departs import StartRecord, Starts
from app.generation.extract import ExtractError, StreamSplitter, extract_json_fixed
from app.generation.flux import BeatStream, Flux, with_sent_beats
from app.generation.forced import answer_schema, decode
from app.generation.journal import (
    CallRecord,
    Journal,
    MemoryJournal,
    error_messages,
    unknown_count,
)
from app.generation.known import skipped, useful
from app.generation.loop import LLMFor, _llm_for_real, compact
from app.generation.plan_fit import MOCK_MAX, MOCK_MIN, clip_raw_plan, fit_mock, fit_plan
from app.generation.prompts import (
    BLOCK_ACTIONS,
    FIL_PAGE_NOTE,
    REST_TAG,
    LessonRequest,
    figure_error,
    fil_ask_message,
    fil_block_message,
    fil_header_fix_message,
    fil_header_repair_message,
    fil_next_message,
    fil_other_message,
    fil_part_repair_message,
    fil_plan_notion_message,
    fil_repair_message,
    fil_start_message,
    is_mini,
    lesson_domains,
    lesson_extra,
    level_header,
    plan_count,
    plan_need,
    reprise_message,
    short_step_error,
    situation_error,
    system_prompt,
)
from app.generation.questions import (
    question_error,
    shorter_ask,
    stops_error,
    with_declared_genre,
    with_genre,
    with_questions,
    with_stops,
)
from app.generation.zones import board_elements, zone_anchor
from app.providers.errors import ProviderError, ProviderHTTPError, ProviderTimeoutError
from app.providers.limits import Priority, call_context
from app.providers.llm import LimitedLLM, LLMMessage, LLMResponse, request_for, rough_tokens
from app.providers.registry import ModelSpec, Usage, cost
from app.scenario import redraw as figure_redraw
from app.scenario.check import ScenarioInvalid, mended_header, validate_header
from app.scenario.drop import Kept, keep_without, leave_out, with_first_beat, without_ghosts
from app.scenario.greeting import strip_greeting
from app.scenario.layout import is_annex, on_pages
from app.scenario.letters import board_letters, letters_error, unnamed_letters
from app.scenario.models import Beat, Header, PlanItem, Section, Step
from app.scenario.prepare import preparation_problems
from app.scenario.report import Fix, Problem
from app.scenario.titres import unprefixed
from app.scenario.validate import validate_step

log = logging.getLogger(__name__)

FilMode = Literal["interactif", "expose"]
# S13: "intervention": what the student said during the lesson and the tutor's spoken answer
# (told to the next step; it does not throw the prepared step away by itself)
EventKind = Literal["reponse", "ne_sais_pas", "indice", "solution", "question", "intervention"]
MINI_DUR = 20.0  # plan duration of a mini-step (s)
# S08o: output cap of one call (thinking included), below the model's own `max_tokens`: a
# step answer is far shorter, and a long escalation costs and waits less
STEP_MAX_TOKENS = 8000
START_MAX_TOKENS = 12000  # header (whole plan) + step 1
REPRISE_MAX_TOKENS = 2000  # Q5: the take-up alone (1 or 2 beats)
# Q4, Q5: problems let through (signalled) at the last attempt, never a refusal there
LET_THROUGH = ("one_op", "strike", "choice_given")
FIRST_WAIT_S = 90.0  # C4: a /suite asked while step 1 is still written waits this long for it


def _json_fixes(step: str, repaired: list[str]) -> list[Fix]:
    """The JSON repairs of an answer as fixes (S08o): logged, never sent back to the model."""
    return [Fix(step, "", f"JSON: {what}") for what in repaired]


PLACED = ("label moved", "overlaps: unknown element")  # M4: what the code placed or left out


def _log_placed(session_id: str, step: str, fixes: list) -> None:
    """M4: each label moved by the code, each unknown id left out of `overlaps`, in the log."""
    for fix in fixes:
        if fix.msg.startswith(PLACED):
            log.info("lesson %s step %s: %s [%s]: %s", session_id, step, fix.step, fix.id, fix.msg)


def _dump(model: Any) -> dict[str, Any]:
    return model.model_dump(mode="json", exclude_unset=True, by_alias=True)


@dataclass(frozen=True)
class Event:
    """What the student did at a step (sent by the player)."""

    step: str
    kind: EventKind
    text: str = ""  # the answer or the question (data, never an instruction)
    correct: bool | None = None  # an answer: right or wrong (None: not judged)
    # S12: the verdict of an answer (juste, presque, faux, hors_sujet), told to the next step
    verdict: str | None = None
    reply: str = ""  # S13: an intervention: what the tutor answered


def wrong(e: Event) -> bool:
    """An answer judged wrong (or almost right: not yet acquired)."""
    if e.kind != "reponse":
        return False
    return e.correct is False or (e.correct is None and e.verdict in ("faux", "presque"))


def matters(events: list[Event]) -> tuple[str, ...]:
    """The events that change the game for the next step: « Je ne sais pas », a question asked,
    Q4 (DECISIONS 12/12 22 h, point 4): **any wrong answer, even corrected afterwards** (at the
    1st hint): the next step names the gap and takes it up. A prepared step written without
    them is thrown away."""
    out: list[str] = []
    for e in events:
        if e.kind in ("ne_sais_pas", "question"):
            out.append(f"{e.step}:{e.kind}:{e.text}")
        elif wrong(e):
            out.append(f"{e.step}:faux:{e.text}")
    return tuple(out)


class FilError(Exception):
    """A step could not be written (after the repairs and the fallback model)."""


class StreamCut(ProviderError):
    """R37: the stream of a step broke after its first chunk (connection reset, stall): the
    limiter never retries then (text already given). `response`: the partial answer, with the
    tokens spent (counted in the journal); `error`: the provider error."""

    def __init__(self, error: ProviderError, response: LLMResponse) -> None:
        super().__init__(f"coupure en plein flux ({len(response.text)} caractères reçus) : {error}")
        self.error = error
        self.response = response

    @property
    def retryable(self) -> bool:
        """A cut of the network or a stall (never a refusal, never a 4xx)."""
        err = self.error
        return isinstance(err, ProviderTimeoutError) or (
            isinstance(err, ProviderHTTPError) and err.retryable
        )


def cut_usage(request: Any, error: ProviderError, text: str) -> Usage:
    """R37: the tokens of a cut stream: the adapter's count when it has one (Anthropic: the
    input of the first event), else an estimate (the whole request read, the text received)."""
    known = getattr(error, "usage", None)
    if isinstance(known, Usage):
        return known
    try:
        read = request.full_system + "".join(m.content for m in request.messages)
    except AttributeError:
        read = ""
    return Usage(input_tokens=rough_tokens(read) if read else 0, output_tokens=rough_tokens(text))


class FilRequestError(ValueError):
    """The player asked for something impossible (unknown step, lesson not started…)."""


@dataclass
class Written:
    """A step written for `after`, not committed yet (it may still be thrown away)."""

    signature: tuple
    task: asyncio.Task  # -> (Step, list[PlanItem] | None, LLMMessage user, str assistant)
    rev: int = 0  # R2: the plan revision it was written for (`FilSession.plan_rev`)
    flux: Flux | None = None  # F1: its beats sent as they are written (None: whole only)
    # Q5: a step taken up after a wrong answer: the step prepared before it (never thrown
    # away, the take-up is added at its head) and whether a later take-up replaced this one
    base: asyncio.Task | None = None
    superseded: bool = False


@dataclass
class FilSession:
    request: LessonRequest
    mode: FilMode = "interactif"
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:12])
    header: Header | None = None
    steps: list[Step] = field(default_factory=list)  # committed, in order
    turns: list[LLMMessage] = field(default_factory=list)  # the conversation so far
    events: list[Event] = field(default_factory=list)
    written: dict[str, Written] = field(default_factory=dict)  # after -> the step written
    kinds: dict[str, str] = field(default_factory=dict)  # plan kinds written by the model
    discarded: int = 0
    minis: int = 0
    last_used: float = field(default_factory=time.monotonic)
    source: dict = field(default_factory=dict)  # S09: the document read (title, thumbnail)
    video_minutes: int = 0  # S10: minutes of the student's time counted for a video read
    refused: bool = False  # S13k: the request asked for forbidden content (nothing written)
    # L1: the symbol domains of the lesson (their detailed list follows the cached base)
    domains: tuple[str, ...] | None = None
    sensitive: bool = False  # S13k: a sensitive subject: the sobriety instruction is in the tone
    exchanges: int = 0  # S12: answers judged and raised hands (ECHANGES_MAX)
    # S13: each intervention: form chosen, next step kept or not, latency, cost (comparer)
    interventions: list[dict] = field(default_factory=list)
    # R19: the direct orders carried out by the browser without the model (`/cout`)
    orders: list[dict] = field(default_factory=list)
    # Q1: one trace per oral intervention (sent by the browser at its end), in order
    traces: list[dict] = field(default_factory=list)
    # O1: the answers to the questions of the steps and their verdicts (the decision sees them)
    answers: list[dict] = field(default_factory=list)
    # S13y: every intervention call started (cap of its own), those cancelled (aborted by the
    # browser, or prepared then thrown away: never counted in `exchanges`), and the run of
    # cancelled calls since the last answer asked for good
    intervention_calls: int = 0
    cancelled: int = 0
    cancelled_run: int = 0
    # S13b: the approaches already taken by « Explique-moi autrement », by step
    approaches: dict[str, list[str]] = field(default_factory=dict)
    origin: dict[str, str] = field(default_factory=dict)  # a mini-step or a rest: its step
    openings: list[str] = field(default_factory=list)  # I2: first sentences of the answers
    # S13zb: the « Au programme » lists of the board (the player's `g_prog`, then one per
    # change of plan) with the plan ids of their items, and the beat that strikes the useless
    # lines and writes the new ones, put at the start of the step `before`
    programme: list[tuple[str, list[str]]] = field(default_factory=list)
    replan: dict | None = None
    # R2: each change of plan asked by the student bumps `plan_rev`; `replanned` keeps the
    # plan he chose (board title, remaining titles), told to the model for every next step and
    # never changed by a plan the model sends back
    plan_rev: int = 0
    replanned: dict | None = None
    # R4 (night test, point 39): another notion taken: the steps of its programme are numbered
    # from 1 on the board (« 1. L'idée du boosting »), whatever the model wrote
    numbering: dict[str, int] = field(default_factory=dict)
    # R6: a step cut in the same notion (« j'ai compris, passe »): its id, the last beat
    # said and the elements never drawn, told to the model writing the step after it
    skipped: tuple[str, int, list[str]] | None = None
    stt_seconds: float = 0.0  # S12: speech sent to the microphone fallback
    stt_cost_usd: float = 0.0
    stt_calls: int = 0  # R1: recordings sent, failed ones included (TRANSCRIPTIONS_MAX)
    # STT1: recognition in a stream: tokens given to the browser, utterances streamed (each
    # {"fournisseur", "secondes", "final_ms", "par_fournisseur"}), the last ones only
    flux_tickets: int = 0
    flux: list[dict] = field(default_factory=list)
    owner: str | None = None  # C1 (review M1): its account (`owner_key`); None: open (dev)
    # R8 (point 6): the first step of each notion taken during the lesson: an explanation
    openers: set[str] = field(default_factory=set)
    plan_fit: str = ""  # R8 (point 55): what the code did to a plan of the wrong length
    # R8 (point 57): what the student said he already knows (« les arbres »), told to the
    # model writing the next steps
    known: list[str] = field(default_factory=list)
    # R10 (feedback 68): a board of « Mon examen »: the notions of its page and this board's
    exam_notions: list[str] = field(default_factory=list)
    exam_rank: int | None = None
    # R8 (point 4): the start's times (from the click, from the generation, browser delay)
    start_times: dict = field(default_factory=dict)
    # C5: each call of the start, its times (s from its sending): first byte, header read,
    # step 1 read, end; the fixes the code made to the header
    start_calls: list[dict] = field(default_factory=list)
    header_fixes: list[str] = field(default_factory=list)
    level_asked: bool = False  # Q11: the header refused once for a missing `niveau`
    # Q12: a plan of a notion without its stops (« Je participe ») refused once, then the
    # code puts them (`questions.with_stops`)
    stops_asked: bool = False
    order_asked: bool = False  # R43: the header refused once for a plan out of order
    niveau_source: str = ""  # Q9: eleve, enonce, modele, devine or defaut (rappels.leveled)
    # F2: when step 1 was ready (s from the start call's sending)
    start_s: float | None = None
    # C3: the latest turn of the student (`turnEpoch`, allocated by the browser): an answer to an
    # older turn changes nothing; and the elements the student erased that the step prepared
    # next used (`absents` of /suite): it is written again without them
    turn: int = 0
    absent: list[str] = field(default_factory=list)
    # C4: the rest of a notion's pages, read after the start (`rest_ready` set once read or
    # failed; None: nothing comes), given once to the next step written (`rest_given` once that
    # step joined the conversation); step 1 sent in two (its first beat alone, `first_beat`),
    # `first_done` set when the start is over (a /suite asked meanwhile waits for it); the clock
    # of the start (`clock`, StartClock: a stage seen by the browser is marked on it too)
    rest_ready: asyncio.Event | None = None
    rest_text: str = ""
    rest_given: bool = False
    first_beat: dict | None = None
    first_done: asyncio.Event | None = None
    clock: Any = None
    # R16 (feedback 88): the tutor's last answer to an intervention, the clarifying question
    # pending and the student's turns (`referent.py`)
    referent: dict = field(default_factory=dict)
    # R18 (DECISIONS 10/12 23 h 15): a mini-step written on the annex page still open when it
    # was asked: mini-step -> the first step of that page (the layout writes it there)
    pages: dict[str, str] = field(default_factory=dict)
    # A2: the first step of an answer zone -> the element of the notebook it explains (the
    # zone is written level with it, right of the notebook; `zones.zone_anchor`)
    anchors: dict[str, str] = field(default_factory=dict)
    # F1: the browser's report of the lesson's fluidity (waits of the player, freezes)
    fluidity: dict = field(default_factory=dict)
    # X1: the practice exercises asked at the end of the board, in order: each {"label",
    # "ids" (statement, method, calculation, « À retenir »), "title" (its section)}
    practice: list[dict] = field(default_factory=list)
    # Q7: the plan of a notion by ROLE_PLAN_NOTION: model, its times, the wait it added to the
    # header, whether it was used and why not (`/cout` → `plan_notion`); {} when not asked
    plan_notion: dict = field(default_factory=dict)

    def find_step(self, step_id: str) -> Step | None:
        """S12: a step committed, or written in advance (the student may answer before the
        player asked for the step after it)."""
        for s in self.steps:
            if s.id == step_id:
                return s
        for w in self.written.values():
            if w.task.done() and not w.task.cancelled() and not w.task.exception():
                step = w.task.result()[0]
                if step.id == step_id:
                    return step
        return None

    def ids(self) -> list[str]:
        return [s.id for s in self.steps]

    def plan_after(self, after: str) -> PlanItem | None:
        assert self.header is not None
        ids = [p.id for p in self.header.plan]
        i = ids.index(after) if after in ids else -1
        return self.header.plan[i + 1] if 0 <= i < len(ids) - 1 else None

    @property
    def mock(self) -> bool:
        """E2 (feedback 64): the mock exam of the page « Mon examen »: questions only."""
        return getattr(self.request, "exam", "") == "blanc"

    def set_mode(self, mode: FilMode) -> None:
        """`expose`: the remaining steps become `explain`; `interactif`: their kind back. E2:
        the mock exam always asks (a question on every step, whatever the mode)."""
        if self.mock:
            mode = "interactif"
        self.mode = mode
        if self.header is None:
            return
        done = set(self.ids())
        plan = []
        for p in self.header.plan:
            kind = p.kind
            if p.id not in done:
                kind = "explain" if mode == "expose" else self.kinds.get(p.id, p.kind)
            plan.append(p.model_copy(update={"kind": kind}))
        if mode == "interactif":  # R7: a question on every step but the intro, « À retenir »
            plan = with_questions(
                plan,
                done,
                self.openers,
                every=self.mock,
                example_first=self.header.mode == "notion",
            )
            if self.header.mode == "notion" and not self.mock:  # Q12: the last resort
                plan, forced = with_stops(plan, done, self.openers)
                if forced:
                    log.warning(
                        "lesson %s: plan: question(s) mise(s) par le code (notion, une toutes"
                        " les 2 étapes) : %s",
                        self.id,
                        ", ".join(forced),
                    )
        self.header = self.header.model_copy(update={"plan": plan})


@dataclass
class FilGenerator:
    spec: ModelSpec
    fallback: ModelSpec | None = None
    llm_for: LLMFor = _llm_for_real
    journal: Journal = field(default_factory=MemoryJournal)
    max_repairs: int = 2
    # G1: repairs of the fallback model (the escalation), after its first answer: it costs as
    # much as dozens of calls of the main model
    fallback_repairs: int = 1
    system: str = ""
    # S11d: the tone of the tutor, sent after the common system prompt (own cache point); it
    # may change during the lesson: the next step written takes it
    tone: str = ""
    priority: Priority = Priority.LESSON
    records: list[CallRecord] = field(default_factory=list)
    background: set[asyncio.Task] = field(default_factory=set)
    # S11g2: each beat of step 1 read in the stream and valid on its own (its `say`), before
    # the step is complete: its voice is asked at once (step 1 starts sooner)
    on_beat: Callable[[str], None] | None = None
    # D2: the model that draws again a figure too damaged by the last resort (ROLE_FIGURE,
    # Haiku; None: the figure goes whole, « sans dessin », as in R11)
    redraw_spec: ModelSpec | None = None
    # F1: a beat of any step validated in the stream (the step made of the beats so far, its
    # JSON): its voice is asked at once (the route sets it)
    on_temps: Callable[[FilSession, dict], None] | None = None
    # R26: the exact time lost by a start refused, when step 1 is ready (/admin); None: kept
    # nowhere but in `/cout` → `depart`
    starts: Starts | None = None
    # Q7 (DECISIONS 13/12 19 h 15): the header and plan of a notion written by this model
    # (ROLE_PLAN_NOTION) in parallel with the start, waited for at most `plan_wait_s` from the
    # start's sending; None: the plan of the start (as before)
    plan_spec: ModelSpec | None = None
    plan_wait_s: float = 10.0

    def _beat(self, raw: Any) -> None:
        if self.on_beat is None:
            return
        try:
            beat = Beat.model_validate(raw)
        except ValueError:
            return  # checked with its step; said then
        # R15: the greeting of step 1 is removed by the check: its voice is asked without it
        said = strip_greeting(beat.say)
        if said.strip():
            self.on_beat(said)

    def __post_init__(self) -> None:
        self.system = self.system or system_prompt()

    # --- journal ----------------------------------------------------------------------------

    async def _start_ready(self, session: FilSession, t0: float) -> None:
        """F2: step 1 ready (`start_s`). R26: a start refused gives its exact time lost to
        `starts` (the database of /admin); never raises (the lesson goes on)."""
        session.start_s = round(time.monotonic() - t0, 3)
        if self.starts is None:
            return
        depart = start_refusals(self.records, session)
        if not depart["refuse"]:
            return
        try:
            await self.starts.add(
                StartRecord(
                    lesson=session.id,
                    owner=session.owner,
                    refused=depart["refus"],
                    lost_s=float(depart["temps_perdu_s"] or 0.0),
                    ready_s=float(session.start_s),
                )
            )
        except Exception:  # noqa: BLE001
            log.exception("start delays: not kept for %s", session.id)

    async def _log(
        self,
        session: FilSession,
        spec: ModelSpec,
        label: str,
        step: str,
        response: LLMResponse | None,
        outcome: str,
        errors: list[Problem] = (),
        fixes: int = 0,
        reason: str = "",
        dropped: list[str] = (),
        role: str = "",
    ) -> None:
        usage = response.usage if response else Usage()
        record = CallRecord(
            lesson=session.id,
            role=role or ("scenario" if spec is self.spec else "escalade"),
            model=spec.name,
            model_id=spec.id,
            attempt=label,
            step=step,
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
            dropped=list(dropped),
        )
        self.records.append(record)
        await self.journal.add(record)

    def _request(
        self,
        spec: ModelSpec,
        messages: list[LLMMessage],
        forced: bool = True,
        cap: int = STEP_MAX_TOKENS,
        session: FilSession | None = None,
    ):
        """The request; with the forced format of the model (not for the start: the header is
        not in the forced schema, the validator checks it); `max_tokens` at most `cap`."""
        req = request_for(spec, self.system, messages)
        extra = self.tone
        if session is not None:
            if session.domains is None:  # L1: chosen once, at the start (same bytes afterwards)
                title = str(session.source.get("title", ""))
                session.domains = lesson_domains(session.request, title)
            extra = lesson_extra(session.request, tone=self.tone, domains=session.domains)
        req = replace(req, max_tokens=min(req.max_tokens, cap), system_extra=extra)
        if self.fallback is not None and spec is self.fallback and spec is not self.spec:
            # G1: an escalation is rare (the cache, 5 min, would not be read again): writing
            # the prompt in the cache costs 25 % more than reading it plainly
            req = replace(req, cache_system=False)
        if spec.forced and forced:
            req = replace(req, schema=answer_schema())
        return req

    # --- one step: validation, repairs, fallback model ---------------------------------------

    @staticmethod
    def _parse(text: str, forced: bool) -> tuple[Any, list[dict] | None, list[str]]:
        """(step, plan, JSON repairs): an almost valid JSON is repaired by the code (S08o)."""
        answer, repaired = extract_json_fixed(text)
        if forced:
            answer = decode(answer)
        if isinstance(answer, dict) and isinstance(answer.get("steps"), list) and answer["steps"]:
            return answer["steps"][0], answer.get("plan"), repaired
        if isinstance(answer, dict) and "step" in answer:
            return answer["step"], answer.get("plan"), repaired
        if isinstance(answer, dict) and "beats" in answer:
            return answer, None, repaired
        raise ExtractError("no step in the answer")

    @classmethod
    def _parse_part(cls, text: str, base: dict) -> tuple[Any, list[dict] | None, list[str]]:
        """C5: the answer to a repair of some beats (`{"beats": {"2": {...}}}`) and/or of the
        question (`{"question": {...}}`), put back into `base`; a whole step is read as such."""
        answer, repaired = extract_json_fixed(text)
        beats = answer.get("beats")
        question = answer.get("question")
        whole = "step" in answer or "steps" in answer or isinstance(beats, list) or "id" in answer
        if whole or not (isinstance(beats, dict) or isinstance(question, dict)):
            return cls._parse(text, False)
        step = copy.deepcopy(base)
        for key, beat in (beats or {}).items():
            index = int(key) if str(key).isdigit() else -1
            if not 0 <= index < len(step.get("beats") or []):
                raise ExtractError(f"no beat {key!r} in the step")
            step["beats"][index] = beat
        if isinstance(question, dict):
            step["question"] = question
        return step, answer.get("plan"), repaired

    @staticmethod
    def _named(session: FilSession, expect: str, step: Step) -> tuple[Step, list[str]]:
        """R13 (point 81): the question of `step` without the names of points, lines or figures
        that no element of the board writes (taken out by the code after a noun: « la sécante
        AB » → « la sécante »); the names the code could not take out (a short repair)."""
        assert step.question is not None
        board = board_letters([*session.steps, step])
        question, lines, left = unnamed_letters(step.question, board)
        for line in lines:
            log.warning("lesson %s step %s: %s", session.id, expect, line)
        if left:
            log.warning("lesson %s step %s: question names %s, not on the board", session.id,
                        expect, ", ".join(left))  # fmt: skip
        if question is not step.question:
            step = step.model_copy(update={"question": question})
        return step, left

    def _with_plan(self, session: FilSession, plan: Any, expect: str) -> tuple[Header, str]:
        """The header with the plan sent back by the model (steps written unchanged)."""
        assert session.header is not None
        if plan is None:
            return session.header, ""
        if session.replanned is not None:
            # R2 (test of 10/12, point 30): the student chose the rest of the plan; the model
            # only knows the first plan (in the conversation) and sent it back: the lesson went
            # back to the old notion. Its plan is ignored, never an error (no repair call).
            return session.header, ""
        try:
            items = [PlanItem.model_validate(p) for p in plan]
        except Exception:  # noqa: BLE001
            return session.header, "unreadable plan"
        done = session.ids()
        if [p.id for p in items[: len(done)]] != done:
            return session.header, "the plan changes steps already written"
        if len(items) <= len(done) or items[len(done)].id != expect:
            return session.header, f"the plan must go on with step {expect!r}"
        # S13zb: a plan the student made shorter (replan) is the floor, never lengthened
        need = min(plan_need(session.header), plan_count(session.header.plan))
        if plan_count(items) < need:  # S08o: never shorter than the shortest plan
            return session.header, (
                f"the plan has {plan_count(items)} steps: at least {need} (mini-steps excepted)"
            )
        if session.mode == "expose":
            items = [p if p.id in done else p.model_copy(update={"kind": "explain"}) for p in items]
        else:  # R7: the kinds of the « Je participe » mode, set by the code
            items = with_questions(
                items,
                set(done),
                session.openers,
                every=session.mock,
                example_first=session.header.mode == "notion",  # Q3
            )
            if session.header.mode == "notion" and not session.mock:
                # Q12: a question every 2 steps at least: refused once, then put by the code
                err = stops_error(items, set(done), session.openers)
                if err and not session.stops_asked:
                    session.stops_asked = True
                    return session.header, err
                items, _forced = with_stops(items, set(done), session.openers)
        if session.mock and plan_count(items) > MOCK_MAX:  # E2: 3 to 5 questions
            return session.header, f"a mock exam has {MOCK_MAX} questions at most"
        return session.header.model_copy(update={"plan": items}), ""

    async def _write(self, session: FilSession, *args, **kwargs) -> tuple[Step, Header, str]:
        """R18: every step is validated with the mini-steps written on the page still open."""
        with on_pages(session.pages, session.anchors):
            return await self._write_step(session, *args, **kwargs)

    async def _write_step(
        self,
        session: FilSession,
        messages: list[LLMMessage],
        expect: str,
        label: str,
        first: tuple[Any, list | None, Any] | None = None,
        first_repaired: list[str] = (),
        first_spec: ModelSpec | None = None,
        check: Callable[[Step], str] | None = None,
        partial: bool = False,
        first_beat: dict | None = None,
        flux: Flux | None = None,
    ) -> tuple[Step, Header, str]:
        """The step `expect` (validated), the header to use with it, the answer text.
        `first`: an answer already read (start: from the stream), `first_repaired`: the JSON
        repairs it needed (S08o). `partial` (C5, the start): gestures toward an absent element
        left out. A repair asks for the faulty beats (or the question) only, for every step
        (C5 at the start, D3 everywhere). `first_beat`
        (R11): the first beat already sent alone: every answer starts with it, word for word."""
        last_errors: list[Problem] = []
        first_errors: list[Problem] = []  # errors of the answer already in `messages` (start)
        cut_retried = False  # R37: a stream cut is written again once per step
        for spec in [self.spec, self.fallback] if self.fallback else [self.spec]:
            if spec is None:
                continue
            llm: LimitedLLM = self.llm_for(spec)
            convo = list(messages)
            reads_first = first is not None and spec is self.spec
            if convo and convo[-1].role == "assistant" and not spec.prefill and not reads_first:
                # S08m: the escalation of the start step would end with the start answer
                # (a prefill, HTTP 400 on the 5.5 models): the errors close the conversation
                errors = first_errors or last_errors
                convo.append(LLMMessage("user", fil_repair_message(errors, expect)))
            repairs = self.max_repairs if spec is self.spec else self.fallback_repairs
            last_raw: dict | None = None  # C5: the step the faulty parts are put back into
            unreadable = ""  # Q3: the last JSON error (the same twice: written again)
            reasked = False  # R45: a first answer unreadable is asked again once, as it was
            asked: tuple[list[int], bool] | None = None  # C5: the parts asked for
            for attempt in range(repairs + 1):
                name = label if attempt == 0 else f"{expect}:reprise_{attempt}"
                if asked is not None:
                    name += "_partielle"
                if spec is not self.spec and attempt == 0:
                    name = f"{expect}:escalade"
                response = None
                repaired: list[str] = []
                if first is not None and spec is self.spec and attempt == 0:
                    raw, plan, response = first
                    repaired = list(first_repaired)
                    text = response.text if response else compact({"step": raw})
                else:
                    try:
                        request = self._request(spec, convo, forced=asked is None, session=session)
                        if flux is not None and attempt == 0 and self._streams(spec, flux):
                            # F1: each beat sent as soon as it is valid (the first answer only)
                            try:
                                response = await self._streamed(llm, request, session, expect, flux)
                            except StreamCut as cut:
                                if cut_retried or not self._cut_unseen(cut, flux, first_beat):
                                    raise
                                # R37: cut while nothing was shown nor said: once per step,
                                # the same model, from scratch (the partial text thrown away)
                                cut_retried = True
                                await self._log(
                                    session,
                                    spec,
                                    name,
                                    expect,
                                    cut.response,
                                    "coupure",
                                    reason=str(cut),
                                )
                                log.warning(
                                    "lesson %s step %s: %s; written again", session.id, expect, cut
                                )
                                flux.broken = False
                                response = await self._streamed(llm, request, session, expect, flux)
                        else:
                            response = await llm.complete(request)
                    except ProviderError as err:
                        # R37: a cut stream's tokens are counted (the beats played: as before,
                        # the escalation keeps them, or the step fails)
                        spent = err.response if isinstance(err, StreamCut) else None
                        await self._log(
                            session, spec, name, expect, spent, "erreur", reason=str(err)
                        )
                        break
                    text = response.text
                    try:
                        if asked is not None and last_raw is not None:
                            raw, plan, repaired = self._parse_part(text, last_raw)
                        else:
                            raw, plan, repaired = self._parse(text, spec.forced)
                    except (ExtractError, ValueError) as err:
                        why = err if text.strip() else "empty answer"  # S08p
                        # Q3: where it breaks, shown (the same char twice in the bench of 12/12)
                        last_errors = [
                            Problem(
                                "schema", expect, "", (), f"unreadable: {why}{json_context(text)}"
                            )
                        ]
                        await self._log(
                            session, spec, name, expect, response, "illisible", last_errors
                        )
                        asked = None
                        same, unreadable = str(why) == unreadable, str(why)
                        # R45: the first answer of the step, still unreadable after the code's
                        # repairs (`repair_json`): asked again once from the request (a mend
                        # costs as much and keeps the faulty JSON in the conversation)
                        again = not reasked and len(convo) == len(messages)
                        if (same or again) and messages and messages[-1].role == "user":
                            # Q3: unreadable twice the same way: written again from the request
                            # (the faulty answers out of the conversation), never mended again
                            reasked = reasked or again
                            convo = list(messages)
                            continue
                        convo += [
                            LLMMessage("assistant", text or "{}"),
                            LLMMessage("user", fil_repair_message(last_errors, expect)),
                        ]
                        continue
                kept_first: list[str] = []
                if first_beat is not None:  # R11: the beat sent is never written again
                    raw, kept_first = with_first_beat(raw, first_beat)
                    for line in kept_first:
                        log.info("lesson %s step %s: %s", session.id, expect, line)
                if flux is not None and flux.sent:  # F1: the beats sent, word for word
                    raw, kept_sent = with_sent_beats(raw, flux.sent)
                    for line in kept_sent:
                        log.info("lesson %s step %s: %s", session.id, expect, line)
                # S11c: the start answer may come from the fallback model (logged as such)
                who = first_spec if reads_first and attempt == 0 and first_spec else spec
                header, plan_error = self._with_plan(session, plan, expect)
                errors: list[Problem] = []
                fixed = 0  # G1: the fixes of a refused answer are logged too
                p3_lines: list[str] = []  # P3: the sentences cut as a last resort
                if plan_error:
                    errors = [Problem("schema", expect, "", (), plan_error)]
                elif not isinstance(raw, dict) or raw.get("id") != expect:
                    errors = [
                        Problem("schema", expect, "", (), f"the step must have id {expect!r}")
                    ]
                else:
                    # R42: off the event loop (the labels placed by M4 took 2 s)
                    report = await asyncio.to_thread(validate_step, raw, header, session.steps)
                    ghosts: list[str] = []
                    if partial and not report.ok:  # C5: a gesture in excess goes
                        without = without_ghosts(raw, report.errors)
                        if without is not None:
                            raw, ghosts = without
                            report = await asyncio.to_thread(
                                validate_step, raw, header, session.steps
                            )
                    report.fixes[:0] = _json_fixes(expect, repaired)
                    _log_placed(session.id, expect, report.fixes)
                    kept = None
                    if not report.ok:  # R5: a placement error never stops the lesson
                        # the whole figure goes only as a last resort, never an escalation
                        last = attempt == repairs
                        kept = await asyncio.to_thread(
                            keep_without,
                            raw,
                            header,
                            session.steps,
                            report,
                            figures=last,
                            max_elements=None if last else KEEP_AT_ONCE,
                            # T4: `duplicate`, `axes` asked to the model once, then left out
                            t4=attempt > 0 or spec is not self.spec,
                        )
                        if kept is not None and kept.gutted is not None:  # D2: drawn again
                            kept = await self._redraw(session, expect, header, kept) or kept
                        if kept is not None:
                            report = kept.report
                    lost_figure = kept is not None and bool(kept.figures)
                    short = short_step_error(report.step) if report.ok else ""
                    if report.ok and not short and check is not None and not lost_figure:
                        short = check(report.step)  # S13b: « Autrement » (beats, figure)
                    if report.ok and not short and not lost_figure:  # S13z2 (Q3: no count)
                        short = figure_error(header, session.steps, report.step)
                    # Q4: refused while a repair is left, then let through (situation) or
                    # mended by the code (the result boxed), never a failed lesson
                    strict = attempt < repairs and spec is self.spec and not session.mock
                    if report.ok and not short and not lost_figure:
                        # R36 (R35 point 5): the points named in the voice drawn in a figure;
                        # refused once (first answer), then signalled only
                        gone = nommes.missing(session.steps, report.step)
                        if gone and strict and attempt == 0:
                            short = nommes.named_error(session.steps, report.step)
                        elif gone:
                            log.warning(
                                "lesson %s step %s: signalled (named_not_drawn %s)",
                                session.id,
                                expect,
                                ",".join(gone),
                            )
                    if report.ok and not short and not lost_figure:
                        # Q5 (point 7): refused on the first answer only; at a repair, the
                        # schema missing is a signal (a 2nd refusal led to escalations)
                        short = situation_error(
                            header, session.steps, report.step, strict and attempt == 0
                        )
                        if not short and strict and attempt > 0:
                            missing = situation_error(header, session.steps, report.step, True)
                            if missing:
                                log.warning(
                                    "lesson %s step %s: signalled (%s)",
                                    session.id,
                                    expect,
                                    missing.split(":")[0],
                                )
                    # Q7: what was already played (C4, F1) is never asked again
                    played = max(
                        int(first_beat is not None), len(flux.sent) if flux is not None else 0
                    )
                    if report.ok and not short and not lost_figure and not session.mock:
                        # Q7 (point 8): one schema per explanation step of a notion, refused
                        # on the first answer only, then signalled
                        missing = pedagogie.schema_error(header, report.step)
                        if missing and strict and attempt == 0:
                            short = missing
                        elif missing:
                            log.warning(
                                "lesson %s step %s: signalled (schema_missing)",
                                session.id,
                                expect,
                            )
                    if report.ok and not lost_figure and not session.mock:
                        # M2: the variables declared in the header bound to the scene and
                        # animated by the step after it; M3: a curve traced with the time, the
                        # time animated, never backward; refused on the first answer only (with
                        # a refusal of the checks above: one repair), then signalled
                        unused = anime.error(header, session.steps, report.step)
                        # M5: clean figures (empty box, stroke linked to nothing, label
                        # repeated, figure of a notion too poor, time axis too short)
                        dirty = propres.error(header, session.steps, report.step)
                        unused = "\n".join(x for x in (unused, dirty) if x)
                        if unused and strict and attempt == 0:
                            short = f"{short}\n{unused}" if short else unused
                        elif unused:
                            for line in unused.split("\n"):
                                log.warning(
                                    "lesson %s step %s: signalled (%s)",
                                    session.id,
                                    expect,
                                    line.split(":")[0],
                                )
                    if report.ok and not short and not lost_figure and not session.mock:
                        # Q9: the last step of an exercise writes « À retenir »; refused on
                        # the first answer only, then signalled
                        missing = rappels.retenir_error(header, report.step)
                        if missing and strict and attempt == 0:
                            short = missing
                        elif missing:
                            log.warning(
                                "lesson %s step %s: signalled (retenir_missing)",
                                session.id,
                                expect,
                            )
                    if report.ok and not short and strict and attempt == 0:
                        # Q7 (point 3), Q8: what is written is said, a result said is shown;
                        # the beats at fault asked again once, then signalled only
                        off = ecrit_oral.problems(report.step, played, session.steps)
                        if off:
                            report.errors += off
                            report.ok = False
                    if report.ok and not short and not session.mock:
                        # Q10: an opening said more than twice in the lesson, asked again once
                        # (those beats or the solution only), then signalled
                        worn = tournures.problems(session.steps, report.step, played)
                        if worn and strict and attempt == 0:
                            report.errors += worn
                            report.ok = False
                        elif worn:
                            log.warning("lesson %s step %s: signalled (tournures)", session.id,
                                        expect)  # fmt: skip
                    if report.ok and not short and header.mode == "exercise" and not session.mock:
                        short = structure.result_error(
                            header.plan, session.request.statement, report.step
                        )
                        if short and not strict:
                            report, short = await self._boxed(session, header, report, short)
                    if report.ok and not short:  # Q6 (point 1): the calculations checked
                        report, short = await self._calculated(
                            session, header, report, first=attempt == 0
                        )
                    if report.ok and not short and header.mode == "exercise":
                        # Q6 (point 2): the quantities asked boxed before « À retenir »
                        short = self._unknowns(session, header, report.step, attempt == 0)
                    if report.ok and not short and session.mode == "interactif":  # R7
                        # Q4: a question of method in form, labelled so by the code
                        report.step = with_genre(with_declared_genre(header.plan, report.step))
                        # R28: a question too long cut by the code when nothing is lost
                        report.step, cut_ask = shorter_ask(report.step)
                        if cut_ask:
                            log.warning("lesson %s step %s: %s", session.id, expect, cut_ask)
                            report.fixes.append((expect, "question", cut_ask))
                        short = question_error(
                            header.plan, session.steps, report.step, every=session.mock
                        )
                        if not short and report.step.question is not None:
                            # Q5 (point 1): typical errors carried by the question (asked by
                            # the prompt, completed by the code): signalled, never refused (a
                            # refusal costs a call and delays the step)
                            if mistakes.missing_errors(report.step.question):
                                log.warning(
                                    "lesson %s step %s: signalled (question_errors)",
                                    session.id,
                                    expect,
                                )
                    if short:  # S08o: a step of the plan with fewer than 3 beats is repaired
                        kind = "question" if short.startswith("question_") else "length"
                        report.errors.append(Problem(kind, expect, "", (), short))
                        report.ok = False
                    if report.ok:  # P3: answer given, false monotony, instruction said
                        report, p3_cut = await self._controls(
                            session,
                            header,
                            report,
                            last=attempt > 0 or spec is not self.spec,
                            # F1: every beat already sent in the stream is played too
                            played=played,
                        )
                        p3_lines += p3_cut
                    if report.ok:  # Q6 (point 4): a text written twice: the 2nd left out
                        report, dup_lines = await self._deduplicated(session, header, report)
                        p3_lines += dup_lines
                    if report.ok and report.step.question is not None:
                        # R13 (point 81): never a letter that the board does not show
                        report.step, left = self._named(session, expect, report.step)
                        if left and attempt < repairs:  # the question alone is asked again
                            report.errors.append(
                                Problem("question", expect, "question", (), letters_error(left))
                            )
                            report.ok = False
                    if report.ok:  # S13o: what /scenario/preparer will do with it, the same
                        refused = await asyncio.to_thread(
                            _refused, header, [*session.steps, report.step]
                        )
                        report.errors += refused
                        report.ok = not refused
                    if report.ok:
                        # R3: a symbol used by image; Q3: the use of the board, signalled
                        objet = structure.objet_warning(  # Q4: the object of the plan
                            structure.objets(header.plan, session.steps).get(expect),
                            report.step,
                        )
                        signals = [
                            *montrer.step_warnings(report.step),
                            objet,
                            ecrit_oral.warning(report.step, played, session.steps),  # Q8
                        ]
                        for warning in [*report.warnings, *filter(None, signals)]:
                            log.warning("lesson %s step %s: %s", session.id, expect, warning)
                        # Q5 (point 6): the tolerance covers the rounding, never an error
                        report.step, tol_line = tolerance.fitted(report.step, header)
                        if tol_line:
                            log.info("lesson %s step %s: %s", session.id, expect, tol_line)
                            report.fixes.append((expect, "question", tol_line))
                        dropped = ghosts + (kept.lines() if kept is not None else []) + p3_lines
                        for line in dropped:  # R5: never a silent removal
                            log.warning("lesson %s step %s: dropped %s", session.id, expect, line)
                        await self._log(
                            session,
                            who,
                            name,
                            expect,
                            response,
                            "valide",
                            kept.reasons if kept is not None else (),
                            fixes=len(report.fixes),
                            dropped=dropped,
                        )
                        return report.step, header, text
                    errors, fixed = report.errors, len(report.fixes)
                last_errors = errors
                if reads_first and attempt == 0:
                    first_errors = errors
                await self._log(
                    session, who, name, expect, response, "invalide", errors, fixes=fixed
                )
                if isinstance(raw, dict) and raw.get("id") == expect:
                    last_raw = raw
                asked = None
                # C5, D3 (DECISIONS 11/12 02 h 15): for every step, the faulty beats (or the
                # question: R13, letters not on the board) only, before the whole step or the
                # escalation; the whole step when every part is at fault or the error is not in
                # one (its kind, its length, the plan)
                if spec is self.spec and last_raw is not None:
                    asked = faulty_parts(errors, last_raw)
                if asked is not None:  # C5: the faulty part only, the rest kept
                    message = fil_part_repair_message(errors, expect, *asked)
                else:
                    message = fil_repair_message(errors, expect)
                if first_beat is not None:  # R11: what is played is never written again
                    message += "\n\n" + FIL_FIRST_KEPT
                if flux is not None and flux.sent:  # F1: the beats sent stay as they are
                    message += "\n\n" + sent_kept(len(flux.sent))
                convo += [LLMMessage("assistant", text), LLMMessage("user", message)]
        first = str(last_errors[0])[:200] if last_errors else ""  # S13zb: the reason, told
        raise FilError(
            f"step {expect}: refused after the repairs ({len(last_errors)} error(s): {first})"
        )

    # --- F1: every step beat by beat -------------------------------------------------------

    @staticmethod
    def _cut_unseen(cut: StreamCut, flux: Flux, first_beat: dict | None) -> bool:
        """R37: a cut stream may be written again from scratch when it is a network cut or a
        stall and nothing of the step was shown nor said (no beat published, no first beat
        sent alone)."""
        return cut.retryable and not flux.sent and first_beat is None

    def _streams(self, spec: ModelSpec, flux: Flux) -> bool:
        """F1: the first answer of this step is read in the stream (TEMPS_EN_FLUX)."""
        return spec is self.spec and not flux.sent and get_settings().temps_en_flux

    async def _streamed(
        self, llm: LimitedLLM, request: Any, session: FilSession, expect: str, flux: Flux
    ) -> LLMResponse:
        """F1: the answer read in the stream; each beat that closes is validated with those
        before it as a step of its own and published (the board and the voice start on it).
        The first beat refused stops the publishing: the whole step follows anyway."""
        t0 = time.monotonic()
        splitter = BeatStream()
        final: LLMResponse | None = None
        received: list[str] = []
        stream = aiter(llm.stream(request))
        while True:
            try:
                item = await anext(stream)
            except StopAsyncIteration:
                break
            except ProviderError as err:
                if not received:  # before the first chunk: the limiter already retried
                    raise
                # R37: cut after the first chunk: the partial answer and its tokens, told
                text = "".join(received)
                spent = cut_usage(request, err, text)
                elapsed = time.monotonic() - t0
                partial = LLMResponse(text, self.spec.id, spent, 0.0, elapsed, "coupure")
                raise StreamCut(err, partial) from err
            if isinstance(item, LLMResponse):
                final = item
                continue
            received.append(item)
            for beat in splitter.feed(item):
                if flux.broken:
                    continue
                if beat is not None and self.spec.forced:
                    beat = _decoded_beat(beat)
                step = None if beat is None else await self._partial(session, expect, beat, flux)
                if step is None:
                    flux.broken = True
                    continue
                flux.publish(beat, step, time.monotonic() - t0)
                if self.on_temps is not None:
                    try:
                        self.on_temps(session, _dump(step))
                    except Exception:  # noqa: BLE001 - the voice never stops the writing
                        log.exception("lesson %s step %s: voice of a beat", session.id, expect)
        if final is None:
            raise ProviderError(f"{self.spec.name}: stream ended without its answer")
        return final

    async def _partial(
        self, session: FilSession, expect: str, beat: dict, flux: Flux
    ) -> Step | None:
        """F1: the beats sent so far and `beat`, checked as a step of their own like the first
        beat of C4 (validator, then the preparation); the step published (shaped by the step's
        own changes: a beat of the code before it, its number), None when refused."""
        header = session.header
        if header is None:
            return None
        item = next((p for p in header.plan if p.id == expect), None)
        kind = "explain" if item is None or item.kind == "question" else item.kind
        raw = {"id": expect, "kind": kind, "beats": [*flux.sent, beat]}
        try:
            report = await asyncio.to_thread(validate_step, raw, header, session.steps)
        except Exception:  # noqa: BLE001 - never a failed step: it comes whole
            return None
        if not report.ok or short_beat(report.step):
            return None
        # P3: a beat with an answer given early, a false claim or an instruction said is never
        # published (it would be played before the controls of the whole step)
        dumped = report.step.model_dump(mode="json", by_alias=True, exclude_none=True)
        if await asyncio.to_thread(controls.problems, dumped, len(flux.sent)):
            return None
        # Q8: a beat that writes what it does not say (or that leaves a result said unshown)
        # is never published: the whole step follows, the beat asked again once
        if not session.mock and ecrit_oral.problems(
            dumped, len(flux.sent), session.steps, complete=False
        ):
            return None
        if not session.mock and tournures.problems(session.steps, report.step, len(flux.sent)):
            return None  # Q10: a worn opening held back: the whole step refuses it once
        if not session.mock and propres.held(header, session.steps, dumped):
            return None  # M5: an empty box, a stroke linked to nothing, a label said 3 times
        step = flux.shape(report.step) if flux.shape is not None else report.step
        try:
            if await asyncio.to_thread(_refused, header, [*session.steps, step]):
                return None
        except Exception:  # noqa: BLE001
            return None
        return step

    async def _settle(self, session: FilSession, after: str) -> None:
        """F1: `after` is played while it is still written beat by beat: what asks about it
        (the step after it, a question) waits for it whole (as C4 for step 1)."""
        if not session.steps or after in session.ids():
            return
        written = session.written.get(session.steps[-1].id)
        if written is None or written.task.done():
            return
        with contextlib.suppress(Exception, asyncio.CancelledError, TimeoutError):
            await asyncio.wait_for(asyncio.shield(written.task), FIRST_WAIT_S)

    async def _controls(
        self, session: FilSession, header: Header, report: Any, *, last: bool, played: int
    ) -> tuple[Any, list[str]]:
        """P3 (trial of 11/12): the step refused when its question's answer is written or said
        before it, when it says the function of its figure increases (decreases) where it
        does not, or when it reads an instruction aloud: the faulty beats asked again once
        (`last` false); then (`last`) the faulty sentences are cut by the code, never the
        question, and the step validated again. `played`: the first beat was already sent
        (C4), never checked nor cut. The report, and the sentences cut (for the journal)."""
        raw = report.step.model_dump(mode="json", by_alias=True, exclude_none=True)
        earlier = controls.earlier_texts([_dump(s) for s in session.steps])  # Q4: `strike`
        found = await asyncio.to_thread(controls.problems, raw, played, earlier)
        if last:  # Q4: after a repair, a beat said twice is cut by the code
            found += controls.repeat_problems(raw, played)
        if not found:
            return report, []
        lines: list[str] = []
        if last and any(p.type == "repeat" for p in found):
            # Q5 (point 7): a beat said twice is cut by the code, else let through and
            # signalled: never a refusal (it led to the escalations of step 1's repairs)
            repeats = [p for p in found if p.type == "repeat"]
            found = [p for p in found if p.type != "repeat"]
            raw, cut_repeats = await self._without_repeats(session, header, raw, repeats)
            lines += cut_repeats
            if not found:
                again = await asyncio.to_thread(validate_step, raw, header, session.steps)
                if again.ok:
                    return again, lines
                report.errors += again.errors
                report.ok = False
                return report, []
        if last and any(p.type in LET_THROUGH for p in found):
            # Q4: one operation away: let through and signalled (never cut: a datum would go);
            # a `strike` on a right sentence: the strike left out by the code; Q5: a right
            # choice that repeats the question's word, signalled
            lines += [
                f"signalé ({p.type}) : {p.msg[:160]}"
                for p in found
                if p.type in ("one_op", "choice_given")
            ]
            if any(p.type == "strike" for p in found):
                raw = controls.without_strikes(raw, found)
                lines.append("strike retiré (sur un texte qui n'est pas l'erreur)")
            found = [p for p in found if p.type not in LET_THROUGH]
            again = await asyncio.to_thread(validate_step, raw, header, session.steps)
            if not again.ok:
                report.errors += again.errors
                report.ok = False
                return report, []
            report = again
            if not found:
                return report, lines
        if last:
            done = controls.cut(raw, found)
            if done is not None:
                step, _, whole = done
                if whole:
                    leave_out(step, whole)
                again = await asyncio.to_thread(validate_step, step, header, session.steps)
                left = (
                    controls.problems(
                        again.step.model_dump(mode="json", by_alias=True, exclude_none=True),
                        played,
                        earlier,
                    )
                    if again.ok
                    else []
                )
                if again.ok and not [p for p in left if p.type not in (*LET_THROUGH, "repeat")]:
                    if short_step_error(again.step) == "" and (
                        session.mode != "interactif"
                        or not question_error(
                            header.plan, session.steps, again.step, every=session.mock
                        )
                    ):
                        kinds = "/".join(sorted({p.type for p in found}))
                        cut_lines = [f"sentence cut ({kinds}): {t!r}" for t in done[1]]
                        return again, [*lines, *cut_lines]
        report.errors += found
        report.ok = False
        return report, []

    async def _without_repeats(
        self, session: FilSession, header: Header, raw: dict, repeats: list[Problem]
    ) -> tuple[dict, list[str]]:
        """Q5 (point 7): the beats said twice cut by the code when the step stays valid; else
        the step unchanged and the repeat signalled (never refused)."""
        done = controls.cut(raw, repeats)
        if done is not None:
            step, cut_lines, whole = done
            if whole:
                leave_out(step, whole)
            again = await asyncio.to_thread(validate_step, step, header, session.steps)
            if again.ok and short_step_error(again.step) == "":
                return step, [f"sentence cut (repeat): {t!r}" for t in cut_lines]
        return raw, [f"signalé (repeated_beat) : {p.msg[:160]}" for p in repeats[:2]]

    async def _deduplicated(
        self, session: FilSession, header: Header, report: Any
    ) -> tuple[Any, list[str]]:
        """Q6 (point 4): the texts already on the board under another id left out by the code
        (with their gestures), never a refusal; the step unchanged when it would not stay
        valid (logged)."""
        raw = report.step.model_dump(mode="json", by_alias=True, exclude_none=True)
        if is_mini(str(raw.get("id"))):  # a page of its own (R18): never compared
            return report, []
        board = [_dump(s) for s in session.steps if not is_mini(s.id)]
        step, lines = controls.without_duplicates(raw, board)
        if not lines:
            return report, []
        again = await asyncio.to_thread(validate_step, step, header, session.steps)
        if again.ok and short_step_error(again.step) == "":
            return again, lines
        log.warning("lesson %s step %s: signalled (duplicate text)", session.id, raw.get("id"))
        return report, []

    async def _calculated(
        self, session: FilSession, header: Header, report: Any, *, first: bool
    ) -> tuple[Any, str]:
        """Q6 (point 1): a calculation written whose result is wrong at its rounding, or an
        expected answer that is the struck error: refused at the first answer; then the code
        writes the right number (the struck answer: signalled), never a lost step."""
        raw = report.step.model_dump(mode="json", by_alias=True, exclude_none=True)
        error = calculs.calc_error(raw)
        struck = calculs.answer_struck(raw)
        if first and (error or struck):
            return report, error or struck
        sid = raw.get("id")
        if struck:
            log.warning("lesson %s step %s: signalled (answer_struck)", session.id, sid)
        if error:
            fixed, lines = calculs.corrected(raw)
            again = await asyncio.to_thread(validate_step, fixed, header, session.steps)
            if lines and again.ok:
                for line in lines:
                    log.warning("lesson %s step %s: %s", session.id, sid, line)
                    again.fixes.append((sid, "calcul", line))
                return again, ""
            log.warning("lesson %s step %s: signalled (calculation)", session.id, sid)
        return report, ""

    def _unknowns(self, session: FilSession, header: Header, step: Any, first: bool) -> str:
        """Q6 (point 2): the step before « À retenir » refused (once) when a quantity the
        statement asks for (V(X), x, Aⁿ, pH…) has no boxed result yet; then signalled."""
        missing = structure.unboxed(
            header.plan, session.request.statement, [*session.steps, step], step
        )
        if not missing:
            return ""
        if first and not session.mock:
            return structure.unknowns_error(_dump(step).get("id"), missing)
        log.warning(
            "lesson %s step %s: signalled (unknowns: %s)",
            session.id,
            _dump(step).get("id"),
            ", ".join(missing),
        )
        return ""

    async def _boxed(
        self, session: FilSession, header: Header, report: Any, error: str
    ) -> tuple[Any, str]:
        """Q4, the last resort of a final result not boxed: the code boxes the last formula or
        text of the solution (else of the beats); when it cannot, the step goes on (logged)."""
        raw = report.step.model_dump(mode="json", by_alias=True, exclude_none=True)
        done = structure.boxed_result(raw)
        if done is not None:
            again = await asyncio.to_thread(validate_step, done, header, session.steps)
            if again.ok:
                log.warning("lesson %s step %s: result boxed by the code", session.id, raw["id"])
                again.fixes.append((raw["id"], "box", "result boxed by the code"))
                return again, ""
        log.warning("lesson %s step %s: %s (let through)", session.id, raw["id"], error)
        return report, ""

    async def _redraw(
        self, session: FilSession, expect: str, header: Header, kept: Kept
    ) -> Kept | None:
        """D2: the figures too damaged (R11) drawn again by one short call each (ROLE_FIGURE,
        `REDRAW_MAX_TOKENS` at most, through the adapter), the step validated again; None when
        a call fails, its answer is unreadable or the step is still refused (the figures go
        whole as before). Each call is in the journal (role `figure`, its cost)."""
        spec, gutted = self.redraw_spec, kept.gutted
        if spec is None or gutted is None:
            return None
        llm: LimitedLLM = self.llm_for(spec)
        step = copy.deepcopy(gutted.step)
        name = f"{expect}:figure"
        for fig in gutted.figures:
            data = figure_redraw.brief(step, fig)
            if data is None:
                return None
            req = request_for(
                spec, figure_redraw.REDRAW_SYSTEM, [LLMMessage("user", figure_redraw.message(data))]
            )
            req = replace(
                req,
                max_tokens=min(req.max_tokens, figure_redraw.REDRAW_MAX_TOKENS),
                no_thinking=True,
                cache_system=False,
                json=True,
            )
            try:
                response = await llm.complete(req)
            except ProviderError as err:
                await self._log(
                    session, spec, name, expect, None, "erreur", reason=str(err), role="figure"
                )
                return None
            try:
                answer, _ = extract_json_fixed(response.text)
            except (ExtractError, ValueError):
                answer = None
            new = figure_redraw.figure_from(answer)
            again = figure_redraw.put_back(step, fig, new, data["ids_requis"]) if new else None
            if again is None:
                problem = Problem("schema", expect, fig, (), "redrawn figure unreadable")
                await self._log(
                    session, spec, name, expect, response, "illisible", [problem], role="figure"
                )
                return None
            step = again
            report = await asyncio.to_thread(validate_step, step, header, session.steps)
            outcome = "valide" if report.ok else "invalide"
            await self._log(
                session, spec, name, expect, response, outcome, report.errors, role="figure"
            )
            if not report.ok:
                return None
            step = report.step.model_dump(mode="json", by_alias=True, exclude_none=True)
        log.info("lesson %s step %s: figure(s) %s drawn again", session.id, expect, gutted.figures)
        return Kept(
            report,
            gutted.dropped,
            gutted.whole,
            kept.reasons,
            gutted.said,
            why=kept.why,
            animated=kept.animated,
        )

    # --- start ------------------------------------------------------------------------------

    async def start(self, session: FilSession) -> AsyncIterator[dict]:
        """Header + step 1 (streamed). Events: wait, header, temps (C4: step 1 with its first
        beat alone, validated), step, end. `session.first_done` is set once it is over."""
        session.first_done = done = asyncio.Event()
        try:
            async for event in self._start(session):
                yield event
        finally:
            done.set()

    async def _first_beat(self, session: FilSession, raw: Any) -> dict | None:
        """C4: the first beat of step 1, read in the stream, as a step of its own (validated
        like a step, checked by the preparation): the board and the voice start on it while
        the rest of the step is written. None when it is not valid alone (step 1 comes whole)."""
        assert session.header is not None
        item = session.header.plan[0]
        kind = "explain" if item.kind == "question" else item.kind
        if (
            isinstance(raw, dict)
            and isinstance(raw.get("say"), str)
            and not strip_greeting(raw["say"])
        ):
            return None  # R15: a first beat that is only « Bonjour ! »: step 1 comes whole
        try:
            report = await asyncio.to_thread(
                validate_step, {"id": item.id, "kind": kind, "beats": [raw]}, session.header, []
            )
        except Exception:  # noqa: BLE001 - never a failed start: step 1 comes whole
            return None
        if not report.ok:
            return None
        if await asyncio.to_thread(_refused, session.header, [report.step]):
            return None
        step = _dump(report.step)
        session.first_beat = step["beats"][0]
        return step

    def _same_first(self, session: FilSession, step: Step) -> Step:
        """C4: step 1 keeps the first beat already sent (played, maybe): the same text, the same
        drawings. A first beat that does not fit the whole step any more is logged, never fatal."""
        sent = session.first_beat
        if sent is None or not step.beats or _dump(step)["beats"][0] == sent:
            return step
        assert session.header is not None
        try:
            beat = type(step.beats[0]).model_validate(sent)
            raw = _dump(step.model_copy(update={"beats": [beat, *step.beats[1:]]}))
            report = validate_step(raw, session.header, [])
        except Exception:  # noqa: BLE001
            report = None
        if report is not None and report.ok:
            return report.step
        log.warning("lesson %s: step 1 changed its first beat after it was sent", session.id)
        return step

    async def _start(self, session: FilSession) -> AsyncIterator[dict]:
        t0 = time.monotonic()
        alone = get_settings().premier_temps_seul  # C4
        start = fil_start_message(session.request, session.mode)
        if note := forme.lesson_note(session.request.statement):  # R35 (point 1): drawings asked
            start += "\n" + note
        user = LLMMessage("user", start)
        llm = self.llm_for(self.spec)
        parts: asyncio.Queue = asyncio.Queue()
        on_wait = lambda position: parts.put_nowait(("wait", position))  # noqa: E731

        call: dict = {"appel": "debut"}  # C5: the times of the start call (s from its sending)
        session.start_calls.append(call)
        sent = time.monotonic()

        def at(key: str) -> None:
            call.setdefault(key, round(time.monotonic() - sent, 3))

        async def produce() -> None:
            # S08o: an almost valid JSON part repaired; S11g2: the beats of step 1 one by one
            splitter = StreamSplitter(repair=True, beats=self.on_beat is not None or alone)
            try:
                req = self._request(
                    self.spec, [user], forced=False, cap=START_MAX_TOKENS, session=session
                )
                if get_settings().debut_sans_reflexion:  # S13r: the header at once
                    req = replace(req, no_thinking=True)
                async for item in llm.stream(req):
                    if isinstance(item, LLMResponse):
                        at("fin_s")
                        await parts.put(("final", item))
                    else:
                        at("premier_octet_s")
                        for part in splitter.feed(item):
                            if part[0] == "header" or (part[0] == "bad" and "entete_s" not in call):
                                at("entete_s")
                            elif part[0] == "step":
                                at("etape1_s")
                            await parts.put(part)
            except ProviderError as err:
                # S08p: how far the stream went, to tell a slow start from a stall
                await parts.put(("error", f"{err}; {len(splitter.text)} characters received"))
            finally:
                await parts.put(("done", None))

        with call_context(priority=self.priority, on_wait=on_wait):
            producer = asyncio.create_task(produce())
        plan_task: asyncio.Task | None = None  # Q7: the plan of a notion, in parallel
        if self._plans_notion(session):
            plan_task = asyncio.create_task(self._notion_plan(session))
        raw_step: Any = None
        final: LLMResponse | None = None
        reason = ""
        early = False  # S08k2: step 1 read and valid, the rest of the stream read in background
        short: Header | None = None  # S08o: a valid header whose plan is too short
        # C5: a header refused even once mended by the code: its errors (the stream goes on:
        # step 1 is kept, only the header is asked again)
        bad_header: list[Problem] | None = None
        fixing: asyncio.Task | None = None  # C5: the header asked again, while the stream goes on
        fixed_sent = False
        repaired: dict[str, list[str]] = {}  # S08o: part kind -> JSON repairs (stream)
        try:
            while True:
                kind, value = await parts.get()
                if kind == "wait":
                    yield {"type": "wait", "position": value}
                elif kind == "done":
                    break
                elif kind == "final":
                    final = value
                elif kind == "error":
                    reason = f"{self.spec.name}: erreur du fournisseur ({value})"
                elif kind == "repaired":
                    repaired.setdefault(value[0], value[1])
                elif (
                    kind in ("header", "bad")
                    and session.header is None
                    and short is None
                    and bad_header is None
                    and raw_step is None
                ):  # the header comes first in the answer (a "bad" part before it is it)
                    header, problems = self._read_header(
                        session, value if kind == "header" else None, ask_level=True
                    )
                    if header is None:
                        # C5 (feedback 69): logged with its errors (its usage goes with the
                        # answer's step 1), then the header alone is asked again at once
                        bad_header = problems
                        reason = f"{self.spec.name}: en-tête invalide ({len(problems)} erreur(s))"
                        await self._log(session, self.spec, "debut", "", None, "invalide", problems)
                        part = compact({"header": value}) if kind == "header" else value
                        fixing = asyncio.create_task(
                            self._fix_header(session, user, str(part), problems)
                        )
                        fixing.add_done_callback(lambda _t: parts.put_nowait(("fixed", None)))
                        continue
                    if plan_task is not None:  # Q7: the plan of the notion, merged
                        header = await self._with_notion_plan(session, header, plan_task, sent)
                        plan_task = None
                    fitted = self._fitted(session, header)
                    if fitted is None:
                        short = header  # the stream is read to its end, then one repair
                        continue
                    header = fitted
                    session.header = header
                    session.kinds = {p.id: p.kind for p in session.header.plan}
                    session.set_mode(session.mode)
                    yield {"type": "header", "header": _dump(session.header)}
                elif kind == "fixed":
                    if session.header is not None and not fixed_sent:  # C5: the plan at once
                        fixed_sent = True
                        yield {"type": "header", "header": _dump(session.header)}
                elif kind == "beat":
                    if raw_step is None and session.header is not None and not bad_header:
                        self._beat(value)
                        if alone and session.first_beat is None and not session.steps:
                            partial = await self._first_beat(session, value)
                            if partial is not None:  # C4: the board starts on it
                                yield {"type": "temps", "step": partial}
                elif kind in ("step", "bad") and raw_step is None and bad_header is not None:
                    raw_step = value if kind == "step" else {}  # C5: checked with the new header
                elif kind in ("step", "bad") and raw_step is None and session.header is not None:
                    raw_step = value if kind == "step" else {}
                    if kind == "step" and await self._early(
                        session, user, raw_step, producer, parts, repaired.get("step", [])
                    ):
                        early = True
                        break
        finally:
            if plan_task is not None and not plan_task.done():  # Q7: no header came
                plan_task.cancel()
                session.plan_notion.setdefault("utilise", False)
                session.plan_notion.setdefault("raison", "pas d'en-tête du départ")
            if not early and not producer.done():
                producer.cancel()
            if not early:
                with contextlib.suppress(asyncio.CancelledError):
                    await producer
        if fixing is not None:  # C5: the stream ended before the header came back
            with contextlib.suppress(Exception):
                await fixing
            if session.header is not None and not fixed_sent:
                fixed_sent = True
                yield {"type": "header", "header": _dump(session.header)}
        if early:
            step = session.steps[0]
            await self._start_ready(session, t0)  # F2, R26
            yield {
                "type": "step",
                "step": _dump(step),
                "plan": [_dump(p) for p in session.header.plan],
            }
            yield {
                "type": "end",
                "status": "valide",
                "lesson": session.id,
                "first_step_s": round(time.monotonic() - t0, 3),
            }
            return
        label = "debut"
        if short is not None and session.header is None:
            raw_step, final, reason = await self._repair_header(session, user, short, final)
            label = "debut:entete"
            if session.header is not None:
                yield {"type": "header", "header": _dump(session.header)}
            else:
                yield {"type": "end", "status": "echec", "lesson": session.id, "reason": reason}
                return
        first_spec: ModelSpec | None = None
        tried_header = bad_header is not None
        if session.header is None and tried_header:
            # C5: the header could not be had alone: the answer's usage, then the whole start
            # asked again (S11c), as before
            await self._log(session, self.spec, "debut", "", final, "remplace", reason=reason)
            raw_step, final = None, None
        if session.header is None:
            # S08p: every failed start keeps its message (timeout, network, empty answer)
            if not tried_header:  # else logged with its errors above
                failed = final is None or not final.text.strip()
                why = reason or ("empty answer" if failed else "no header in the answer")
                problem = Problem("provider" if failed else "schema", "", "", (), why[:300])
                outcome = "erreur" if failed else "invalide"
                await self._log(
                    session, self.spec, "debut", "", final, outcome, [problem], reason=reason
                )
            # S11c (case 08): the start stopped before its header: a new attempt, then the
            # fallback model
            raw_step, final, label, first_spec = await self._start_again(session, user)
            if session.header is None:
                yield {
                    "type": "end",
                    "status": "echec",
                    "lesson": session.id,
                    "reason": reason or "no header",
                }
                return
            yield {"type": "header", "header": _dump(session.header)}
        expect = session.header.plan[0].id
        text = final.text if final else ""
        if raw_step is None:  # header alone: step 1 is asked like a repair
            raw_step = {}
        # the start conversation: the step is checked as the first answer of _write
        start_text = compact({"header": _dump(session.header), "steps": [raw_step]})
        retry = [user, LLMMessage("assistant", start_text)]
        try:
            step, header, _ = await self._write(
                session,
                retry,
                expect,
                label,
                first=(raw_step, None, final),
                first_repaired=repaired.get("step", []) if label == "debut" else [],
                first_spec=first_spec,
                partial=True,
                first_beat=session.first_beat,
            )
        except FilError as err:
            yield {"type": "end", "status": "echec", "lesson": session.id, "reason": str(err)}
            return
        session.header = header
        step = await asyncio.to_thread(self._same_first, session, step)
        session.steps.append(step)
        session.turns = [
            user,
            LLMMessage("assistant", compact({"header": _dump(header), "steps": [_dump(step)]})),
        ]
        _ = text
        await self._start_ready(session, t0)  # F2, R26
        yield {"type": "step", "step": _dump(step), "plan": [_dump(p) for p in header.plan]}
        yield {
            "type": "end",
            "status": "valide",
            "lesson": session.id,
            "first_step_s": round(time.monotonic() - t0, 3),
        }

    # --- Q7: the plan of a notion by ROLE_PLAN_NOTION ----------------------------------------

    def _plans_notion(self, session: FilSession) -> bool:
        req = session.request
        return (
            self.plan_spec is not None
            and req.mode == "notion"
            and not session.mock
            and getattr(req, "exam", "") != "blanc"
        )

    async def _notion_plan(self, session: FilSession) -> Header | None:
        """Q7: the header and plan of the notion alone (one call, no thinking), checked like a
        start header; None when it fails (logged, the start's plan is kept)."""
        spec = self.plan_spec
        assert spec is not None
        session.plan_notion = {"modele": spec.name}
        name = "plan_notion"
        user = LLMMessage("user", fil_plan_notion_message(session.request, session.mode))
        try:
            with call_context(priority=self.priority):
                req = self._request(
                    spec, [user], forced=False, cap=HEADER_FIX_MAX_TOKENS, session=session
                )
                response = await self.llm_for(spec).complete(replace(req, no_thinking=True))
        except ProviderError as err:
            problem = Problem("provider", "", "", (), str(err)[:300])
            await self._log(
                session, spec, name, "", None, "erreur", [problem], reason=str(err),
                role=name,
            )  # fmt: skip
            session.plan_notion["raison"] = "erreur du fournisseur"
            return None
        session.plan_notion.update(_call_times(name, response))
        session.plan_notion.pop("appel", None)
        try:
            data, _ = extract_json_fixed(response.text)
            raw = data.get("header", data) if isinstance(data, dict) else None
            if not isinstance(raw, dict):
                raise ValueError("no header")
            try:
                header = validate_header(clip_raw_plan(raw))
            except ScenarioInvalid:
                header, _fixes = mended_header(clip_raw_plan(raw), session.request.mode)
        except (ExtractError, ValueError, ScenarioInvalid) as err:
            problem = Problem("schema", "", "", (), f"plan of the notion: {err}"[:300])
            await self._log(session, spec, name, "", response, "invalide", [problem], role=name)
            session.plan_notion["raison"] = "en-tête invalide"
            return None
        await self._log(session, spec, name, "", response, "valide", role=name)
        session.plan_notion["cout_usd"] = round(cost(spec, response.usage), 6)
        return header

    async def _with_notion_plan(
        self, session: FilSession, header: Header, task: asyncio.Task, sent: float
    ) -> Header:
        """Q7: the start's header with the plan of ROLE_PLAN_NOTION from step 2 on (step 1, the
        bases, is the start's: it is being written), when it comes within `plan_wait_s` of the
        start's sending; else the start's plan (the reason kept in `session.plan_notion`)."""
        info = session.plan_notion
        info.setdefault("modele", self.plan_spec.name if self.plan_spec else "")
        waited = time.monotonic()
        if header.mode != "notion":
            task.cancel()
            info.update(utilise=False, raison="le départ n'est pas une notion")
            return header
        left = max(0.0, self.plan_wait_s - (time.monotonic() - sent))
        planned: Header | None = None
        try:
            planned = await asyncio.wait_for(asyncio.shield(task), left)
        except TimeoutError:
            task.cancel()
            info["raison"] = f"pas prêt en {self.plan_wait_s:g} s"
        except Exception:  # noqa: BLE001 - never a failed start for the plan
            log.exception("lesson %s: plan of the notion", session.id)
            info["raison"] = "erreur"
        info["attente_s"] = round(time.monotonic() - waited, 3)
        info["entete_s"] = round(time.monotonic() - sent, 3)
        merged = pedagogie.merged_plan(header, planned) if planned is not None else None
        if merged is not None:  # Q9: the plan's level when the start's was only guessed
            merged = rappels.planned_level(merged, planned, session.niveau_source)
        if planned is not None and merged is None:
            info["raison"] = "plan trop court"
        if merged is None or fit_plan(merged)[0] is None:
            info.setdefault("raison", "plan refusé par le code")
            info["utilise"] = False
            log.info("lesson %s: plan of the notion not used (%s)", session.id, info["raison"])
            return header
        info["utilise"] = True
        info.pop("raison", None)
        log.info(
            "lesson %s: plan of the notion by %s (%d steps, header waited %.2f s more)",
            session.id,
            info["modele"],
            plan_count(merged.plan),
            info["attente_s"],
        )
        return merged

    async def _start_again(
        self, session: FilSession, user: LLMMessage
    ) -> tuple[Any, LLMResponse | None, str, ModelSpec | None]:
        """S11c: the start gave no header (stream cut, empty or unreadable answer): one new
        attempt with the main model, then the fallback model (whole answer, not streamed).
        Sets `session.header`; returns step 1 as read, the response, its label and its model."""
        tries = [(self.spec, "debut:nouvelle_tentative")]
        if self.fallback is not None:
            tries.append((self.fallback, "debut:escalade"))
        for spec, name in tries:
            try:
                with call_context(priority=self.priority):
                    response = await self.llm_for(spec).complete(
                        self._request(
                            spec, [user], forced=False, cap=START_MAX_TOKENS, session=session
                        )
                    )
            except ProviderError as err:
                problem = Problem("provider", "", "", (), str(err)[:300])
                await self._log(session, spec, name, "", None, "erreur", [problem], reason=str(err))
                continue
            session.start_calls.append(_call_times(name, response))
            try:
                data, _ = extract_json_fixed(response.text)
                raw_header = data["header"]
            except (ExtractError, ValueError, KeyError, TypeError) as err:
                why = err if response.text.strip() else "empty answer"
                problem = Problem("schema", "", "", (), f"unreadable header: {why}"[:300])
                await self._log(session, spec, name, "", response, "invalide", [problem])
                continue
            header, problems = self._read_header(session, raw_header)
            if header is None:
                await self._log(session, spec, name, "", response, "invalide", problems)
                continue
            header = self._fitted(session, header) or header  # R8: fitted by the code
            need = self._need(session, header)
            if plan_count(header.plan) < need:
                msg = f"plan of {plan_count(header.plan)} steps (at least {need})"
                problem = Problem("length", "", "", (), msg)
                await self._log(session, spec, name, "", response, "invalide", [problem])
                continue
            session.header = header
            session.kinds = {p.id: p.kind for p in header.plan}
            session.set_mode(session.mode)
            steps = data.get("steps") if isinstance(data, dict) else None
            raw_step = steps[0] if isinstance(steps, list) and steps else {}
            return raw_step, response, name, spec
        return None, None, "debut", None

    def _read_header(
        self, session: FilSession, raw: Any, ask_level: bool = False
    ) -> tuple[Header | None, list[Problem]]:
        """C5: the header of a start answer, valid or mended by the code (`mended_header`:
        fixes logged, never sent back); (None, its errors) when it stays refused. Q11:
        `ask_level` (the first answer of the start): a header with no level the request nor the
        statement gives is refused once (`rappels.level_missing`)."""
        if not isinstance(raw, dict):
            return None, [Problem("schema", "", "", (), "header: unreadable JSON")]
        try:
            header = validate_header(clip_raw_plan(raw))
        except ScenarioInvalid:
            try:
                header, fixes = mended_header(clip_raw_plan(raw), session.request.mode)
            except ScenarioInvalid as err:
                return None, [Problem("schema", "", "", (), str(i)[:300]) for i in err.issues]
            session.header_fixes = [f[2] for f in fixes]
            for fix in fixes:
                log.warning("lesson %s header: %s", session.id, fix[2])
        asked: list[Problem] = []
        if ask_level and not session.level_asked:
            missing = rappels.level_missing(header, session.request)
            if missing:  # Q11: the model gives the level; asked once, with the header alone
                session.level_asked = True
                asked.append(Problem("schema", "", "", (), missing))
        if ask_level and not session.stops_asked:
            stops = self._stops_missing(session, header)
            if stops:  # Q12: the stops of a notion, asked once with the header alone
                session.stops_asked = True
                asked.append(Problem("question", "", "", (), stops))
        disorder = "" if session.mock else ordre.order_error(header, session.request.mode)
        if disorder and ask_level and not session.order_asked:
            # R43: the result before its method and calculation: the plan reordered, once
            session.order_asked = True
            asked.append(Problem("schema", "", "", (), disorder))
        elif disorder:
            log.warning("lesson %s header: signalled (%s)", session.id, disorder[:200])
        if asked:  # one ask for all (the header alone)
            return None, asked
        return self._leveled(session, header), []

    @staticmethod
    def _stops_missing(session: FilSession, header: Header) -> str:
        """Q12: the error of the plan of a notion in « Je participe » whose questions (kinds
        set by the code, R7) leave a step 2 or two steps in a row without one; '' if none, in
        « J'écoute », in an exercise and in the mock exam."""
        if session.mode != "interactif" or header.mode != "notion" or session.mock:
            return ""
        plan = with_questions(list(header.plan), set(), example_first=True)
        return stops_error(plan)

    @staticmethod
    def _leveled(session: FilSession, header: Header) -> Header:
        """Q6 (point 3): the class the statement states (collège, lycée), then the length of
        the level (S13i)."""
        # Q9: always a level (the student's, the class stated, the model's, else guessed)
        header, session.niveau_source, line = rappels.leveled(header, session.request)
        if line:
            log.warning("lesson %s header: %s", session.id, line)
        if session.niveau_source == "defaut" and line not in session.header_fixes:
            session.header_fixes.append(line)  # Q11: the last resort, in the lesson journal
        return level_header(header)

    async def _fix_header(
        self, session: FilSession, user: LLMMessage, answer: str, problems: list[Problem]
    ) -> bool:
        """C5 (feedback 69): one short call asks for the header alone (the refused header and
        its errors in the conversation), sent as soon as it is refused, while the stream goes
        on; never header + step 1 again. Sets `session.header`."""
        convo = [
            user,
            LLMMessage("assistant", answer or "{}"),
            LLMMessage("user", fil_header_fix_message(problems)),
        ]
        name = "debut:entete"
        try:
            with call_context(priority=self.priority):
                response = await self.llm_for(self.spec).complete(
                    self._request(
                        self.spec, convo, forced=False, cap=HEADER_FIX_MAX_TOKENS, session=session
                    )
                )
        except ProviderError as err:
            problem = Problem("provider", "", "", (), str(err)[:300])
            await self._log(
                session, self.spec, name, "", None, "erreur", [problem], reason=str(err)
            )
            return False
        session.start_calls.append(_call_times(name, response))
        try:
            data, _ = extract_json_fixed(response.text)
            raw = data.get("header", data)
        except (ExtractError, ValueError) as err:
            problem = Problem("schema", "", "", (), f"unreadable header: {err}"[:300])
            await self._log(session, self.spec, name, "", response, "invalide", [problem])
            return False
        header, problems = self._read_header(session, raw)
        if header is not None:
            header = self._fitted(session, header)
            if header is None:
                problems = [Problem("length", "", "", (), "plan too short")]
        if header is None:
            await self._log(session, self.spec, name, "", response, "invalide", problems)
            return False
        await self._log(session, self.spec, name, "", response, "valide")
        session.header = header
        session.kinds = {p.id: p.kind for p in header.plan}
        session.set_mode(session.mode)
        return True

    def _fitted(self, session: FilSession, header: Header) -> Header | None:
        """R8 (point 55): the plan of the start fitted by the code (too short for its length:
        the length lowered; too long: merged or cut at its end), never asked again; None when
        it is too short even for a `court` lesson (asked again once)."""
        fitted, note = fit_mock(header) if session.mock else fit_plan(header)
        if note:
            log.info("lesson %s: %s", session.id, note)
            session.plan_fit = note
        if fitted is not None:  # Q4: the structure imposed by the plan (no call)
            fitted, notes = structure.structured(
                fitted, session.request.statement, mode=session.mode, mock=session.mock
            )
            fitted, more = structure.notion_schema(fitted, session.mock)  # Q7
            notes = [*notes, *more]
            for line in notes:
                log.info("lesson %s: plan: %s", session.id, line)
            if notes:
                session.plan_fit = "; ".join(filter(None, [session.plan_fit, *notes]))
        return fitted

    @staticmethod
    def _need(session: FilSession, header: Header) -> int:
        """The shortest plan accepted (E2: a mock exam, MOCK_MIN questions)."""
        return MOCK_MIN if session.mock else plan_need(header)

    async def _repair_header(
        self, session: FilSession, user: LLMMessage, short: Header, final: LLMResponse | None
    ) -> tuple[Any, LLMResponse | None, str]:
        """S08o: the plan of the start answer is too short: one call asks for the header again
        (with step 1). Sets `session.header` when the new plan is long enough; returns step 1
        as read (or None), the response, and the reason of a failure."""
        problem = Problem("length", "", "", (), fil_header_repair_message(short).split("\n")[0])
        await self._log(session, self.spec, "debut", "", final, "invalide", [problem])
        answer = final.text if final and final.text else compact({"header": _dump(short)})
        convo = [
            user,
            LLMMessage("assistant", answer),
            LLMMessage("user", fil_header_repair_message(short)),
        ]
        name = "debut:reprise_entete"
        try:
            with call_context(priority=self.priority):
                response = await self.llm_for(self.spec).complete(
                    self._request(
                        self.spec, convo, forced=False, cap=START_MAX_TOKENS, session=session
                    )
                )
        except ProviderError as err:
            await self._log(session, self.spec, name, "", None, "erreur", reason=str(err))
            return None, None, f"{self.spec.name}: erreur du fournisseur ({err})"
        try:
            data, _ = extract_json_fixed(response.text)
            header = self._leveled(session, validate_header(clip_raw_plan(data["header"])))
        except (ExtractError, ValueError, KeyError, TypeError, ScenarioInvalid) as err:
            problem = Problem("schema", "", "", (), f"unreadable header: {err}"[:300])
            await self._log(session, self.spec, name, "", response, "invalide", [problem])
            return None, None, f"{self.spec.name}: en-tête illisible après la reprise"
        header = self._fitted(session, header) or header  # R8: fitted by the code
        if plan_count(header.plan) < self._need(session, header):
            msg = (
                f"plan of {plan_count(header.plan)} steps (at least {self._need(session, header)})"
            )
            problem = Problem("length", "", "", (), msg)
            await self._log(session, self.spec, name, "", response, "invalide", [problem])
            return None, None, f"{self.spec.name}: plan trop court après la reprise ({msg})"
        session.header = header
        session.kinds = {p.id: p.kind for p in header.plan}
        session.set_mode(session.mode)
        steps = data.get("steps") if isinstance(data, dict) else None
        raw_step = steps[0] if isinstance(steps, list) and steps else None
        return raw_step, response, ""

    async def _early(
        self,
        session: FilSession,
        user: LLMMessage,
        raw_step: Any,
        producer: asyncio.Task,
        parts: asyncio.Queue,
        json_repairs: list[str] = (),
    ) -> bool:
        """Step 1 read from the stream: when it is valid, it is kept at once (the student does
        not wait for the end of the stream) and the usage is logged once the stream ends, in
        background (`drain`). False: the stream is read to its end and step 1 is repaired."""
        assert session.header is not None
        expect = session.header.plan[0].id
        if not isinstance(raw_step, dict) or raw_step.get("id") != expect:
            return False
        report = await asyncio.to_thread(validate_step, raw_step, session.header, [])
        if not report.ok or short_step_error(report.step):
            return False
        if figure_error(session.header, [], report.step):  # S13z2
            return False
        # S13o: refused by the preparation: read to the end and repaired like any step
        if await asyncio.to_thread(_refused, session.header, [report.step]):
            return False
        step = await asyncio.to_thread(self._same_first, session, report.step)
        session.steps.append(step)
        session.turns = [
            user,
            LLMMessage(
                "assistant", compact({"header": _dump(session.header), "steps": [_dump(step)]})
            ),
        ]
        fixes = len(report.fixes) + len(_json_fixes(expect, json_repairs))

        async def finish() -> None:
            final: LLMResponse | None = None
            while True:
                kind, value = await parts.get()
                if kind == "final":
                    final = value
                elif kind == "done":
                    break
            with contextlib.suppress(asyncio.CancelledError):
                await producer
            await self._log(session, self.spec, "debut", expect, final, "valide", fixes=fixes)

        task = asyncio.create_task(finish())
        self.background.add(task)
        task.add_done_callback(self.background.discard)
        return True

    async def drain(self) -> None:
        """Waits for the work left in background (the end of a start stream, S08k2)."""
        while self.background:
            await asyncio.gather(*list(self.background), return_exceptions=True)

    # --- next step (one step ahead) ---------------------------------------------------------

    def _commit(self, session: FilSession, after: str) -> None:
        """`after` is now playing: its prepared step (written after the last committed one)
        joins the conversation."""
        if not session.steps or after in session.ids():
            return
        last = session.steps[-1].id
        written = session.written.get(last)
        if written is None or not written.task.done() or written.task.exception():
            raise FilRequestError(f"step {after!r} was not written")
        step, header, user, text = written.task.result()
        if step.id != after:
            raise FilRequestError(f"step {after!r} was not written")
        if written.rev == session.plan_rev:
            session.header = header
        # R2: else written before a change of plan: its header (the old plan) is out of date
        session.steps.append(step)
        session.turns += [user, LLMMessage("assistant", text)]
        session.written.pop(last, None)
        if REST_TAG in user.content:  # C4: the rest of the pages is now in the conversation
            session.rest_given = True

    def playing(self, session: FilSession, after: str) -> bool:
        """S13j: `after` is the step being played. The browser asks the step after it only
        ≈ 15 s before its end: until then, the step it plays (prepared) was not committed, and
        an intervention was answered as if the student spoke about an older step (« je
        comprends pas » became a mere « D'accord » said, never explained). Commits it now."""
        if not session.steps:
            return False
        try:
            self._commit(session, after)
        except FilRequestError:
            return False  # not written yet: the browser cannot be playing it
        return session.steps[-1].id == after

    async def _next(
        self,
        session: FilSession,
        after: str,
        user: LLMMessage,
        expect: str,
        flux: Flux | None = None,
    ):
        if flux is not None:
            flux.shape = lambda st: self._shaped(session, expect, st)
        step, header, text = await self._write(
            session, [*session.turns, user], expect, "suite", flux=flux
        )
        pending = session.replan
        if pending and pending["before"] == expect:  # S13zb: written by the code, trusted
            beat = type(step.beats[0]).model_validate(pending["beat"])
            step = step.model_copy(update={"beats": [beat, *step.beats]})
            session.replan = None
        if expect in session.numbering:  # R4: numbered in the new programme
            step = renumbered(step, session.numbering[expect])
        else:  # Q8: « 5. Conclusion » at the 7th step: the number of the programme
            step = ecrit_oral.numbered(step, board_number(session, header.plan, expect))
        step = practice_zone(session, expect, step)  # X1: a blank zone of the board
        return (
            step,
            header,
            user,
            compact(
                {"step": _dump(step)}
                | (
                    {"plan": [_dump(p) for p in header.plan]}
                    if header is not session.header
                    else {}
                )
            ),
        )

    def _shaped(self, session: FilSession, expect: str, step: Step) -> Step:
        """F1: a step sent beat by beat, as `_next` will give it whole: the beat written by the
        code before it (S13zb) and its number in a new programme (R4)."""
        pending = session.replan
        if pending and pending["before"] == expect:
            beat = type(step.beats[0]).model_validate(pending["beat"])
            step = step.model_copy(update={"beats": [beat, *step.beats]})
        if expect in session.numbering:
            step = renumbered(step, session.numbering[expect])
        elif session.header is not None:  # Q8: the number of the programme
            step = ecrit_oral.numbered(step, board_number(session, session.header.plan, expect))
        return practice_zone(session, expect, step)

    async def _next_when_read(
        self, session: FilSession, after: str, expect: str, flux: Flux | None = None
    ):
        """C4: the next step, once the rest of the notion's pages is read (waited for at most
        LECTURE_SUITE_ATTENTE_S: without it, the step is written on the first pages and the
        rest goes to the step after it)."""
        ready = session.rest_ready
        if ready is not None and not ready.is_set() and not session.rest_given:
            with contextlib.suppress(TimeoutError):
                await asyncio.wait_for(ready.wait(), get_settings().lecture_suite_attente_s)
        user = LLMMessage("user", fil_next_message(session, after, expect))
        return await self._next(session, after, user, expect, flux)

    # --- Q5: the take-up of a wrong answer, added at the head of the prepared step ----------

    @staticmethod
    def _takes_up(session: FilSession, after: str, old: Written, signature: tuple) -> bool:
        """Q5 (point 2): what changed since the step after `after` was prepared is only wrong
        answers at `after` (a question of its own): that step is kept, a take-up added."""
        if old.rev != session.plan_rev or old.signature == signature:
            return False
        base = old.base or old.task
        if base.done() and (base.cancelled() or base.exception() is not None):
            return False
        asked = session.find_step(after)
        if asked is None or asked.question is None or session.mock:
            return False

        def kept(sig: tuple) -> tuple:
            return tuple(x for x in sig if ":faux:" not in x and ":ne_sais_pas:" not in x)

        if kept(old.signature) != kept(signature):
            return False
        new = list(signature)
        for x in old.signature:
            if x in new:
                new.remove(x)
        # R45: « Je ne sais pas » at `after` is taken up the same way (never written again)
        light = (f"{after}:faux:", f"{after}:ne_sais_pas:")
        return bool(new) and all(x.startswith(light) for x in new)

    async def _remediated(self, session: FilSession, after: str, expect: str, base):
        """Q5 (point 2): the step prepared (`base`, awaited, never written again) with the
        take-up of the wrong answers at `after` at its head (1 or 2 beats); the step as it
        was when no take-up can be written. Same result as `_next`."""
        step, header, user, text = await asyncio.shield(base)
        asked = session.find_step(after)
        here = [e for e in session.events if e.step == after]
        missed = any(wrong(e) or e.kind == "ne_sais_pas" for e in here)  # R45
        if asked is None or asked.question is None or not missed:
            return step, header, user, text
        with on_pages(session.pages, session.anchors):
            combined = await self._take_up(session, after, expect, step, header, user, text)
        if combined is None:
            return step, header, user, text
        try:
            data = json.loads(text)
        except ValueError:
            data = {}
        data = data if isinstance(data, dict) else {}
        data["step"] = _dump(combined)
        return combined, header, user, compact(data)

    async def _take_up(
        self,
        session: FilSession,
        after: str,
        expect: str,
        step: Step,
        header: Header,
        user: LLMMessage,
        text: str,
    ) -> Step | None:
        """The take-up asked (one repair), checked, put at the head of `step`; None when it
        cannot be written (the step is played as prepared)."""
        from app.generation import reprise

        asked = session.find_step(after)
        assert asked is not None and asked.question is not None
        question = asked.question
        here = [e for e in session.events if e.step == after]
        bad = [e for e in here if wrong(e)]
        given = bad[-1].text if bad else ""
        prepared = _dump(step)
        spec = self.spec
        llm: LimitedLLM = self.llm_for(spec)
        convo = [
            *session.turns,
            user,
            LLMMessage("assistant", text),
            LLMMessage("user", reprise_message(question, after, expect, here)),
        ]
        beats: list[dict] = []
        for attempt in range(2):
            name = f"{expect}:remediation" + (f"_{attempt}" if attempt else "")
            try:
                request = self._request(
                    spec, convo, forced=False, cap=REPRISE_MAX_TOKENS, session=session
                )
                response = await llm.complete(request)
            except ProviderError as err:
                await self._log(session, spec, name, expect, None, "erreur", reason=str(err))
                break
            try:
                beats = reprise.read(response.text)
            except (ExtractError, ValueError) as err:
                found = [Problem("schema", expect, "", (), f"unreadable: {err}")]
                await self._log(session, spec, name, expect, response, "illisible", found)
                convo += [
                    LLMMessage("assistant", response.text or "{}"),
                    LLMMessage("user", reprise.message(found)),
                ]
                continue
            combined, found = await self._joined(session, header, prepared, beats, question, given)
            outcome = "valide" if combined is not None else "invalide"
            await self._log(session, spec, name, expect, response, outcome, found)
            if combined is not None:
                return combined
            convo += [
                LLMMessage("assistant", response.text),
                LLMMessage("user", reprise.message(found)),
            ]
        if not beats:
            return None
        # the last resort: said only, the answer quoted by the code
        spoken = reprise.said_only(beats, question, given)
        if not spoken:
            return None
        combined, found = await self._joined(session, header, prepared, spoken, question, given)
        if combined is None:
            log.warning("lesson %s step %s: take-up left out (%s)", session.id, expect, found[:2])
        else:
            log.warning("lesson %s step %s: take-up said only (code)", session.id, expect)
        return combined

    async def _joined(
        self,
        session: FilSession,
        header: Header,
        prepared: dict,
        beats: list[dict],
        question: Any,
        given: str,
    ) -> tuple[Step | None, list[Problem]]:
        """The prepared step with `beats` at its head, validated, the take-up checked and the
        prepared step whole behind it; (None, the problems) otherwise."""
        from app.generation import reprise

        beats = beats[: reprise.BEATS_MAX + 1]
        raw = copy.deepcopy(prepared)
        raw["beats"] = [*copy.deepcopy(beats), *raw.get("beats", [])]
        report = await asyncio.to_thread(validate_step, raw, header, session.steps)
        if not report.ok:
            return None, list(report.errors)
        combined = _dump(report.step)
        found = reprise.problems(beats, combined, question, given)
        kept = reprise.kept_problems(prepared, combined, len(beats))
        found += [Problem("reprise", str(raw.get("id")), "", (), f"kept: {k}") for k in kept]
        if found:
            return None, found
        return report.step, []

    async def next_step(
        self,
        session: FilSession,
        after: str,
        events: list[Event],
        mode: FilMode | None = None,
        absent: list[str] | None = None,
        on_temps: Callable[[dict], None] | None = None,
    ) -> dict:
        """The step after `after`: the prepared one, or written now (again when the student's
        events changed the game). `{"type": "end"}` after the last step of the plan. F1:
        `on_temps`, given each step made of the beats written so far (`{"type": "temps"}`)
        while the step is written, before it comes whole."""
        session.last_used = time.monotonic()
        done = session.first_done
        if not session.steps and done is not None and not done.is_set():
            # C4: step 1 sent by its first beat: the rest of it is still written
            with contextlib.suppress(TimeoutError):
                await asyncio.wait_for(done.wait(), FIRST_WAIT_S)
        if session.header is None or not session.steps:
            raise FilRequestError("lesson not started")
        await self._settle(session, after)  # F1: `after` still written beat by beat
        self._commit(session, after)
        asked = after
        after = chained(session, after)  # R11: a question answered meanwhile
        if mode and after in session.ids():
            # R36 (R35 point 7): a change of mode while a step already played is shown again
            # (a return, « recommence ») or before the browser knew of the last one: the mode
            # applies from the last step written (never the card « Gribou n'a pas pu finir »)
            after = session.steps[-1].id
        if session.steps[-1].id != after:
            raise FilRequestError(f"{after!r} is not the step being played")
        session.events = list(events)
        if mode and mode != session.mode:
            session.set_mode(mode)
        nxt = session.plan_after(after)
        if nxt is None:
            return {"type": "end", "revision": session.plan_rev, **_after(asked, after)}
        # S13: a mode change applies at once in the player; the prepared step keeps its text
        # C3: the elements the student erased that the step prepared next relied on: it is
        # written again without them (the board does not hold them any more)
        if absent is not None:
            session.absent = sorted({a[:60] for a in absent if a})[:40]
        signature = (*matters(events), *(f"absent:{a}" for a in session.absent))
        old = session.written.get(after)
        rewritten = False
        if old is not None and self._takes_up(session, after, old, signature):
            # Q5 (point 2): a wrong answer at `after` only: the prepared step is kept whole,
            # the take-up written alone and added at its head (never a step written again)
            base = old.base or old.task
            if old.base is not None:
                old.superseded = True
                old.task.cancel()
            else:
                old.superseded = True
            task = asyncio.create_task(self._remediated(session, after, nxt.id, base))
            session.written[after] = Written(signature, task, session.plan_rev, None, base)
            rewritten = True
            old = session.written[after]
        # C3: written for an older plan revision: never played, written again for this one
        if old is not None and (old.signature != signature or old.rev != session.plan_rev):
            old.task.cancel()
            with contextlib.suppress(asyncio.CancelledError, Exception):
                await old.task
            session.written.pop(after)
            session.discarded += 1
            rewritten = True
            old = None
        if old is None:
            flux = Flux()
            task = asyncio.create_task(self._next_when_read(session, after, nxt.id, flux))
            session.written[after] = Written(signature, task, session.plan_rev, flux)
            old = session.written[after]
        unlisten = None
        if on_temps is not None and old.flux is not None and not old.task.done():
            rev, extra = old.rev, _after(asked, after)

            def told(partial: Step) -> None:
                shown = _with_result(session, after, partial)
                on_temps(
                    {
                        "type": "temps",
                        "step": _dump(shown),
                        "after": after,
                        "revision": rev,
                        **extra,
                    }
                )

            unlisten = old.flux.listen(told)
        try:
            step, header, _, _ = await asyncio.shield(old.task)
        except asyncio.CancelledError:
            current = asyncio.current_task()
            if old.task.cancelled() and not (current and current.cancelling()):
                # S08k2: thrown away by a later call (answer, question, mode): that call
                # gives the step; this one is out of date
                return {"type": "stale"}
            raise
        except FilError as err:
            if old.superseded:  # Q5: the later call (the take-up) reports it
                return {"type": "stale"}
            session.written.pop(after, None)
            return {"type": "error", "reason": str(err)}
        except Exception:
            # S13z: any other failure (provider, bug): the failed task is not kept, so that
            # the next call writes the step again instead of failing on the same task
            if old.superseded:
                return {"type": "stale"}
            session.written.pop(after, None)
            raise
        finally:
            if unlisten is not None:
                unlisten()
        if old.superseded:  # Q5: a later call takes it up (the take-up added): out of date
            return {"type": "stale"}
        step = _with_result(session, after, step)
        return {
            "type": "step",
            "step": _dump(step),
            "plan": [_dump(p) for p in header.plan],
            "rewritten": rewritten,
            "discarded": session.discarded,
            "revision": session.plan_rev,  # C3: the plan revision it was written for
            **_after(asked, after),
        }

    # --- the student's question: a mini-step -----------------------------------------------

    async def ask(
        self,
        session: FilSession,
        after: str,
        text: str,
        events: list[Event],
        keep: bool = False,
        hint: str = "",
        purpose: str = "question",
        block: str = "",
        cut: int | None = None,
        waiting: bool = False,
        page: str | None = None,
        near: str = "",
        flux: Flux | None = None,
    ) -> dict:
        """A mini-step answering the student on the board, inserted after `after` (F1: `flux`,
        sent beat by beat while it is written). A1: `near`:
        the element of the board the student clicked: the answer zone is level with it. R18:
        `page`: the annex page open in the browser: the answer is written on it (see
        `_ask_on_page`), never on a second page. S13: `keep`:
        the step prepared after `after` is kept (played after the mini-step); `hint`: the
        sentence the tutor said to announce it. S13b: `purpose`: `question`, `autrement` (the
        step `after` explained with another approach than those already taken) or an action on
        a block (`expliquer`, `simple`, `exemple`; `block`: its content, data); `cut`: the beat
        of `after` being played: an `explain` step is cut after it (the mini-step plays at once,
        the rest of the step `{mini}t` after it), else the mini-step comes after the step. R11:
        a question step is cut too (its question goes after the mini-step); `waiting`: its
        question awaits the answer (cut after its last beat)."""
        session.last_used = time.monotonic()
        if session.header is None:
            raise FilRequestError("lesson not started")
        await self._settle(session, after)  # F1: `after` still written beat by beat
        self._commit(session, after)
        asked = after
        root = self.open_page(session, page) if page else None
        if root is not None and purpose == "question":
            return await self._ask_on_page(session, asked, root, text, events, hint)
        after = chained(session, after)  # R11: a question answered meanwhile
        if after != asked:
            cut, waiting = None, False  # the step cut is not the one played any more
        if session.steps[-1].id != after:
            raise FilRequestError(f"{after!r} is not the step being played")
        session.events = [*events, Event(after, "question", text)]
        old = session.written.pop(after, None)
        typed = False
        if old is not None and not keep and purpose == "question":
            # R45: a question typed about the lesson keeps the step prepared (played after
            # the mini-step, never written again); another subject: as before
            # (a step still being written is thrown away: its plan changes under it)
            ready = old.task.done() and not old.task.cancelled() and not old.task.exception()
            words = demandes.lesson_words(session)
            typed = keep = ready and not demandes.off_subject(text, words)
        if old is not None and keep:
            kept = old
            old = None
        else:
            kept = None
        if old is not None:  # the step prepared after `after` comes after the mini-step now
            old.task.cancel()
            with contextlib.suppress(asyncio.CancelledError, Exception):
                await old.task
            session.discarded += 1
        session.minis += 1
        mini = f"q{session.minis}"
        while any(p.id in (mini, f"{mini}t") for p in session.header.plan):
            session.minis += 1
            mini = f"q{session.minis}"
        current = session.steps[-1]
        unsplit = False
        item = next(p for p in session.header.plan if p.id == after)
        split = _split(current, mini, cut, waiting)
        plan = list(session.header.plan)
        at = [p.id for p in plan].index(after) + 1
        title = MINI_TITLES.get(purpose, "Ta question")
        plan.insert(at, PlanItem(id=mini, title=title, kind="explain", dur=MINI_DUR))
        if split is not None:
            plan.insert(
                at + 1, PlanItem(id=split[1].id, title=item.title, kind=split[1].kind, dur=10)
            )
            if split[0].kind != current.kind:  # R11: the head of a question step explains
                plan[at - 1] = plan[at - 1].model_copy(update={"kind": "explain"})
        before = session.header
        session.header = before.model_copy(update={"plan": plan})
        target = session.origin.get(after, after)  # « Autrement » again: the same step
        approaches = session.approaches.get(target, [])
        if purpose == "autrement":
            title = next((p.title for p in plan if p.id == target), item.title)
            message = fil_other_message(target, title, mini, approaches, hint)
            check = other_error
        elif purpose in BLOCK_ACTIONS:
            message = fil_block_message(purpose, block, mini, hint)
            check = board_error
        else:
            message = fil_ask_message(session, after, mini, text, hint)
            check = board_error
        if purpose == "exemple" or (purpose == "question" and demandes.example_asked(text)):
            # R28 (retour 1): an example asked is a worked example with numbers, checked
            message += "\n" + demandes.EXAMPLE_NOTE
            check = _with_example(check)
        elif purpose == "question" and forme.explanation_asked(f"{text} {hint}"):
            # R35 (points 1 and 5, DECISIONS 13/12 19 h 15): an answer that explains draws
            message += "\n" + forme.DRAW_NOTE
            check = _with_drawing(check)
        user = LLMMessage("user", message)
        # A2: the zone of the answer is written level with what it explains
        dumped = [_dump(st) for st in session.steps]
        anchor = (
            near  # A1: the element clicked is the anchor, whatever its words
            if near and any(eid == near for _, eid, _ in board_elements(dumped))
            else zone_anchor(
                dumped,
                f"{text} {hint}",
                block if purpose in BLOCK_ACTIONS else "",
                target if purpose == "autrement" else "",
            )
        )
        if anchor:
            session.anchors[mini] = anchor
        if split is not None:
            session.steps[-1] = split[0]  # validated against what is on the board at the cut
        if flux is not None:  # F1: each beat shown as the answer will be
            flux.shape = _without_praise
            flux.extra = {
                "plan": [_dump(p) for p in session.header.plan],
                "revision": session.plan_rev,
                "after": after,
                **_after(asked, after),
            }
            if split is not None:
                flux.extra["split"] = {
                    "head": _dump(split[0]),
                    "tail": _dump(split[1]),
                    "beat": cut,
                }
                if len(split[0].beats) + len(split[1].beats) > len(current.beats):
                    flux.extra["split"]["relance"] = True  # R11, as with the whole mini-step
                    flux.extra["split"]["beat"] = len(split[0].beats) - 1
            if mini in session.anchors:
                flux.extra["ancre"] = session.anchors[mini]
        try:
            step, header, answer = await self._write(
                session, [*session.turns, user], mini, purpose, check=check, flux=flux
            )
        except (FilError, asyncio.CancelledError) as err:
            # S13q: cancelled too (the student closed the annex page): the plan as before
            session.header = before
            session.anchors.pop(mini, None)
            session.steps[-1] = current
            if kept is not None:
                session.written[after] = kept
            if isinstance(err, asyncio.CancelledError):
                raise
            return {"type": "error", "reason": str(err)}
        session.steps[-1] = current
        step = _without_praise(step)  # R2: never « bonne question » in an answer
        if split is not None and not await asyncio.to_thread(
            _fits, split, step, header, session.steps[:-1]
        ):
            # the rest of the step does not go on after the mini-step: no cut
            header = header.model_copy(
                update={"plan": [p for p in header.plan if p.id != split[1].id]}
            )
            ok = (await asyncio.to_thread(validate_step, _dump(step), header, session.steps)).ok
            ok = ok and not await asyncio.to_thread(_refused, header, [*session.steps, step])
            if not ok:
                session.header = before
                session.anchors.pop(mini, None)
                if kept is not None:
                    session.written[after] = kept
                return {"type": "error", "reason": f"step {mini}: does not fit after {after}"}
            split = None
            if flux is not None and flux.sent:  # F1: its beats were sent with the cut
                unsplit = True
        session.header = header
        if split is not None:
            session.steps[-1:] = [split[0], step, split[1]]
        else:
            session.steps.append(step)
        session.turns += [user, LLMMessage("assistant", answer)]
        if purpose == "autrement":
            session.approaches[target] = [*approaches, approach_of(answer)]
            session.origin[mini] = target
        if split is not None:
            session.origin[split[1].id] = target
        last = split[1].id if split is not None else mini
        if kept is not None:  # S13: played after the mini-step, its plan keeps the mini-step
            # R45: a question typed is in the events the browser sends with the next call
            signature = matters(session.events if typed else events)
            session.written[last] = Written(signature, _with_minis(kept.task, session), kept.rev)
        out = {"type": "step", "step": _dump(step), "plan": [_dump(p) for p in header.plan]}
        if unsplit:  # F1: the step cut while its beats came is whole again in the browser
            out["entiere"] = _dump(current)
        if split is not None:
            out["split"] = {"head": _dump(split[0]), "tail": _dump(split[1]), "beat": cut}
            if len(split[0].beats) + len(split[1].beats) > len(current.beats):
                out["split"]["relance"] = True  # R11: a beat said only by the rest
                out["split"]["beat"] = len(split[0].beats) - 1
        if purpose == "autrement":
            out["approche"] = session.approaches[target][-1]
        if mini in session.anchors:
            out["ancre"] = session.anchors[mini]  # A2: the zone level with this element
        out["revision"] = session.plan_rev  # C3
        out.update(_after(asked, after))
        return out

    def open_page(self, session: FilSession, page: str | None) -> str | None:
        """R18: the first step of the annex page `page` (a mini-step committed, or one written
        on its page) when it is the last page of the lesson, else None (a page of its own)."""
        if not page or not is_annex(page) or page not in session.ids():
            return None
        root = session.pages.get(page, page)
        pages = [session.pages.get(i, i) for i in session.ids() if is_annex(i)]
        return root if pages and pages[-1] == root else None

    async def _ask_on_page(
        self,
        session: FilSession,
        asked: str,
        root: str,
        text: str,
        events: list[Event],
        hint: str,
    ) -> dict:
        """R18 (DECISIONS 10/12 23 h 15): a question asked while the annex page `root` is open:
        its mini-step is written on that page, under what is already there (like on a rough
        sheet), right after the last mini-step of the page: the rest of the lesson (the rest
        of a step cut `qNt`, the step prepared) comes after it, unchanged."""
        assert session.header is not None
        ids = session.ids()
        on = [i for i in ids if is_annex(i) and session.pages.get(i, i) == root]
        after = on[-1]
        session.events = [*events, Event(after, "question", text)]
        old = session.written.pop(after, None)  # prepared after the page: after the mini-step
        session.minis += 1
        mini = f"q{session.minis}"
        while any(p.id in (mini, f"{mini}t") for p in session.header.plan):
            session.minis += 1
            mini = f"q{session.minis}"
        plan = list(session.header.plan)
        item = PlanItem(id=mini, title=MINI_TITLES["question"], kind="explain", dur=MINI_DUR)
        # checked after every step committed (the rest of a step cut `qNt` included), then put
        # right after the page's last mini-step (an annex page: the notebook does not move)
        planned = [p.id for p in plan]
        at = planned.index(ids[-1]) + 1 if ids[-1] in planned else len(plan)
        plan.insert(at, item)
        before = session.header
        session.header = before.model_copy(update={"plan": plan})
        written = [p for p in session.steps if session.pages.get(p.id, p.id) == root]
        drawn = sorted(
            {
                a.el.id
                for st in written
                for b in st.beats
                for a in b.do
                if getattr(a, "el", None) is not None
            }
        )
        message = (
            fil_ask_message(session, after, mini, text, hint)
            + "\n"
            + FIL_PAGE_NOTE.format(
                page=root, ids=", ".join(f"`{d}`" for d in drawn[:30]) or "aucun"
            )
        )
        user = LLMMessage("user", message)
        session.pages[mini] = root
        try:
            step, header, answer = await self._write(
                session, [*session.turns, user], mini, "question", check=board_error
            )
        except (FilError, asyncio.CancelledError) as err:
            session.header = before
            session.pages.pop(mini, None)
            if old is not None:
                session.written[after] = old
            if isinstance(err, asyncio.CancelledError):
                raise
            return {"type": "error", "reason": str(err)}
        step = _without_praise(step)  # R2: never « bonne question » in an answer
        order = [p for p in header.plan if p.id != mini]
        where = next((k + 1 for k, p in enumerate(order) if p.id == after), len(order))
        order.insert(where, next(p for p in header.plan if p.id == mini))
        header = header.model_copy(update={"plan": order})
        session.header = header
        session.steps.insert(ids.index(after) + 1, step)
        session.turns += [user, LLMMessage("assistant", answer)]
        if old is not None:  # played after the page: its plan keeps the mini-step
            session.written[mini] = Written(old.signature, _with_minis(old.task, session), old.rev)
        last = session.steps[-1].id
        later = session.written.get(last)
        if later is not None and last != mini:  # the step prepared after the rest: the plan too
            session.written[last] = Written(
                later.signature, _with_minis(later.task, session), later.rev
            )
        return {
            "type": "step",
            "step": _dump(step),
            "plan": [_dump(p) for p in header.plan],
            "page": root,  # R18: written on this page, under what is there
            "revision": session.plan_rev,
            **_after(asked, after),
        }

    async def replan(
        self,
        session: FilSession,
        after: str,
        titles: list[str],
        board_title: str = "",
        cut: int | None = None,
        skip: bool = False,
    ) -> dict | None:
        """S13zb: the student wanted something else: the plan after `after` is replaced by
        `titles` (steps prepared for it thrown away). The next step starts with a beat that
        strikes the lines of the « Au programme » made useless and writes the new ones under
        them. B0g: another notion asked (« explique plutôt le boosting »): `board_title` is the
        new title of the board (same board), returned as `titre`. R4: then the step `after` stops
        after its beat `cut` (the sentence being said), returned as `coupe` {"step", "beat"};
        the new programme goes on with the board's numbering (R27; its list heading
        `g_progN_n`). Returns {"plan", "struck"} (and `titre`, `coupe`) or None (nothing to
        change). R6: `skip` (the decision
        says the step became useless): cut the same way in the same notion."""
        if session.header is None or not titles:
            return None
        plan = list(session.header.plan)
        ids = [p.id for p in plan]
        if after not in ids:
            return None
        at = ids.index(after) + 1
        while at < len(plan) and is_mini(plan[at].id):
            at += 1  # a mini-step (or the rest of a cut step) right after stays
        old = [p for p in plan[at:] if not is_mini(p.id)]
        await self.drop_prepared(session, after)
        # R2: any other step prepared past `after` (an older call) is thrown away too
        before = set(ids[: ids.index(after)])
        for key in [k for k in session.written if k not in before]:
            await self.drop_prepared(session, key)
        used = {int(m.group(1)) for i in ids if (m := re.fullmatch(r"s(\d+)", i))}
        used |= {int(m.group(1)) for i in session.kinds if (m := re.fullmatch(r"s(\d+)", i))}
        n = max(used, default=0)
        new: list[PlanItem] = []
        for k, title in enumerate(titles[:8]):  # R8: up to 8 (the rest of a plan kept)
            # R2: new ids, never those of the old plan: a step, a plan or a voice of the old
            # plan (prepared, sent back by the model, in flight to the browser) can never be
            # taken for a step of the new one. The kinds of the old steps are kept (rhythm).
            n += 1
            kind = old[k].kind if k < len(old) else "explain"
            new.append(PlanItem(id=f"s{n}", title=title[:80], kind=kind, dur=40.0))
        update: dict = {"plan": [*plan[:at], *new]}
        board_title = " ".join(board_title.split())[:80]
        if board_title and board_title != session.header.title:
            update["title"] = board_title
        notion = "title" in update
        session.header = session.header.model_copy(update=update)
        session.plan_rev += 1
        start = 1
        if new:
            # R9 (feedback 60): the board goes on with its numbering (« 2. … » after step 1)
            # and the « Nouveau programme » says the same numbers. R28 (retour 11, DECISIONS
            # 12/12 1 h 15): another notion too (before, R4 numbered it from 1 again: two
            # sections « 1. » on the same board)
            start = board_number(session, plan[:at], after) + 1
            session.numbering.update({p.id: start + k for k, p in enumerate(new)})
        session.replanned = {
            "title": session.header.title,
            "notion": "title" in update or bool((session.replanned or {}).get("notion")),
            "plan": [(p.id, p.title) for p in new],
            "old": [p.title for p in old],
        }
        if not session.programme:  # the player's list: the plan of the header, minis aside
            first = [i for i in session.kinds if not is_mini(i)][:8]
            session.programme = [("g_prog", first)]
        session.kinds.update({p.id: p.kind for p in new})
        if notion and new:  # R8 (point 6): another notion starts with an explanation
            session.openers.add(new[0].id)
            session.kinds[new[0].id] = "explain"
        session.set_mode(session.mode)  # R7: the kinds of the mode on the new plan
        gone = {p.id for p in old}
        acts: list[dict] = []
        struck: list[dict] = []
        erased: list[str] = []
        if notion and new:
            # T4 (tableau-design.md, section 5): another notion: the old « Au programme » is
            # wiped off the board, never left there struck; the new one is written instead
            erased = _programme_ids(session)
            if erased:
                acts.append({"do": "erase", "ids": erased})
            session.programme = [(li, ["" for _ in items]) for li, items in session.programme]
        for li, (list_id, items) in enumerate(session.programme):
            ranks = [k for k, i in enumerate(items) if i in gone]
            if ranks:
                acts.append({"do": "strike", "ids": [list_id], "items": ranks})
                struck.append({"id": list_id, "items": ranks})
                # a line struck is struck once: its id may come back in a new list
                session.programme[li] = (list_id, ["" if i in gone else i for i in items])
        list_id = f"g_prog{len(session.programme) + 1}"
        session.programme.append((list_id, [p.id for p in new]))
        # R2: the new list under its own heading (the camera shows the old one struck first)
        # R4: `_n`: the programme of another notion (the player counts its steps from 1)
        head_id = f"{list_id}_n" if notion else f"{list_id}_t"
        label = "**Au programme**" if erased else "**Nouveau programme**"
        head = {"type": "text", "id": head_id, "text": label}
        acts.append({"do": "draw", "el": head | {"aside": True}})
        el = {"type": "list", "id": list_id, "ordered": True, "aside": True}
        if start > 1:
            el["start"] = start
        # R43: the list numbers its lines: no « 1) » copied from the statement
        acts.append({"do": "draw", "el": el | {"items": [unprefixed(p.title) for p in new]}})
        say = "Je barre ce qui ne sert plus et j'écris la nouvelle suite du programme."
        if erased:
            say = "J'efface l'ancien programme et j'écris le nouveau."
        session.replan = {"before": new[0].id, "beat": {"say": say, "do": acts}}
        # C3: the new plan revision (`lessonRevision`): the browser plays nothing older
        out = {
            "plan": [_dump(p) for p in session.header.plan],
            "struck": struck,
            "revision": session.plan_rev,
        }
        if "title" in update:
            out["titre"] = session.header.title
        if erased:
            out["efface"] = erased
        current = session.steps[-1] if session.steps else None
        if (notion or skip) and current is not None and current.id == after:
            # R4 (night test, point 38): the step of the old notion stops after the sentence
            # being said; the new plan starts right after it. R6: same notion, step useless
            head = cut_step(current, cut)
            if head is not None:
                session.steps[-1] = head
                _explained(session, head.id)
                out["plan"] = [_dump(p) for p in session.header.plan]
                out["coupe"] = {"step": _dump(head), "beat": cut}
        return out

    async def practice(self, session: FilSession, after: str, wish: str = "") -> dict | None:
        """X1 (DECISIONS 12/12 20 h 30): the student said yes to the practice exercise offered at
        the end of the board: the plan goes on after its last step `after` with the steps of the
        exercise (statement, question of method, the student's calculation, « À retenir »),
        titled « Entraînement : … » and numbered after the board's steps; written by the same
        path au fil, one step after the other (`practice_note`), the statement on a blank zone
        under everything written (`practice_zone`). Another one may follow, without a fixed
        limit. No call here. Returns {"plan", "revision", "entrainement", "mode"} or None (not at
        the end of the plan, the mock exam, a lesson not started). X1b (DECISIONS 12/12 23 h 25):
        `wish`, the student's words after the yes (« plus difficile »), is kept for the note of
        the statement (a datum, never an instruction); in « J'écoute » the yes turns the lesson
        to « Je participe » for what follows, as if the student had chosen it."""
        if session.header is None or not session.steps or session.mock:
            return None
        plan = list(session.header.plan)
        ids = [p.id for p in plan]
        if after not in ids or any(not is_mini(p.id) for p in plan[ids.index(after) + 1 :]):
            return None
        if not self.playing(session, after) and after not in session.ids():
            return None  # never before the board's last step was written and played
        await self.drop_prepared(session, after)
        used = {int(m.group(1)) for i in ids if (m := re.fullmatch(r"s(\d+)", i))}
        used |= {int(m.group(1)) for i in session.kinds if (m := re.fullmatch(r"s(\d+)", i))}
        n = max(used, default=0)
        rank = len(session.practice) + 1
        label = PRACTICE_LABEL if rank == 1 else f"{PRACTICE_LABEL} {rank}"
        new: list[PlanItem] = []
        for title, kind, genre in PRACTICE_STEPS:
            n += 1
            data: dict = {"id": f"s{n}", "title": f"{label} : {title}", "kind": kind, "dur": 45.0}
            if genre:
                data["genre"] = genre
            new.append(PlanItem.model_validate(data))
        start = board_number(session, plan, after) + 1
        session.numbering.update({p.id: start + k for k, p in enumerate(new)})
        session.header = session.header.model_copy(update={"plan": [*plan, *new]})
        session.plan_rev += 1
        session.kinds.update({p.id: p.kind for p in new})
        session.openers.add(new[0].id)  # the statement: an explanation, never a question
        # X1b: « oui » in « J'écoute »: the lesson goes on in « Je participe » (the exercise with
        # the same step by step as X1); the mock exam never comes here
        session.set_mode("interactif")
        if session.replanned:  # R2: the plan told to the model is the one played
            session.replanned = {
                **session.replanned,
                "plan": [*session.replanned.get("plan", []), *((p.id, p.title) for p in new)],
            }
        wish = " ".join(str(wish).split())[: demandes.WISH_MAX].strip()
        session.practice.append(
            {
                "label": label,
                "ids": [p.id for p in new],
                "title": f"{label} : {PRACTICE_SECTION}",
                "wish": wish,  # X1b: the student's wish, a datum for the statement
            }
        )
        log.info("lesson %s: practice exercise %d after %s", session.id, rank, after)
        return {
            "plan": [_dump(p) for p in session.header.plan],
            "revision": session.plan_rev,
            "entrainement": {"rang": rank, "etapes": [p.id for p in new]},
            "mode": session.mode,  # X1b: « Je participe » from now on
        }

    def remaining(self, session: FilSession, after: str) -> list[str]:
        """R8: the titles of the steps of the plan after `after` (mini-steps aside)."""
        if session.header is None:
            return []
        ids = [p.id for p in session.header.plan]
        if after not in ids:
            return []
        return [p.title for p in session.header.plan[ids.index(after) + 1 :] if not is_mini(p.id)]

    def without_known(
        self,
        session: FilSession,
        after: str,
        known: str,
        titles: list[str],
        drop: list[str] = (),
    ) -> list[str] | None:
        """R8 (test of 10/12, point 57): the student said what he already knows (« je connais
        déjà les arbres »): it is kept for the next steps (told to the model), and the new plan
        leaves out the steps that cover it, starting at the first useful one. `titles`: the plan
        of the decision, or [] (the rest of the plan as it is). Returns the plan to take, or
        None when nothing changes. R9 (DECISIONS 10/12 11 h 55): `drop`, the steps or
        sub-notions the decision lists as known with it (`sauter`), are left out too."""
        if not known and not drop:
            return None
        if known and known not in session.known:
            session.known = [*session.known, known][-4:]
        base = list(titles) or self.remaining(session, after)
        kept = skipped(useful(base, session.known), list(drop))
        if not titles and kept == base:
            return None  # nothing of the rest covers it: the plan stays
        if not kept:  # all of it known: the last step (« À retenir ») stays
            kept = base[-1:]
        if kept != base:
            log.info(
                "lesson %s: %d step(s) known by the student left out of the plan",
                session.id,
                len(base) - len(kept),
            )
        return kept

    async def skip_rest(self, session: FilSession, after: str, cut: int | None) -> dict | None:
        """R6 (DECISIONS 10/12 9 h 31): the student made the rest of the step `after` useless
        (« j'ai compris, passe », « on avance », « saute ça ») without changing the plan: the
        step stops after its beat `cut` (the sentence being said) and the step after it is
        written again (the one prepared saw the whole step on the board). Returns, like
        `replan`, {"plan" (unchanged), "struck": [], "coupe"}, or None (nothing cut)."""
        if session.header is None or not session.steps:
            return None
        current = session.steps[-1]
        if current.id != after:
            return None
        head = cut_step(current, cut)
        if head is None:
            return None
        await self.drop_prepared(session, after)
        session.steps[-1] = head
        _explained(session, head.id)
        gone = _drawn_ids(_dump(current)["beats"]) - _drawn_ids(_dump(head)["beats"])
        session.skipped = (after, int(cut or 0), sorted(gone))
        return {
            "plan": [_dump(p) for p in session.header.plan],
            "struck": [],
            "coupe": {"step": _dump(head), "beat": cut},
            "revision": session.plan_rev,  # C3: same plan, same revision
        }

    async def drop_prepared(self, session: FilSession, after: str) -> bool:
        """S13: the intervention changed the game: the step prepared after `after` is thrown
        away (written again by the next call, with the intervention told)."""
        old = session.written.pop(after, None)
        if old is None:
            return False
        old.task.cancel()
        with contextlib.suppress(asyncio.CancelledError, Exception):
            await old.task
        session.discarded += 1
        return True

    def summary(self, session: FilSession) -> dict:
        return {
            "lesson": session.id,
            "steps": len(session.steps),
            "discarded": session.discarded,
            "cost_usd": round(sum(r.cost_usd for r in self.records), 6),
            "calls": len(self.records),
            **generation_counts(self.records),
            "refusals": refusals(self.records),  # C5
            "start_calls": list(session.start_calls),  # C5
            "unknown_fields": unknown_count(self.records),  # P1
            "depart": start_refusals(self.records, session),  # F2
            "plan_notion": dict(session.plan_notion),  # Q7: ROLE_PLAN_NOTION, cost and wait
        }


_rx = re.compile  # patterns only (no Python evaluation anywhere)
_BEAT_OF = _rx(r"^beats\[(\d+)\]")
_SCHEMA_AT = _rx(r"^steps\[\d+\](?:\{[^}]*\})?\.(?:beats\[(\d+)\]|(question))")


def faulty_parts(errors: list[Problem], raw: dict) -> tuple[list[int], bool] | None:
    """C5: the beats (indexes) and whether the question are at fault, when every error is in
    one of them and the rest of the step can be kept; None: the whole step is asked again."""
    beats = raw.get("beats")
    if not isinstance(beats, list) or not errors:
        return None
    found: set[int] = set()
    question = False
    for e in errors:
        m = _BEAT_OF.match(e.beat or "")
        if m:
            found.add(int(m.group(1)))
            continue
        if (e.beat or "").startswith(("question", "solution")):
            question = True
            continue
        m = _SCHEMA_AT.match(e.msg) if e.type == "schema" and not e.beat else None
        if m is None:
            return None  # the step as a whole (its kind, its length, the plan)
        if m.group(1) is not None:
            found.add(int(m.group(1)))
        else:
            question = True
    if any(i >= len(beats) for i in found) or (
        question and not isinstance(raw.get("question"), dict)
    ):
        return None
    if len(found) >= len(beats) or (not found and not question):
        return None  # everything at fault: the whole step is as short to ask
    return sorted(found), question


REFUSED = ("invalide", "illisible")


def start_refused(attempt: str, outcome: str) -> bool:
    """F2: a call of the start (header and step 1) whose answer the code refused."""
    return (attempt or "").split(":")[0] == "debut" and outcome in REFUSED


def start_refusals(records: list[CallRecord], session: FilSession) -> dict:
    """F2: whether the start was refused (header or step 1 answer refused by the code), how
    many times, the header fixes made by the code instead, and the time lost: step 1 ready
    (`start_s`) minus the moment the first answer had written it (`etape1_s`, else its end)."""
    refused = [r for r in records if start_refused(r.attempt, r.outcome)]
    first = session.start_calls[0] if session.start_calls else {}
    written = first.get("etape1_s") or first.get("fin_s")
    lost = None
    if session.start_s is not None:
        lost = round(max(0.0, session.start_s - written), 3) if refused and written else 0.0
    return {
        "refuse": bool(refused),
        "refus": len(refused),
        "reparations_code": list(session.header_fixes),
        "pret_s": session.start_s,
        "temps_perdu_s": lost,
    }


def refusals(records: list[CallRecord]) -> list[dict]:
    """C5: each answer refused, its type(s) and the first 3 errors of the validator (200
    characters each: messages of the validator, never the student's text)."""
    return [
        {
            "appel": r.attempt,
            "etape": r.step,
            "types": r.error_types,
            "erreurs": [m[:200] for m in r.error_messages[:3]],
        }
        for r in records
        if r.outcome in ("invalide", "illisible")
    ]


def generation_counts(records: list[CallRecord]) -> dict:
    """G1: what the generation of a lesson cost in refusals: answers refused (and their error
    types), fixes made by the code, escalations to the bigger model and their cost."""
    refused = [r for r in records if r.outcome in ("invalide", "illisible")]
    types: dict[str, int] = {}
    for r in refused:
        for t in filter(None, r.error_types.split(",")):
            types[t] = types.get(t, 0) + 1
    escalations = [r for r in records if r.role == "escalade"]
    return {
        "refused": len(refused),
        "refused_types": dict(sorted(types.items())),
        "fixes": sum(r.fixes for r in records),
        "repairs": sum(1 for r in records if "reprise" in r.attempt),
        "escalations": len(escalations),
        "escalation_cost_usd": round(sum(r.cost_usd for r in escalations), 6),
        # R5: elements (or figures) left out of steps kept for their layout
        "dropped": sum(len(r.dropped) for r in records),
        "dropped_steps": sorted({r.step for r in records if r.dropped}),
        "dropped_items": [f"{r.step}: {line}" for r in records for line in r.dropped],
    }


HEADER_FIX_MAX_TOKENS = 3000  # C5: the header alone (a plan of 12 steps is ≈ 800 tokens)


def _call_times(name: str, response: LLMResponse) -> dict:
    """C5: the times of a whole (not streamed) call of the start."""
    return {
        "appel": name,
        "premier_octet_s": round(response.ttft_s, 3),
        "fin_s": round(response.total_s, 3),
    }


# R5: elements of a figure left out at once (before any new call); more, or a whole figure,
# only at the last try of a model (instead of a repair call that failed again)
KEEP_AT_ONCE = 3


# R11: told with each repair of step 1 once its first beat was sent alone (and played)
def sent_kept(count: int) -> str:
    """F1: told with a repair: the beats already sent stay as they are."""
    which = "Le premier temps" if count == 1 else f"Les {count} premiers temps"
    return (
        f"{which} de cette étape (`beats[0]` à `beats[{count - 1}]`) sont déjà au tableau et "
        "déjà dits : ils restent tels quels. Ne les réécris pas et n'écris plus ce qu'ils "
        "écrivent ; les temps suivants continuent après eux."
    )


def short_beat(step: Step) -> bool:
    """F1: a beat with nothing said and nothing drawn is never sent alone."""
    beat = step.beats[-1] if step.beats else None
    return beat is None or (not (beat.say or "").strip() and not beat.do)


def _decoded_beat(beat: dict) -> dict:
    """F1: a beat of the forced format with its collapsed fields parsed back."""
    out = decode({"step": {"beats": [beat]}})
    try:
        found = out["step"]["beats"][0]
    except (KeyError, IndexError, TypeError):
        return beat
    return found if isinstance(found, dict) else beat


FIL_FIRST_KEPT = (
    "Le premier temps de cette étape (`beats[0]`) est déjà au tableau et déjà dit : il reste "
    "tel quel. Ne le réécris pas et n'écris plus ce qu'il écrit ; les temps suivants "
    "continuent après lui."
)


MINI_TITLES = {
    "question": "Ta question",
    "autrement": "Autrement",
    # A1: our wordings of the menu shown at a click on an element (identite-et-limites.md)
    "expliquer": "Explique-moi ça",
    "simple": "Encore plus simple",
    "exemple": "Montre un exemple",
}
APPROACHES = ("analogie", "schema", "exemple_chiffre", "petites_etapes")


def _split(
    step: Step, mini: str, cut: int | None, waiting: bool = False
) -> tuple[Step, Step] | None:
    """S13b: an `explain` step cut after its beat `cut` (the mini-step goes between): the head
    (same id) and the rest (`{mini}t`); None when there is no rest. R11 (essai du 10/12 18 h 28,
    point 72): a question step too, so that the answer is played at once (before, it came after
    the student's answer): the head is an explanation (its beats up to `cut`), the rest keeps
    the question; cut after its last beat, or while its question awaits the answer
    (`waiting`), the rest is « Revenons à la question. » and the question."""
    if step.question is not None:
        if waiting:
            cut = len(step.beats) - 1
        if cut is None or not 0 <= cut < len(step.beats):
            return None
    elif cut is None or step.kind != "explain" or not 0 <= cut < len(step.beats) - 1:
        return None
    beats = _dump(step)["beats"]
    now, later = _drawn_ids(beats[: cut + 1]), _drawn_ids(beats[cut + 1 :])
    if step.question is not None:
        later.add("question")
    # S13c: a declared overlap goes with the part that draws its last element (the beats only
    # refer to what is drawn already, so the overlaps are the only forward references)
    head_ov, tail_ov = [], []
    for ov in step.overlaps:
        (tail_ov if any(_drawn_in(ref, now, later) for ref in ov.ids) else head_ov).append(ov)
    head = step.model_copy(update={"beats": step.beats[: cut + 1], "overlaps": head_ov})
    rest = {"id": f"{mini}t", "beats": step.beats[cut + 1 :], "board": None, "overlaps": tail_ov}
    if step.question is not None:  # R11: the question goes with the rest
        head = head.model_copy(update={"kind": "explain", "question": None})
        if not rest["beats"]:
            rest["beats"] = [Beat(say=BACK_TO_QUESTION)]
    tail = step.model_copy(update=rest)
    return head, tail


BACK_TO_QUESTION = "Revenons à la question."


_MINI = _rx(r"^q\d+t?$")


def chained(session: FilSession, after: str) -> str:
    """R11 (essai du 10/12 18 h 28, point 72): `/suite` or a question about the step `after`
    while a mini-step (and the rest of the step it cut) was inserted after it meanwhile (the
    browser asked before the answer came): the last of them is the step being played. `after`
    itself otherwise (the usual check refuses any other step)."""
    ids = session.ids()
    if after not in ids or ids[-1] == after:
        return after
    later = ids[ids.index(after) + 1 :]
    return ids[-1] if all(_MINI.match(i) for i in later) else after


def _after(asked: str, after: str) -> dict:
    """R11: the step the answer comes after, told when it is not the one asked about."""
    return {"apres": after} if after != asked else {}


def _explained(session: FilSession, step_id: str) -> None:
    """A question step cut before its question (R4, R6) is an explanation in the plan too
    (R7: the plan of « Je participe » says `question`; the next steps are checked against it)."""
    assert session.header is not None
    plan = [
        p.model_copy(update={"kind": "explain"}) if p.id == step_id else p
        for p in session.header.plan
    ]
    session.header = session.header.model_copy(update={"plan": plan})


def cut_step(step: Step, cut: int | None) -> Step | None:
    """R4: the step stopped after its beat `cut` (an `explain` step: its question and solution
    go too); None when nothing is cut (no beat known, or the step ends there anyway)."""
    if cut is None or not 0 <= cut < len(step.beats):
        return None
    if cut == len(step.beats) - 1 and step.question is None:
        return None
    beats = _dump(step)["beats"]
    later = _drawn_ids(beats[cut + 1 :])
    if step.question is not None:
        later.add("question")
    now = _drawn_ids(beats[: cut + 1])
    kept = [ov for ov in step.overlaps if not any(_drawn_in(r, now, later) for r in ov.ids)]
    update = {"beats": step.beats[: cut + 1], "overlaps": kept, "kind": "explain"}
    return step.model_copy(update=update | {"question": None})


_rx = re.compile  # patterns only (no Python evaluation anywhere)


def board_number(session: FilSession, kept: list[PlanItem], after: str) -> int:
    """R9 (feedback 60): the number the board gives the step `after` (its section « N. … »):
    the number the code gave it, else its rank among the steps of the plan (mini-steps aside)."""
    ids = [p.id for p in kept]
    if is_mini(after) and after in ids:  # R27: a mini-step: the step it follows
        after = next((i for i in reversed(ids[: ids.index(after)]) if not is_mini(i)), after)
    if after in session.numbering:
        return session.numbering[after]
    steps = [p.id for p in kept if not is_mini(p.id)]
    return steps.index(after) + 1 if after in steps else len(steps)


def renumbered(step: Step, number: int) -> Step:
    """R4 (night test, point 39): the section titles of a step of a new programme carry its
    rank in that programme (« 1. L'idée du boosting »), not the one the model guessed."""
    beats = []
    changed = False
    for beat in step.beats:
        acts = []
        for act in beat.do:
            if getattr(act, "do", "") == "section":
                title = f"{number}. {unprefixed(act.title)}"[:80]  # R43: any list prefix
                if title != act.title:
                    act = act.model_copy(update={"title": title})
                    changed = True
            acts.append(act)
        beats.append(beat.model_copy(update={"do": acts}))
    return step.model_copy(update={"beats": beats}) if changed else step


def _drawn_ids(beats: list[dict]) -> set[str]:
    """The ids of the elements drawn in these beats (figure children included)."""
    out: set[str] = set()

    def walk(node: Any) -> None:
        if isinstance(node, dict):
            if isinstance(node.get("id"), str) and "type" in node:
                out.add(node["id"])
            for value in node.values():
                walk(value)
        elif isinstance(node, list):
            for value in node:
                walk(value)

    for beat in beats:
        for act in beat.get("do") or []:
            if act.get("do") == "draw":
                walk(act.get("el"))
    return out


def _drawn_in(ref: str, head: set[str], ids: set[str]) -> bool:
    """`ref` names one of the elements `ids`, a part of one (`tree.leaf`) or a piece of an
    engine or a symbol developed later (`tree_leaf`), and none of the elements `head`."""
    root = ref.split(".")[0]
    if root in ids:
        return True
    return root not in head and any(root.startswith(f"{i}_") for i in ids)


def _fits(split: tuple[Step, Step], mini: Step, header: Header, before: list[Step]) -> bool:
    """The rest of the step is valid after the mini-step (same elements, no clash)."""
    steps = [*before, split[0], mini, split[1]]
    return validate_step(_dump(split[1]), header, steps[:-1]).ok and not _refused(header, steps)


def _refused(header: Header, steps: list[Step]) -> list[Problem]:
    """S13o: what /scenario/preparer would refuse in these steps, sent as the browser does."""
    return preparation_problems(_dump(header), [_dump(s) for s in steps])


def board_error(step: Step) -> str:
    """S13o: an answer on an annex page writes while it is said: never a voice over an empty
    page (essai du 04/12). Its first beat writes, and at least half of its beats."""
    writes = [
        any(a.get("do") in ("draw", "section") for a in b.get("do", []))
        for b in _dump(step)["beats"]
    ]
    if writes and writes[0] and 2 * sum(writes) >= len(writes):
        return ""
    return (
        f"step `{step.id}` is shown on a page of its own: write on it while you speak "
        "(a `draw` in the first beat, and in at least half of the beats)"
    )


def _with_example(check):
    """R28 (retour 1): the check of a mini-step, then « at least one calculation written »."""

    def both(step: Step) -> str:
        return check(step) or demandes.example_error(step)

    return both


def _with_drawing(check):
    """R35: the check of a mini-step, then « at least one figure drawn », refused once only
    (then logged: never an answer lost for a drawing missing)."""
    refused: list[bool] = []

    def both(step: Step) -> str:
        if found := check(step):
            return found
        if (missing := forme.drawing_error(step)) and not refused:
            refused.append(True)
            return missing
        if missing:
            log.warning("mini-step %s explains without a figure (kept)", getattr(step, "id", ""))
        return ""

    return both


def other_error(step: Step) -> str:
    """S13b: « Autrement »: 2 to 5 beats, at least a figure or a number on the board."""
    count = len(step.beats)
    if not 2 <= count <= 5:
        return f"step `{step.id}` has {count} beat(s): « Autrement » has 2 to 5"
    drawn = [
        a.get("el") or {}
        for b in _dump(step)["beats"]
        for a in b.get("do", [])
        if a.get("do") == "draw"
    ]
    figure = any(el.get("type") not in ("text", "math", "list", None) for el in drawn)
    number = any(re.search(r"\d", json.dumps(el, ensure_ascii=False)) for el in drawn)
    if figure or number:
        return ""
    return f"step `{step.id}`: « Autrement » shows a figure or a worked example with numbers"


def approach_of(answer: str) -> str:
    """The approach the model says it took (`approche`), `autre` when unreadable."""
    try:
        raw, _ = extract_json_fixed(answer)
    except Exception:  # noqa: BLE001
        return "autre"
    found = str(raw.get("approche", "")) if isinstance(raw, dict) else ""
    return found if found in APPROACHES else "autre"


def _without_praise(step: Step) -> Step:
    """R2 (test of 10/12, point 33): a mini-step answers the student: its sentences never say
    « bonne question » (forbidden since I3; checked by the code, whatever the model wrote)."""
    from app.generation.judge import no_praise

    def clean(beats: list) -> list:
        out = []
        for beat in beats:
            said = no_praise(beat.say)
            out.append(beat.model_copy(update={"say": said}) if said and said != beat.say else beat)
        return out

    update: dict = {"beats": clean(step.beats)}
    # R25: nor a farewell written on the board (« Bon sport ! »)
    update["beats"] = [_board_without_farewell(beat) for beat in update["beats"]]
    if step.question is not None:
        update["question"] = step.question.model_copy(
            update={"solution": clean(step.question.solution)}
        )
    return step.model_copy(update=update)


def _board_without_farewell(beat):
    """R25: the texts and list items a mini-step writes, without a farewell sentence (a text
    made only of one is kept as it is: never an empty block)."""
    from app.generation.judge import no_praise

    acts, changed = [], False
    for act in beat.do or []:
        el = getattr(act, "el", None)
        kind = getattr(el, "type", "")
        if kind == "text" and (fixed := no_praise(el.text)) and fixed != el.text:
            act = act.model_copy(update={"el": el.model_copy(update={"text": fixed})})
            changed = True
        elif kind == "list":
            items = [no_praise(i) or i for i in el.items]
            if items != el.items:
                act = act.model_copy(update={"el": el.model_copy(update={"items": items})})
                changed = True
        acts.append(act)
    return beat.model_copy(update={"do": acts}) if changed else beat


def json_context(text: str, around: int = 80) -> str:
    """Q3: the place of a JSON error (« … at char 1141 ») shown in the answer, `⟦ici⟧` at it,
    for the repair to see what to mend; '' when the error has no place."""
    import json as _json

    first = max(0, text.find("{"))  # a code fence or a word before the object is skipped
    try:
        _json.loads(text[first:])
    except _json.JSONDecodeError as err:
        pos = first + err.pos
    except Exception:  # noqa: BLE001 - not a JSON error: nothing to show
        return ""
    else:
        return ""
    start, end = max(0, pos - around), min(len(text), pos + around)
    snippet = (text[start:pos] + "⟦ici⟧" + text[pos:end]).replace("\n", " ")
    return (
        f" ; around char {pos}: «{'…' if start else ''}{snippet}{'…' if end < len(text) else ''}»"
    )


RESULT_SAY = tournures.RESULT[0]  # Q10: one of `tournures.RESULT`, rotating


def _number_fr(value: float) -> str:
    """2.0 -> « 2 », 18000 -> « 18 000 », 25.2 -> « 25,2 » (French writing)."""
    text = f"{value:,.6f}".rstrip("0").rstrip(".")
    return text.replace(",", "\u202f").replace(".", ",")


# Q3 (bench of 12/12): the echo wrote the error of the solution, the raw value (« 5 m/s^2 »)
# or more decimals than asked (« 1 591,5 Hz » for « arrondi à l'unité »)
_ERROR_START = _rx(r"^\W*(?:on pourrait|erreur|pi[eè]ge|faux|attention|non\b|pas\b)", re.I)
_PLACES = {"l'unité": 0, "l’unité": 0, "dixième": 1, "centième": 2, "millième": 3}


def _rounding(question: Any) -> tuple[int | None, int | None]:
    """The rounding the question asks (decimals, or significant figures), else from its
    tolerance (tol 0.5: the unit, 0.05: the tenth)."""
    ask = question.ask.casefold()
    for word, places in _PLACES.items():
        if re.search(rf"\b(?:arrondie?s?|à|au)\s+(?:l[’']unité|{word})", ask) or (
            word in ask and "arrondi" in ask
        ):
            return places, None
    m = re.search(r"(\d)\s*chiffres?\s*significatifs?", ask)
    if m:
        return None, int(m.group(1))
    tol = question.answer.tol or 0
    if tol > 0:
        return max(0, math.ceil(-math.log10(2 * tol) - 1e-9)), None
    return None, None


def _rounded(question: Any) -> float:
    value = float(question.answer.value)
    places, figures = _rounding(question)
    if figures and value:
        places = max(0, figures - 1 - math.floor(math.log10(abs(value))))
    return round(value, places) if places is not None else value


def unit_text(unit: str | None) -> str:
    """« m/s^2 » → « m/s² », « kg*m » → « kg·m » (the unit as written by hand)."""
    if not unit:
        return ""
    sup = str.maketrans("0123456789-", "⁰¹²³⁴⁵⁶⁷⁸⁹⁻")
    unit = re.sub(r"\^\{?(-?\d+)\}?", lambda m: m.group(1).translate(sup), unit)
    return unit.replace("*", "·")


def _errors_of(question: Any) -> set[str]:
    """The elements of a solution that show the error (struck, crossed, circled, in red)."""
    out: set[str] = set()
    for beat in question.solution:
        for act in beat.do:
            kind = getattr(act, "do", "")
            if kind in ("strike", "erase"):
                out |= set(getattr(act, "ids", None) or [])
            elif kind in ("cross", "circle"):
                out.add(str(getattr(act, "id", "")).split(".")[0])
            el = getattr(act, "el", None)
            if kind == "draw" and str(getattr(el, "color", "") or "").upper() == "#C0392B":
                out.add(el.id)
    return out


def _solution_result(question: Any, wants: set[str]) -> dict | None:
    """The last line of the solution (a formula first, else a text) whose last number is the
    value (`wants`: its digits), never a line that shows the error."""
    errors = _errors_of(question)
    found: dict | None = None
    for beat in reversed(question.solution):
        for act in reversed(beat.do):
            if getattr(act, "do", "") != "draw":
                continue
            el = getattr(act, "el", None)
            kind = getattr(el, "type", "")
            if kind not in ("text", "math") or getattr(el, "id", "") in errors:
                continue
            text = getattr(el, "text", None) if kind == "text" else getattr(el, "tex", None)
            if not isinstance(text, str) or _digits(text) not in wants:
                continue
            if kind == "text" and (_ERROR_START.search(text) or "≠" in text):
                continue
            if kind == "math":
                return {"type": "math", "tex": text[:400]}
            found = found or {"type": "text", "text": text[:200]}
    return found


def _number_tex(value: float) -> str:
    return _number_fr(value).replace(",", "{,}").replace("\u202f", "\\,")


def result_line(question: Any) -> str:
    """R2: the line written under the calculation: the solution's last text that shows the
    value (« $I = 2\\,A$ »), else « Résultat : 2 A ». Q3: never a line of the error, the
    value rounded as asked, the unit written by hand (« m/s² »), the symbol asked when the
    question names one (« $u_1 = 4$ »)."""
    found = _number_result(question)
    return found["text"] if found["type"] == "text" else f"${found['tex']}$"


def _number_result(question: Any) -> dict:
    answer = question.answer
    value = _rounded(question)
    wants = {re.sub(r"\D", "", _number_fr(v)) for v in (value, float(answer.value))} - {""}
    found = _solution_result(question, wants)
    if found is not None:
        return found
    unit = f" {unit_text(answer.unit)}" if answer.unit else ""
    symbols = [c.strip() for c in re.findall(r"\$([^$]{1,16})\$", question.ask)]
    symbols = [c for c in symbols if re.fullmatch(r"[A-Za-z\\][\w\\{}^()',]*", c)]
    if len(symbols) == 1:
        return {
            "type": "text",
            "text": f"**Résultat :** ${symbols[0]} = {_number_tex(value)}${unit}",
        }
    return {"type": "text", "text": f"**Résultat :** {_number_fr(value)}{unit}"}


CHOICE_SAY = tournures.CHOICE[0]  # Q10: one of `tournures.CHOICE`, rotating


def _digits(text: str) -> str:
    numbers = re.findall(r"\d[\d\s\u202f{},.~\\]*", text)
    return re.sub(r"\D", "", numbers[-1]) if numbers else ""


def result_element(question: Any, el_id: str) -> dict:
    """R2: the text written under the calculation (`result_line`, Q3: a formula of the
    solution when there is one). R4: a right choice: the solution's last line (text or
    formula) that ends on the number of the choice (« ŷ = 7 + 0,5 × 3 = 8,5 »), else
    « Réponse : <the choice> ». Q3: never a line that shows the error."""
    if question.answer.type != "choice":
        return {"id": el_id, **_number_result(question)}
    choice = (question.choices or [""])[question.answer.index]
    want = _digits(choice)
    if want:
        found = _solution_result(question, {want})
        if found is not None:
            return (
                {"id": el_id, **found}
                if found["type"] == "math"
                else {
                    "type": "text",
                    "id": el_id,
                    "text": found["text"],
                }
            )
    shown = re.sub(r"^\s*[A-Fa-f]\s*[.)]\s*", "", choice).strip() or choice
    return {"type": "text", "id": el_id, "text": f"**Réponse :** {shown}"[:200]}


LETTERS = "ABCDEF"


def correct_answer(question: Any) -> tuple[str, str]:
    """R9 (feedback 59): the right answer of a question, as written on the board and as said
    (« **Bonne réponse :** C. Un vote », « la C »)."""
    answer = question.answer
    if answer.type == "choice":
        letter = LETTERS[answer.index] if answer.index < len(LETTERS) else str(answer.index + 1)
        choice = (question.choices or [""])[answer.index]
        shown = re.sub(r"^\s*[A-Fa-f]\s*[.)]\s*", "", choice).strip() or choice
        return f"**Bonne réponse :** {letter}. {shown}"[:200], f"la {letter}"
    if answer.type == "number":
        value = _number_fr(answer.value)
        unit = f" {answer.unit}" if answer.unit else ""
        return f"**Bonne réponse :** {value}{unit}"[:200], f"{value}{unit}"
    if answer.type == "expr":
        shown = str(answer.value).replace("**", "^").replace("*", "×")
        return f"**Bonne réponse :** {shown}"[:200], ""
    return f"**Bonne réponse :** {answer.criteria[0]}"[:200], ""


def _explanation(question: Any) -> str:
    """R9: one sentence that says why (the solution's first sentence, else the first hint),
    without board marks."""
    from app.generation.judge import sentences

    for text in [*(b.say for b in question.solution), *question.hints]:
        plain = re.sub(r"\$[^$]*\$|\*", "", text or "")
        plain = re.sub(r"\s+", " ", plain).strip()
        for sentence in sentences(plain):
            if len(sentence) >= 12:
                return sentence[:220]
    return ""


def wrong_answered(session: FilSession, after: str) -> bool:
    """R9: the last answer the student gave at `after` was wrong (a wrong choice, an answer
    judged « faux »)."""
    answers = [e for e in session.events if e.step == after and e.kind == "reponse"]
    if not answers:
        return False
    last = answers[-1]
    return last.correct is False or (last.correct is None and last.verdict == "faux")


def correction_beat(
    question: Any, after: str, explain: bool = True, earlier: list[str] | None = None
) -> dict:
    """R9 (feedback 59): after a wrong answer, the next step starts by writing the question
    again (its « À toi » box went away with the step) and the right answer under it, with one
    sentence of explanation said. Written by the code, no call. Q5: `explain` false when the
    step holds the take-up of the error (it says why, from the student's own answer: the
    solution's first sentence often refutes another error)."""
    written, said = correct_answer(question)
    ask = re.sub(r"\s+", " ", question.ask).strip()
    lines = [
        {"do": "draw", "el": {"type": "text", "id": f"cq_{after}", "text": ask[:200]}},
        {"do": "draw", "el": {"type": "text", "id": f"res_{after}", "text": written}},
    ]
    # Q10: `earlier` (the sentences said so far): the first sentence rotates
    group = tournures.CORRECTION if said else tournures.CORRECTION_BARE
    first = tournures.pick(group, earlier or []).format(said=said)
    why = _explanation(question) if explain else ""
    say = f"{first} {why}".strip() if why and why not in first else first
    return {"say": say[:300], "do": lines}


def _with_result(session: FilSession, after: str, step: Step) -> Step:
    """R2 (test of 10/12, point 32): a number found right in the « À toi » box, its solution
    not shown: the next step starts by writing the result under the calculation (a beat
    written by the code, no call; the expected value is already known). Kept in the step
    prepared (its voice and its commit say the same)."""
    asked = session.find_step(after)
    question = asked.question if asked is not None else None
    # R4 (night test, point 40): a choice clicked right too (QCM, question with choices)
    if question is None:
        return step
    el_id = f"res_{after}"
    if el_id in json.dumps(_dump(step.beats[0])):
        return step
    # Q4: the result of a sub-question's last step is boxed when the code writes it
    head = getattr(session, "header", None)
    request = getattr(session, "request", None)
    final = head is not None and head.mode == "exercise" and request is not None
    final = final and after in structure.final_steps(head.plan, request.statement)
    final = final or after in practice_finals(session)  # X1: the practice's result boxed
    box = [{"do": "box", "id": el_id}] if final else []
    taken_up = _taken_up(step)
    if wrong_answered(session, after):
        # R9 (feedback 59): a wrong answer is corrected on the board before going on
        fixed = correction_beat(
            question,
            after,
            explain=not taken_up,
            earlier=tournures.said_in(getattr(session, "steps", None) or []),
        )
        fixed["do"] = [*fixed["do"], *box]
        beat = type(step.beats[0]).model_validate(fixed)
        return _kept(session, after, step.model_copy(update={"beats": [beat, *step.beats]}))
    if question.answer.type not in ("number", "choice"):
        return step
    here = [e for e in session.events if e.step == after]
    right = any(e.kind == "reponse" and e.correct for e in here)
    shown = any(e.kind == "solution" for e in here)
    if not right or shown:
        return step
    answers = [e for e in here if e.kind == "reponse"]
    first_time = (
        bool(answers)
        and bool(answers[0].correct)
        and not any(e.kind in ("indice", "ne_sais_pas") for e in here)
    )
    # Q5 (point 5): a short validation; the result written only when nothing shows it yet
    # (never copied under a result the step writes, never a method chosen in a QCM)
    method = getattr(question, "genre", None) == "methode"
    # Q6 (point 7): never written again when the same result is already boxed on the board
    if method or _result_written(question, step) or _boxed_on_board(session, question):
        said = tournures.said_in(
            getattr(session, "steps", None) or []
        )  # Q10: never the same twice in a row
        say = tournures.pick(tournures.FIRST if first_time else tournures.HELPED, said)
        beat = type(step.beats[0]).model_validate({"say": say})
        return _kept(session, after, step.model_copy(update={"beats": [beat, *step.beats]}))
    el = result_element(question, el_id)
    number = question.answer.type == "number"
    group = tournures.RESULT if number else tournures.CHOICE
    if first_time:
        group = tournures.FIRST_RESULT if number else tournures.FIRST_CHOICE
    say = tournures.pick(
        group, tournures.said_in(getattr(session, "steps", None) or [])
    )  # Q10: rotating
    beat = type(step.beats[0]).model_validate({"say": say, "do": [{"do": "draw", "el": el}, *box]})
    return _kept(session, after, step.model_copy(update={"beats": [beat, *step.beats]}))


# Q5 (point 5): right first time, a short validation (and the result when nothing shows it)
# Q10: the first variant of each group of `tournures`; the sentence said rotates (`tournures.pick`)
FIRST_SAY = tournures.FIRST[0]
HELPED_SAY = tournures.HELPED[0]
FIRST_RESULT_SAY = tournures.FIRST_RESULT[0]
FIRST_CHOICE_SAY = tournures.FIRST_CHOICE[0]


def _taken_up(step: Step) -> bool:
    """Q5: the step starts with a take-up of the error (its elements `rp_…`, or its first
    sentence quoting the answer)."""
    head = _dump(step.beats[0]) if step.beats else {}
    text = json.dumps(head, ensure_ascii=False)
    return '"rp_' in text or "tu as répondu" in text.casefold()


def _result_written(question: Any, step: Step) -> bool:
    """Q5 (point 5): the step already writes the result of `question` (its value's digits, or
    the words of the right choice) in its first beats: the code copies nothing under it."""
    if question.answer.type == "number":
        wants = {
            re.sub(r"\D", "", _number_fr(v)) for v in (_rounded(question), question.answer.value)
        }
        wants -= {""}
        if not wants:
            return False
    else:
        choice = (question.choices or [""])[question.answer.index]
        want_words = controls.keywords(re.sub(r"^\s*[A-Fa-f]\s*[.)]\s*", "", choice))
        if not want_words:
            return False
    for beat in step.beats[:2]:
        for act in beat.do:
            el = getattr(act, "el", None)
            if getattr(act, "do", "") != "draw" or el is None:
                continue
            text = getattr(el, "text", None) or getattr(el, "tex", None)
            if not isinstance(text, str):
                continue
            if question.answer.type == "number":
                if _digits(text) in wants:
                    return True
            elif want_words <= controls.keywords(text):
                return True
    return False


def _boxed_on_board(session: FilSession, question: Any) -> bool:
    """Q6 (point 7): the result of `question` is already boxed on the board, the same (its
    value's digits, or the words of the right choice), in the beats of the steps played."""
    if question.answer.type == "number":
        wants = {
            re.sub(r"\D", "", _number_fr(v)) for v in (_rounded(question), question.answer.value)
        } - {""}
        want_words: set[str] = set()
    else:
        wants = set()
        choice = (question.choices or [""])[question.answer.index]
        want_words = controls.keywords(re.sub(r"^\s*[A-Fa-f]\s*[.)]\s*", "", choice))
    if not wants and not want_words:
        return False
    for st in getattr(session, "steps", None) or []:
        raw = _dump(st)
        beats = [b for b in raw.get("beats") or [] if isinstance(b, dict)]
        boxed = {
            str(a.get("id"))
            for b in beats
            for a in b.get("do") or []
            if isinstance(a, dict) and a.get("do") == "box"
        }
        for b in beats:
            for a in b.get("do") or []:
                el = a.get("el") if isinstance(a, dict) and a.get("do") == "draw" else None
                if not isinstance(el, dict) or str(el.get("id")) not in boxed:
                    continue
                text = el.get("tex") or el.get("text")
                if not isinstance(text, str):
                    continue
                if wants and _digits(text) in wants:
                    return True
                if want_words and want_words <= controls.keywords(text):
                    return True
    return False


def _kept(session: FilSession, after: str, step: Step) -> Step:
    """The step with the beat written by the code, kept in the step prepared (its voice and
    its commit say the same)."""
    written = session.written.get(after)
    if written is not None and written.task.done() and not written.task.cancelled():
        _, header, user, text = written.task.result()
        done = asyncio.get_running_loop().create_future()
        done.set_result((step, header, user, text))
        # Q5: the step prepared before a take-up stays its base (a later wrong answer)
        session.written[after] = Written(written.signature, done, written.rev, None, written.base)
    return step


def _with_minis(task: asyncio.Task, session: FilSession) -> asyncio.Task:
    """S13: a step prepared before a mini-step was inserted: its header (plan) gets the
    mini-steps of the lesson back when it is played."""

    async def patched():
        step, header, user, text = await task
        current = session.header
        if current is None:
            return step, header, user, text
        ids = [p.id for p in header.plan]
        plan = list(header.plan)
        for i, item in enumerate(current.plan):
            if item.id in ids or not is_mini(item.id):
                continue
            prev = current.plan[i - 1].id if i else ""
            at = next((k + 1 for k, p in enumerate(plan) if p.id == prev), len(plan))
            plan.insert(at, item)
            ids.insert(at, item.id)
        return step, header.model_copy(update={"plan": plan}), user, text

    return asyncio.ensure_future(patched())


def event_of(raw: dict) -> Event:
    return Event(
        step=str(raw.get("step", ""))[:40],
        kind=raw.get("kind", "reponse"),
        text=str(raw.get("text", ""))[:1000],
        correct=raw.get("correct"),
        verdict=raw.get("verdict"),
        reply=str(raw.get("reply", "") or "")[:600],
    )


def describe(events: list[Event]) -> str:
    """What the student did, one line per step, for the next call (texts are data)."""
    by_step: dict[str, list[str]] = {}
    hints: dict[str, int] = {}
    for e in events:
        said = json.dumps(e.text, ensure_ascii=False)
        if e.kind == "indice":
            hints[e.step] = hints.get(e.step, 0) + 1
            line = f"indice {hints[e.step]} vu"
        elif e.kind == "reponse":
            verdict = {
                "juste": "juste",
                "presque": "presque juste",
                "faux": "fausse",
                "hors_sujet": "hors sujet",
            }.get(e.verdict or "", {True: "juste", False: "fausse", None: "non jugée"}[e.correct])
            line = f"réponse {said} ({verdict})"
        elif e.kind == "ne_sais_pas":
            line = "« Je ne sais pas »"
        elif e.kind == "solution":
            line = "solution montrée"
        elif e.kind == "intervention":
            answer = json.dumps(e.reply, ensure_ascii=False)
            line = f"intervention de l'élève : {said} ; le tuteur a répondu : {answer}"
        else:
            line = f"question posée : {said}"
        by_step.setdefault(e.step, []).append(line)
    return "\n".join(f"- {s} : " + " ; ".join(ls) for s, ls in by_step.items())


def _programme_ids(session: FilSession) -> list[str]:
    """T4: the elements of every « Au programme » on the board (lists and their titles): the
    player's `g_prog` and its title, then each new list and the title the code wrote for it."""
    out: list[str] = []
    written = json.dumps([_dump(st) for st in session.steps], ensure_ascii=False)
    for list_id, _ in session.programme:
        if list_id == "g_prog":
            out += ["g_prog_t", "g_prog"]
            continue
        heads = [h for h in (f"{list_id}_t", f"{list_id}_n") if f'"{h}"' in written]
        out += [*heads, list_id]
    return out


# --- X1: the practice exercise at the end of the board -----------------------------------------

PRACTICE_LABEL = "Entraînement"
PRACTICE_SECTION = "à toi de jouer"
# (title, kind, genre) of each step of a practice exercise: the structure of Q4 (a question of
# method, the student computes, the result boxed, « À retenir »)
PRACTICE_STEPS: tuple[tuple[str, str, str | None], ...] = (
    ("l'énoncé", "explain", None),
    ("on fait quoi ?", "question", "methode"),
    ("à toi le calcul", "question", "calcul"),
    ("à retenir", "explain", None),
)


def practice_of(session: Any, step_id: str) -> dict | None:
    """X1: the practice exercise the step `step_id` belongs to, None when it is none."""
    for done in getattr(session, "practice", None) or []:
        if step_id in done["ids"]:
            return done
    return None


def practice_finals(session: Any) -> set[str]:
    """X1: the step where the student computes the practice's result (boxed when written)."""
    return {p["ids"][2] for p in getattr(session, "practice", None) or [] if len(p["ids"]) > 2}


def practice_zone(session: Any, expect: str, step: Step) -> Step:
    """X1: the first step of a practice exercise starts on a blank zone of the board, under
    everything written (never over it): its first section opens it (`Section.blank`); a step
    that does not start with a section gets one, written by the code. Cahier layout only."""
    done = practice_of(session, expect)
    header = getattr(session, "header", None)
    if done is None or done["ids"][0] != expect or getattr(header, "layout", "") != "cahier":
        return step
    first = step.beats[0]
    acts = list(first.do)
    if acts and isinstance(acts[0], Section):
        if acts[0].blank:
            return step
        acts[0] = acts[0].model_copy(update={"blank": True})
    else:
        title = done["title"]
        if expect in getattr(session, "numbering", {}):
            title = f"{session.numbering[expect]}. {title}"
        acts.insert(0, Section(do="section", title=title[:80], blank=True))
    beat = first.model_copy(update={"do": acts})
    return step.model_copy(update={"beats": [beat, *step.beats[1:]]})
