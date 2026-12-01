"""POST /generation/lecon: progressive generation of a lesson, as server-sent events.

Events (see app/generation/progressive.py): `wait` (place in the queue), `header`, `step`,
`plan` (a step removed), `end`. One generation at a time per student (409 otherwise).

S08k, lesson « au fil »: POST /generation/fil (SSE: `session`, `wait`, `header`, `step`, `end`)
writes the header and step 1; POST /generation/fil/{id}/suite (JSON) the step after `after`
(asked when `after` starts playing, asked again once the student answered: the same step, or a
new one when the answer changed the game); POST /generation/fil/{id}/question a mini-step.
Sessions live in this process (FIL_SESSIONS_MAX, idle for FIL_TTL_S: dropped).

Models: GENERATION_MODE of .env. "simple": ROLE_SCENARIO alone; "cascade": ROLE_SCENARIO, then
ROLE_ESCALADE when CASCADE_MODE is not "non"; "duo" (S08c): ROLE_ARCHITECTE writes the scene
plan, ROLE_EXECUTANT the JSON (DUO_STRATEGIE), same events.
LLM_PROVIDER=registre calls the providers of the registry; any other value (fake, simule)
serves every model with that provider (development without keys).
"""

import logging
from functools import lru_cache
from typing import Any, Literal

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from app.config import Settings, get_settings
from app.generation.duo import DuoGenerator
from app.generation.fil import (
    FilError,
    FilGenerator,
    FilRequestError,
    FilSession,
    event_of,
)
from app.generation.journal import CallRecord, Journal, MemoryJournal
from app.generation.progressive import ProgressiveGenerator, ResumeInvalid, check_resume, sse
from app.generation.prompts import LessonRequest
from app.generation.queue import StudentBusy, StudentSlots
from app.providers.llm import get_llm
from app.providers.registry import ModelSpec, get_registry

router = APIRouter(prefix="/generation", tags=["generation"])
log = logging.getLogger(__name__)


class LessonBody(BaseModel):
    statement: str = Field(min_length=1, max_length=20000)
    mode: Literal["exercise", "notion", "exam"] = "exercise"
    level: str = Field(default="lycée", max_length=40)
    stops: Literal["guide", "explique"] = "explique"
    lang: str = Field(default="fr", pattern=r"^[a-z]{2}$")
    student: str = Field(default="anonyme", max_length=64)
    # S08j « Réessayer la suite »: the header and steps of a lesson that stopped early
    resume: dict[str, Any] | None = None


class SafeJournal:
    """A journal failure is logged and never breaks a lesson."""

    def __init__(self, inner: Journal) -> None:
        self.inner = inner

    async def add(self, record: CallRecord) -> None:
        try:
            await self.inner.add(record)
        except Exception:  # noqa: BLE001
            log.exception("journal: cannot write the call record")


@lru_cache
def _slots(per_student: int) -> StudentSlots:
    return StudentSlots(per_student)


def chain_for(settings: Settings) -> list[ModelSpec]:
    registry = get_registry(settings)
    names = list(registry.chain(settings.role_scenario))
    simple = settings.generation_mode == "simple"
    if not simple and settings.cascade_mode != "non" and settings.role_escalade not in names:
        names.append(settings.role_escalade)
    return [registry.get(n) for n in names]


def journal_for(settings: Settings) -> Journal:
    if settings.database_url:
        from app.db import get_sessionmaker
        from app.generation.journal import DbJournal

        return SafeJournal(DbJournal(get_sessionmaker()))
    return MemoryJournal()


def generator_for(settings: Settings) -> ProgressiveGenerator | DuoGenerator:
    override = settings.llm_provider.strip().lower()

    def llm_for(spec: ModelSpec):
        return get_llm(provider=spec.provider if override == "registre" else override)

    if settings.generation_mode == "duo":
        registry = get_registry(settings)
        return DuoGenerator(
            registry.get(settings.role_architecte),
            registry.get(settings.role_executant),
            llm_for=llm_for,
            journal=journal_for(settings),
            max_repairs=settings.max_reprises,
            strategy=settings.duo_strategie,
        )
    if settings.generation_mode not in ("simple", "cascade"):
        raise ValueError(f"GENERATION_MODE: unknown mode {settings.generation_mode!r}")
    return ProgressiveGenerator(
        chain_for(settings),
        llm_for=llm_for,
        journal=journal_for(settings),
        max_repairs=settings.max_reprises,
    )


@router.post("/lecon")
async def lesson(body: LessonBody) -> StreamingResponse:
    settings = get_settings()
    request = LessonRequest(body.statement, body.mode, body.level, body.stops, body.lang)
    slots = _slots(settings.generations_per_student)
    if slots.running.get(body.student, 0) >= slots.per_student:
        raise HTTPException(409, "Une leçon est déjà en cours d'écriture pour toi.")
    generator = generator_for(settings)
    resume = None
    if body.resume is not None:
        if not isinstance(generator, ProgressiveGenerator):
            raise HTTPException(422, "La reprise n'existe pas en mode duo.")
        try:
            resume = check_resume(body.resume)
        except ResumeInvalid as err:
            raise HTTPException(422, str(err)) from err
    extra = {"resume": resume} if resume else {}

    async def stream():
        try:
            async with slots.hold(body.student):
                async for event in generator.events(request, **extra):
                    yield sse(event)
        except StudentBusy:
            yield sse({"type": "end", "status": "echec", "reason": "busy"})

    return StreamingResponse(stream(), media_type="text/event-stream")


# --- S08k: lesson « au fil » ---------------------------------------------------------------

FIL_TTL_S = 3600.0
FIL_SESSIONS_MAX = 500


class FilBody(LessonBody):
    fil_mode: Literal["interactif", "expose"] = "interactif"


class FilEvent(BaseModel):
    step: str = Field(max_length=40)
    kind: Literal["reponse", "ne_sais_pas", "indice", "solution", "question"]
    text: str = Field(default="", max_length=1000)
    correct: bool | None = None


class SuiteBody(BaseModel):
    after: str = Field(max_length=40)
    events: list[FilEvent] = Field(default_factory=list, max_length=200)
    mode: Literal["interactif", "expose"] | None = None


class QuestionBody(BaseModel):
    after: str = Field(max_length=40)
    text: str = Field(min_length=1, max_length=1000)
    events: list[FilEvent] = Field(default_factory=list, max_length=200)


_FIL: dict[str, tuple[FilSession, FilGenerator]] = {}


def fil_generator_for(settings: Settings) -> FilGenerator:
    override = settings.llm_provider.strip().lower()

    def llm_for(spec: ModelSpec):
        return get_llm(provider=spec.provider if override == "registre" else override)

    registry = get_registry(settings)
    main = registry.get(settings.role_scenario)
    backup = registry.get(settings.role_escalade)
    return FilGenerator(
        main,
        backup if backup.name != main.name else None,
        llm_for=llm_for,
        journal=journal_for(settings),
        max_repairs=settings.max_reprises,
    )


def _forget_old() -> None:
    import time

    now = time.monotonic()
    for key, (session, _) in list(_FIL.items()):
        if now - session.last_used > FIL_TTL_S:
            _FIL.pop(key, None)
    while len(_FIL) >= FIL_SESSIONS_MAX:
        _FIL.pop(next(iter(_FIL)))


def _fil(session_id: str) -> tuple[FilSession, FilGenerator]:
    found = _FIL.get(session_id)
    if found is None:
        raise HTTPException(404, "Leçon inconnue ou expirée.")
    return found


@router.post("/fil")
async def fil_start(body: FilBody) -> StreamingResponse:
    settings = get_settings()
    request = LessonRequest(body.statement, body.mode, body.level, body.stops, body.lang)
    slots = _slots(settings.generations_per_student)
    if slots.running.get(body.student, 0) >= slots.per_student:
        raise HTTPException(409, "Une leçon est déjà en cours d'écriture pour toi.")
    generator = fil_generator_for(settings)
    session = FilSession(request, body.fil_mode)
    _forget_old()
    _FIL[session.id] = (session, generator)

    async def stream():
        yield sse({"type": "session", "id": session.id, "mode": session.mode})
        try:
            async with slots.hold(body.student):
                async for event in generator.start(session):
                    yield sse(event)
        except StudentBusy:
            yield sse({"type": "end", "status": "echec", "reason": "busy"})

    return StreamingResponse(stream(), media_type="text/event-stream")


@router.post("/fil/{session_id}/suite")
async def fil_next(session_id: str, body: SuiteBody) -> dict:
    session, generator = _fil(session_id)
    events = [event_of(e.model_dump()) for e in body.events]
    try:
        return await generator.next_step(session, body.after, events, body.mode)
    except FilRequestError as err:
        raise HTTPException(422, str(err)) from err
    except FilError as err:
        return {"type": "error", "reason": str(err)}


@router.post("/fil/{session_id}/question")
async def fil_question(session_id: str, body: QuestionBody) -> dict:
    session, generator = _fil(session_id)
    events = [event_of(e.model_dump()) for e in body.events]
    try:
        return await generator.ask(session, body.after, body.text, events)
    except FilRequestError as err:
        raise HTTPException(422, str(err)) from err
