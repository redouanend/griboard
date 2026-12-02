"""POST /generation/lecon: progressive generation of a lesson, as server-sent events.

Events (see app/generation/progressive.py): `wait` (place in the queue), `header`, `step`,
`plan` (a step removed), `end`. One generation at a time per student (409 otherwise).

S08k, lesson « au fil »: POST /generation/fil (SSE: `session`, `wait`, `header`, `step`, `end`)
writes the header and step 1; POST /generation/fil/{id}/suite (JSON) the step after `after`
(asked when `after` starts playing, asked again once the student answered: the same step, or a
new one when the answer changed the game); POST /generation/fil/{id}/question a mini-step.
Sessions live in this process (FIL_SESSIONS_MAX, idle for FIL_TTL_S: dropped).

S11c, the voice: each step written (start, next, question) has its beats said in background
(`app/voice/lesson.py`, voice `voix` of the start, default VOIX_LECON), unless the « Voix »
setting is off (`voix_active`, at the start and on each /suite). GET /generation/fil/{id}/voix/
{step} gives the audio of each beat (waits for it); GET /generation/fil/{id}/cout the text and
voice cost of the lesson. TTS_PROVIDER=registre calls the voice's provider; any other value
(fake) serves every voice with that provider.

Models: GENERATION_MODE of .env. "simple": ROLE_SCENARIO alone; "cascade": ROLE_SCENARIO, then
ROLE_ESCALADE when CASCADE_MODE is not "non"; "duo" (S08c): ROLE_ARCHITECTE writes the scene
plan, ROLE_EXECUTANT the JSON (DUO_STRATEGIE), same events.
LLM_PROVIDER=registre calls the providers of the registry; any other value (fake, simule)
serves every model with that provider (development without keys).
"""

import logging
from functools import lru_cache
from pathlib import Path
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
from app.providers.tts import get_tts
from app.providers.voices import get_voices
from app.voice.lesson import (
    DEFAULT_CACHE_DIR,
    DbCacheIndex,
    LessonVoice,
    MemoryTtsJournal,
    VoiceCache,
)
from app.voice.tutors import Tutor, get_tutors, next_text, pick, plan_text, statement_texts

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
    # S11c: the voice of the lesson (registry name; None: VOIX_LECON) and the « Voix » setting
    voix: str | None = Field(default=None, max_length=48)
    voix_active: bool = True
    # S11d: the tutor (registry id; None: the default one); `voix`, when given, wins
    tuteur: str | None = Field(default=None, max_length=24)


class TutorBody(BaseModel):
    tuteur: str = Field(min_length=1, max_length=24)


class FilEvent(BaseModel):
    step: str = Field(max_length=40)
    kind: Literal["reponse", "ne_sais_pas", "indice", "solution", "question"]
    text: str = Field(default="", max_length=1000)
    correct: bool | None = None


class SuiteBody(BaseModel):
    after: str = Field(max_length=40)
    events: list[FilEvent] = Field(default_factory=list, max_length=200)
    mode: Literal["interactif", "expose"] | None = None
    voix_active: bool | None = None  # S11c: the « Voix » setting changed (next steps)


class QuestionBody(BaseModel):
    after: str = Field(max_length=40)
    text: str = Field(min_length=1, max_length=1000)
    events: list[FilEvent] = Field(default_factory=list, max_length=200)


_FIL: dict[str, tuple[FilSession, FilGenerator]] = {}
_VOICE: dict[str, LessonVoice] = {}
_CACHES: dict[str, VoiceCache] = {}


def voice_cache(settings: Settings) -> VoiceCache:
    """One cache per folder and process (so that the same text said at once is said once)."""
    folder = settings.voix_cache_dir or str(DEFAULT_CACHE_DIR)
    if folder not in _CACHES:
        index = None
        if settings.database_url:
            from app.db import get_sessionmaker

            index = DbCacheIndex(get_sessionmaker())
        _CACHES[folder] = VoiceCache(Path(folder), index)
    return _CACHES[folder]


def lesson_voice(
    settings: Settings, name: str | None, lesson: str, student: str, enabled: bool
) -> LessonVoice:
    name = name or settings.voix_lecon
    spec = get_voices(settings).get(name)
    if spec is None:
        raise HTTPException(422, f"Voix inconnue : {name!r}.")
    override = settings.tts_provider.strip().lower()
    tts = get_tts(provider=spec.provider if override == "registre" else override)
    if settings.database_url:
        from app.db import get_sessionmaker
        from app.voice.journal import TtsDbJournal

        journal = TtsDbJournal(get_sessionmaker())
    else:
        journal = MemoryTtsJournal()
    student = "" if student == "anonyme" else student
    return LessonVoice(spec, tts, voice_cache(settings), journal, lesson, student, enabled)


def tutor_for(settings: Settings, tutor_id: str | None) -> Tutor:
    tutor = get_tutors(settings).get(tutor_id)
    if tutor is None:
        raise HTTPException(422, f"Tuteur inconnu : {tutor_id!r}.")
    return tutor


def tutor_voice(settings: Settings, tutor: Tutor) -> str:
    """The tutor's voice, VOIX_LECON when it is missing from voix.toml."""
    return tutor.voice if tutor.voice in get_voices(settings) else settings.voix_lecon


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
            _VOICE.pop(key, None)
    while len(_FIL) >= FIL_SESSIONS_MAX:
        _VOICE.pop(next(iter(_FIL)), None)
        _FIL.pop(next(iter(_FIL)))


def _say(session_id: str, answer: dict) -> dict:
    """S11c: the step of an answer starts being said (when the voice is on)."""
    voice = _VOICE.get(session_id)
    if voice is not None and answer.get("type") == "step":
        voice.prepare(answer["step"], _announce(session_id, answer["step"]))
    return answer


def _announce(session_id: str, step: dict) -> str:
    """S11f: « Étape suivante : … » said before a step of the plan, the first one excepted
    (the player plays it only when the step opens a section and the lesson has its
    « Au programme »)."""
    found = _FIL.get(session_id)
    step_id = str(step.get("id", ""))
    if found is None or found[0].header is None:
        return ""
    plan = [p for p in found[0].header.plan if not _mini_id(p.id)]
    rank = next((i for i, p in enumerate(plan) if p.id == step_id), -1)
    return next_text(plan[rank].title) if rank > 0 else ""


def _mini_id(step_id: str) -> bool:
    return step_id[:1] == "q" and step_id[1:].isdigit()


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
    tutor = tutor_for(settings, body.tuteur)
    generator = fil_generator_for(settings)
    generator.tone = tutor.tone()  # S11d
    session = FilSession(request, body.fil_mode)
    name = body.voix or tutor_voice(settings, tutor)
    voice = lesson_voice(settings, name, session.id, body.student, body.voix_active)
    _forget_old()
    _FIL[session.id] = (session, generator)
    _VOICE[session.id] = voice
    # S11d: the spoken start while step 1 is written: « Voyons ça… », the statement
    voyons = tutor.relances["voyons"][pick(len(tutor.relances["voyons"]), None)]
    voice.start(voyons, statement_texts(body.statement, tutor))
    hello = {
        "type": "session",
        "id": session.id,
        "mode": session.mode,
        "voice": {
            "name": voice.spec.name,
            "active": voice.enabled,
            "pause": settings.voix_pause_s,
            "step_pause": settings.voix_pause_etape_s,
        },
        "tutor": tutor.public(),
    }

    async def stream():
        yield sse(hello)
        try:
            async with slots.hold(body.student):
                async for event in generator.start(session):
                    if event.get("type") == "header":  # S11d: the plan announced
                        voice.announce(plan_text([p["title"] for p in event["header"]["plan"]]))
                    yield sse(_say(session.id, event))
        except StudentBusy:
            yield sse({"type": "end", "status": "echec", "reason": "busy"})

    return StreamingResponse(stream(), media_type="text/event-stream")


@router.post("/fil/{session_id}/suite")
async def fil_next(session_id: str, body: SuiteBody) -> dict:
    session, generator = _fil(session_id)
    events = [event_of(e.model_dump()) for e in body.events]
    voice = _VOICE.get(session_id)
    if voice is not None and body.voix_active is not None:
        voice.enabled = body.voix_active
    try:
        return _say(session_id, await generator.next_step(session, body.after, events, body.mode))
    except FilRequestError as err:
        raise HTTPException(422, str(err)) from err
    except FilError as err:
        return {"type": "error", "reason": str(err)}


@router.post("/fil/{session_id}/tuteur")
async def fil_tutor(session_id: str, body: TutorBody) -> dict:
    """S11d: another tutor during the lesson. The voice changes for the next beats (the steps
    already written are said again with it, texts unchanged: ask their voice again); the tone
    from the next step written."""
    _, generator = _fil(session_id)
    settings = get_settings()
    tutor = tutor_for(settings, body.tuteur)
    generator.tone = tutor.tone()
    voice = _VOICE.get(session_id)
    if voice is not None:
        spec = get_voices(settings).get(tutor_voice(settings, tutor))
        if spec is not None:
            voice.switch(spec)
    return {"type": "tutor", "tutor": tutor.public(), "voice": voice.spec.name if voice else ""}


@router.post("/fil/{session_id}/question")
async def fil_question(session_id: str, body: QuestionBody) -> dict:
    session, generator = _fil(session_id)
    events = [event_of(e.model_dump()) for e in body.events]
    try:
        return _say(session_id, await generator.ask(session, body.after, body.text, events))
    except FilRequestError as err:
        raise HTTPException(422, str(err)) from err


@router.get("/fil/{session_id}/voix/{step_id}")
async def fil_voice(session_id: str, step_id: str) -> dict:
    """S11c: the audio of each beat of a step (waits for the synthesis). `beats` and
    `solution`: one entry per beat, {"url", "duration", "words"} or null (beat without sound).
    `{"type": "none"}`: the step was not said (voice off)."""
    _fil(session_id)
    voice = _VOICE.get(session_id)
    found = await voice.step_voice(step_id[:40]) if voice is not None else None
    if found is None:
        return {"type": "none", "step": step_id[:40]}
    return {"type": "voice", **found}


@router.get("/fil/{session_id}/cout")
async def fil_cost(session_id: str) -> dict:
    """S11c: the cost of the lesson so far, text and voice (base of the cost per student)."""
    session, generator = _fil(session_id)
    out = generator.summary(session)
    voice = _VOICE.get(session_id)
    if voice is not None:
        out |= voice.summary()
    out["text_cost_usd"] = out["cost_usd"]
    out["total_cost_usd"] = round(out["cost_usd"] + out.get("voice_cost_usd", 0.0), 6)
    return out
