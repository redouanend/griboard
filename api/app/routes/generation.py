"""POST /generation/lecon: progressive generation of a lesson, as server-sent events.

Events (see app/generation/progressive.py): `wait` (place in the queue), `header`, `step`,
`plan` (a step removed), `end`. One generation at a time per student (409 otherwise).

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
