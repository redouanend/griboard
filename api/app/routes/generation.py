"""POST /generation/lecon: progressive generation of a lesson, as server-sent events.

Events (see app/generation/progressive.py): `wait` (place in the queue), `header`, `step`,
`plan` (a step removed), `end`. One generation at a time per student (409 otherwise).

S08k, lesson « au fil »: POST /generation/fil (SSE: `session`, `wait`, `header`, `step`, `end`)
writes the header and step 1; POST /generation/fil/{id}/suite (JSON) the step after `after`
(asked when `after` starts playing, asked again once the student answered: the same step, or a
new one when the answer changed the game); POST /generation/fil/{id}/question a mini-step.
Sessions live in this process (FIL_SESSIONS_MAX, idle for FIL_TTL_S: dropped; any request
about a session keeps it alive). R20: their state is also kept in the database
(`generation/durable.py`): a session unknown in memory (a restart) is reloaded by the next
request about it (`revive`).

S11g, a pause that holds: the start (header + step 1) is written in background, apart from the
connection; its events are kept (`_Feed`). POST /generation/fil follows them, GET
/generation/fil/{id}/flux?depuis=N follows them again from the N-th (a stream cut: nothing is
written again); both send a comment every FIL_HEARTBEAT_S while nothing comes. GET
/generation/fil/{id} gives the lesson written so far (a page loaded again); 404 once the
session is gone.

S11c, the voice: each step written (start, next, question) has its beats said in background
(`app/voice/lesson.py`, voice `voix` of the start, default VOIX_LECON), unless the « Voix »
setting is off (`voix_active`, at the start and on each /suite). GET /generation/fil/{id}/voix/
{step} gives the audio of each beat (waits for it); GET /generation/fil/{id}/cout the text and
voice cost of the lesson. TTS_PROVIDER=registre calls the voice's provider; any other value
(fake) serves every voice with that provider.

S12, answering the tutor: POST /generation/fil/{id}/reponse judges an answer (the code, then
ROLE_ECHANGES for a sentence: juste / presque / faux / hors_sujet, the model's relance said in the
lesson's voice); POST /generation/fil/{id}/main answers a raised hand (short, spoken only, until
S13); both count in ECHANGES_MAX. POST /generation/fil/{id}/transcrire: the microphone fallback
(STT_PROVIDER), the audio never kept.

Models: GENERATION_MODE of .env. "simple": ROLE_SCENARIO alone; "cascade": ROLE_SCENARIO, then
ROLE_ESCALADE when CASCADE_MODE is not "non"; "duo" (S08c): ROLE_ARCHITECTE writes the scene
plan, ROLE_EXECUTANT the JSON (DUO_STRATEGIE), same events.
LLM_PROVIDER=registre calls the providers of the registry; any other value (fake, simule)
serves every model with that provider (development without keys).
"""

import asyncio
import contextlib
import json
import logging
import re
import time
import uuid
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field, replace
from functools import lru_cache
from pathlib import Path
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field, field_validator

from app.accounts import garde
from app.accounts.garde import limit
from app.agent import state as agent_state
from app.agent import turn as agent_turn
from app.agent.execute import Executor as AgentExecutor
from app.config import Settings, get_settings, production
from app.entree import kept
from app.entree import store as entree_store
from app.entree.exam import (
    EXAM_MAX,
    MOCK_KEY,
    NOTION_CHARS,
    has_text,
    mock_pages,
    notion_key,
    part_text,
)
from app.entree.reading import (
    SOURCE_MAX,
    document_title,
    lesson_statement,
)
from app.entree.scan import exercise_pages, notion_of, notion_pages, said_name
from app.generation import actions as register
from app.generation import durable, fluidite, referent, sais_pas, tour_parole, traces
from app.generation import orders as direct
from app.generation.actes import Acted
from app.generation.duo import DuoGenerator
from app.generation.fil import (
    FilError,
    FilGenerator,
    FilRequestError,
    FilSession,
    event_of,
)
from app.generation.fil import _dump as dump_model
from app.generation.flux import Flux
from app.generation.journal import CallRecord, Journal, MemoryJournal
from app.generation.judge import (
    Decision,
    Judgement,
    by_code,
    decide,
    decide_stream,
    judge,
    opening,
    typed_question,
    unsaid,
)
from app.generation.parole import Context as SpeechContext
from app.generation.presented import RESUME_QUESTION, PresentationState, Shown, present
from app.generation.progressive import ProgressiveGenerator, ResumeInvalid, check_resume, sse
from app.generation.prompts import LessonRequest, is_mini
from app.generation.queue import StudentBusy, StudentSlots
from app.generation.settle import exam_target, for_decision, other_notion_asked
from app.logs import StartClock
from app.providers.limits import Priority
from app.providers.llm import get_llm
from app.providers.registry import ModelSpec, Usage, get_registry
from app.providers.stt import STTRequest, get_stt
from app.providers.tts import get_tts
from app.providers.voices import VoiceSpec, backup_voices, cut_providers, get_voices
from app.routes import entree as entree_routes
from app.routes import temps as temps_routes
from app.routes.comptes import (
    PENDING,
    SESSION,
    check_owner,
    owner_key,
    pending_owner,
    remember_owner,
)
from app.routes.entree import READ_FAILED
from app.routes.prod import DEV_ONLY
from app.safety import content as safety
from app.scenario.titres import off_programme, programme_lines
from app.voice.lesson import (
    DEFAULT_CACHE_DIR,
    DbCacheIndex,
    LessonVoice,
    MemoryTtsJournal,
    VoiceCache,
    says_of,
)
from app.voice.lesson import START as START_PART
from app.voice.tutors import (
    FIGURE_ADDED,
    FIGURE_WITHOUT,
    Tutor,
    chosen_text,
    get_tutors,
    hello_text,
    missing_figure_text,
    next_text,
    pick,
    start_texts,
)
from app.warm import starting as warming_paused


async def fil_owner(request: Request):
    """C1 (review M1): a lesson « au fil » is used only by the account that started it (404
    otherwise, as an unknown lesson). R20: a lesson unknown in memory is reloaded from the
    database first (a restart of the API); after a POST, its state is kept again."""
    key = request.path_params.get("session_id")
    if key is None:
        yield
        return
    found = await revive(str(key))
    if found is not None:
        await check_owner(request, found[0].owner, "Leçon inconnue ou expirée.")
    yield
    if request.method in ("POST", "DELETE"):
        persist(str(key))


router = APIRouter(prefix="/generation", tags=["generation"], dependencies=[Depends(fil_owner)])
PLAFOND_TEXT = "On a beaucoup échangé : je continue la leçon."
# I2: a failed decision is a fault, said as such: nothing is done and the lesson waits
HAND_FAILED = "Je n'ai pas pu te répondre, un souci technique. Redis-le-moi quand tu veux."


def not_in_production() -> None:
    """R32 (R2 I1): the old paid routes no page calls any more (`/lecon`, the versions without
    stream of `/suite` and `/intervention`, `/main`): 404 when ENV=production; kept for the
    tests, the bench and `cli`. Never the routes of the lesson « au fil » the site uses."""
    if get_settings().env.strip().lower() == "production":
        raise HTTPException(404, "Not Found")


OLD_ROUTE = [Depends(not_in_production)]
log = logging.getLogger(__name__)


class LessonBody(BaseModel):
    statement: str = Field(min_length=1, max_length=20000)
    mode: Literal["exercise", "notion", "exam"] = "exercise"
    level: str = Field(default="", max_length=40)  # S13i: empty: found by the model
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
        from app.db import get_sessionmaker, shared_ledger
        from app.generation.journal import DbJournal

        # B0h: a cost record is never dropped (the cost of /admin is the cost of /cout)
        maker = get_sessionmaker()
        return shared_ledger("llm_calls", maker, lambda: DbJournal(maker))
    return MemoryJournal()


def starts_for(settings: Settings):
    """R26: where the exact time lost by a start refused is kept (/admin); None without
    database (it stays in `/cout` → `depart`)."""
    if not settings.database_url:
        return None
    from app.db import get_sessionmaker, shared_ledger
    from app.generation.departs import DbStarts

    maker = get_sessionmaker()
    return shared_ledger("start_delays", maker, lambda: DbStarts(maker))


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


@router.post("/lecon", dependencies=OLD_ROUTE)
async def lesson(body: LessonBody, http: Request) -> StreamingResponse:
    # B0b: limits, balance, daily cap; B0f: the start's minutes taken
    await temps_routes.start_check(http, uuid.uuid4().hex[:24])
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

    return _event_stream(stream())


# --- S08k: lesson « au fil » ---------------------------------------------------------------

FIL_TTL_S = 3600.0
FIL_SESSIONS_MAX = 500
FIL_HEARTBEAT_S = 15.0  # S11g: a comment while the stream is idle (proxies, browsers)
WAITING = {"type": "attente"}  # R8: sent with it: the start is still being written


# S13e: a proxy that compresses (the rewrites of Next in dev, gzip) held the whole stream
# until its end: the board waited for the plan. `no-transform` keeps it uncompressed, each
# event sent at once (X-Accel-Buffering: same for nginx-like proxies).
SSE_HEADERS = {"Cache-Control": "no-cache, no-transform", "X-Accel-Buffering": "no"}


def _event_stream(events) -> StreamingResponse:
    return StreamingResponse(events, media_type="text/event-stream", headers=SSE_HEADERS)


class _Feed:
    """S11g: the events of the start of a lesson, kept to be followed again."""

    def __init__(self) -> None:
        self.events: list[dict] = []
        self.over = False
        self.changed = asyncio.Event()
        self.task: asyncio.Task | None = None

    def add(self, event: dict) -> None:
        self.events.append(event)
        if event.get("type") == "end":
            self.over = True
        self.changed.set()

    def close(self) -> None:
        self.over = True
        self.changed.set()

    async def follow(self, since: int = 0, heartbeat: float | None = None):
        """SSE text of the events from `since`, then of those to come, until the end."""
        beat = FIL_HEARTBEAT_S if heartbeat is None else heartbeat
        i = max(0, since)
        while True:
            while i < len(self.events):
                yield sse(self.events[i])
                i += 1
            if self.over:
                return
            self.changed.clear()
            if i < len(self.events) or self.over:
                continue
            try:
                await asyncio.wait_for(self.changed.wait(), beat)
            except TimeoutError:
                # R8 (point 55): the server still works: a real event (never kept, never
                # counted by `depuis`), the browser's delay starts again from it
                yield ": ping\n\n" + sse(WAITING)


# A1: the two modes keep our names (« Je participe », « J'écoute ») over the same values; a
# value written with their names (an old link, a test) is read as the same mode
_MODE_NAMES = {"participe": "interactif", "je_participe": "interactif", "ecoute": "expose"}
_MODE_NAMES |= {"j_ecoute": "expose", "jecoute": "expose"}


def mode_value(value: object) -> object:
    """A1: « participe » / « ecoute » read as « interactif » / « expose »; others unchanged."""
    if not isinstance(value, str):
        return value
    flat = re.sub(r"\W+", "_", value.strip().casefold().replace("é", "e")).strip("_")
    return _MODE_NAMES.get(flat, value)


class FilBody(LessonBody):
    fil_mode: Literal["interactif", "expose"] = "interactif"

    @field_validator("fil_mode", mode="before")
    @classmethod
    def _mode_names(cls, value: object) -> object:
        return mode_value(value)

    # S11c: the voice of the lesson (registry name; None: VOIX_LECON) and the « Voix » setting
    voix: str | None = Field(default=None, max_length=48)
    voix_active: bool = True
    # S11d: the tutor (registry id; None: the default one); `voix`, when given, wins
    tuteur: str | None = Field(default=None, max_length=24)
    # S11g: the student's first name, said at the start (« Bonjour … ! »), never sent to the model
    prenom: str | None = Field(default=None, max_length=40)
    # R8 (point 4): the browser's delay before « Gribou n'a pas pu finir ce tableau » (logged)
    delai_ms: int | None = Field(default=None, ge=0, le=600_000)
    # S09: a photo / PDF read by POST /entree/lire (its id) instead of a typed statement, and
    # the exercise chosen when it holds several (None: a `choix` event lists them)
    statement: str = Field(default="", max_length=20000)
    lecture: str | None = Field(default=None, max_length=24)
    # D1: what the student typed with the document (« c'est quoi le bagging ? »): a notion
    # named is explained alone, from the course, with no choice of exercise
    demande: str = Field(default="", max_length=2000)
    exercice: int | None = Field(default=None, ge=0, le=19)
    # S13k2: the statement refers to a figure that is not in the document: None (the lesson
    # stops and asks, event `figure`), "sans" (« Continuer sans ») or "ajoutee" (sent since)
    figure: Literal["sans", "ajoutee"] | None = None
    # E1: a board of the page « Mon examen »: one notion (`statement` or `demande`: its name)
    # or the mock exam; the subject of the page and its notions (the mock exam's questions)
    examen: Literal["notion", "blanc"] | None = None
    sujet: str = Field(default="", max_length=200)
    notions: list[Annotated[str, Field(max_length=NOTION_CHARS)]] = Field(
        default_factory=list, max_length=EXAM_MAX
    )


class TutorBody(BaseModel):
    tuteur: str = Field(min_length=1, max_length=24)


class FilEvent(BaseModel):
    step: str = Field(max_length=40)
    kind: Literal["reponse", "ne_sais_pas", "indice", "solution", "question", "intervention"]
    text: str = Field(default="", max_length=1000)
    correct: bool | None = None
    verdict: Literal["juste", "presque", "faux", "hors_sujet"] | None = None  # S12
    reply: str = Field(default="", max_length=600)  # S13: the tutor's answer to an intervention


class SuiteBody(BaseModel):
    after: str = Field(max_length=40)
    events: list[FilEvent] = Field(default_factory=list, max_length=200)
    mode: Literal["interactif", "expose"] | None = None
    voix_active: bool | None = None  # S11c: the « Voix » setting changed (next steps)

    @field_validator("mode", mode="before")
    @classmethod
    def _mode_names(cls, value: object) -> object:
        return mode_value(value)

    # C3: elements the student erased that the step prepared next relies on (written again)
    absents: list[str] | None = Field(default=None, max_length=60)
    # R47 (V5 point 6): false: the step is asked ahead (the step before it has just started):
    # no beat sent, no voice beat by beat, it comes whole; true or absent: the student waits
    # for it or is about to (the last 15 s of the step, an answer given): beat by beat (F1)
    attendu: bool | None = None


class QuestionBody(BaseModel):
    after: str = Field(max_length=40)
    text: str = Field(min_length=1, max_length=1000)
    events: list[FilEvent] = Field(default_factory=list, max_length=200)
    page: str = Field(default="", max_length=40)  # R18: the annex page open, if any


class AnswerBody(BaseModel):
    """S12: the student's answer to the question of `step` (its `attempt`-th, from 1)."""

    step: str = Field(max_length=40)
    text: str = Field(min_length=1, max_length=1000)
    attempt: int = Field(default=1, ge=1, le=20)
    gribou: bool = False  # S13h: Gribou asked and reacts first (no reaction in the relance)
    faux: int = 0  # SN4: wrong answers already given at this question (the help grows)

    @field_validator("faux", mode="before")
    @classmethod
    def _faux_never_fails(cls, value):
        """An unreadable count is ignored (0), never a refused answer."""
        ok = isinstance(value, int) and not isinstance(value, bool) and value >= 0
        return min(value, 20) if ok else 0


class BoardItem(BaseModel):
    """S13r: one element already on the board: its id and its text (a formula in LaTeX)."""

    id: str = Field(max_length=60)
    texte: str = Field(default="", max_length=400)
    type: str = Field(default="", max_length=20)  # S13v: formule, texte, figure, liste…


class HandBody(BaseModel):
    """S12: what the student said after raising a hand during `after`. S13: any intervention
    (hand, microphone, a sentence typed, a voice heard), with the sentence being said."""

    after: str = Field(default="", max_length=40)
    text: str = Field(min_length=1, max_length=1000)
    sentence: str = Field(default="", max_length=400)
    events: list[FilEvent] = Field(default_factory=list, max_length=200)
    beat: int | None = Field(default=None, ge=0, le=40)  # S13b: the beat being played (a cut)
    # S13r: what is on the board (id, its text), to show it while answering orally (data)
    tableau: list[BoardItem] = Field(default_factory=list, max_length=60)
    # S13y: prepared from provisional words while the student still speaks (may be thrown away)
    early: bool = False
    # I1: what was really presented and that only the browser knows (last sentences said,
    # element being written, question awaited): data, part of the state sent to the model
    etat: Shown | None = None
    # C3: the student's turn (`turnEpoch`, allocated by the browser at each intervention): an
    # answer to an older turn changes nothing (no plan rewritten, no mini-step)
    tour: int | None = Field(default=None, ge=0, le=1_000_000)


class OralTimesBody(BaseModel):
    """O1: the times of an oral intervention in the browser, in ms after the end of the speech."""

    tour: int | None = Field(default=None, ge=0, le=1_000_000)
    texte_final: int | None = Field(default=None, ge=0, le=600_000)
    decision: int | None = Field(default=None, ge=0, le=600_000)
    premiere_phrase: int | None = Field(default=None, ge=0, le=600_000)
    reprise: int | None = Field(default=None, ge=0, le=600_000)
    accuse: int | None = Field(default=None, ge=0, le=600_000)  # F1: the acknowledgement said
    # STT2: how the final text was decided (Chrome's final, the provisional words taken on our
    # silence, or the final result that came in the grace)
    fin_texte: Literal["definitif", "anticipe", "remplace"] | None = None


class OrderBody(BaseModel):
    """R19: a direct order carried out (or about to be) by the browser, without the model."""

    texte: str = Field(min_length=1, max_length=200)  # read again here: the order is ours
    after: str = Field(default="", max_length=40)  # the step being played
    beat: int | None = Field(default=None, ge=0, le=40)  # its beat (« étape suivante »: cut)
    tour: int | None = Field(default=None, ge=0, le=1_000_000)  # C3: the turn of this order
    delai_ms: int | None = Field(default=None, ge=0, le=600_000)  # end of speech → action
    # « remets » within 10 s of a direct order (a false positive, maybe)
    remis_apres_ordre: bool = False


class PlanBackBody(BaseModel):
    """C3: « annule » after a jump forward: the plan after `after` as it was (`titres`)."""

    after: str = Field(max_length=40)
    titres: list[str] = Field(min_length=1, max_length=8)


class OtherBody(BaseModel):
    """S13b: « Explique-moi autrement » (button) during `after`, at its beat `beat`."""

    after: str = Field(max_length=40)
    beat: int | None = Field(default=None, ge=0, le=40)
    sentence: str = Field(default="", max_length=400)
    events: list[FilEvent] = Field(default_factory=list, max_length=200)


class BlockBody(OtherBody):
    """S13b: an action on the block `block` of the notebook (an element id)."""

    action: Literal["expliquer", "simple", "exemple"]
    block: str = Field(min_length=1, max_length=40)
    # A1: the element clicked on the board (its id and its text, data): the target of the
    # intervention; the answer zone is written level with it
    cible: BoardItem | None = None


_FIL: dict[str, tuple[FilSession, FilGenerator]] = {}
_FEEDS: dict[str, _Feed] = {}
_VOICE: dict[str, LessonVoice] = {}
# R20: what reviving a lesson needs beyond its session (student, voice, tutor, account)
_META: dict[str, dict] = {}
_REVIVING: dict[str, asyncio.Future] = {}


def persist(session_id: str) -> None:
    """R20: the useful state of the lesson written in the database, in background (after each
    step sent and each intervention decided). A lesson not started (no step) is not kept."""
    found = _FIL.get(session_id)
    if found is None:
        return
    session, generator = found
    if session.header is None or not session.steps or session.refused:
        return
    feed = _FEEDS.get(session_id)
    voice = _VOICE.get(session_id)
    meta = dict(_META.get(session_id) or {})
    meta |= {
        "hello": feed.events[0] if feed and feed.events else {},
        "tone": generator.tone,
        "voix": voice.spec.name if voice is not None else meta.get("voix"),
        "voix_active": voice.enabled if voice is not None else False,
    }
    try:
        data = durable.snapshot(session, meta)
        durable.save(session.id, session.owner, meta.get("student_id"), data)
    except Exception:  # noqa: BLE001 - never a stop of the lesson for its copy
        log.exception("fil %s: state not kept", session_id)


async def revive(session_id: str) -> tuple[FilSession, FilGenerator] | None:
    """R20: the lesson in memory, else reloaded from the database (one load at a time per
    lesson), else None. Nothing is written again: the steps sent come back as they were."""
    found = _FIL.get(session_id)
    if found is not None or not re.fullmatch(r"[A-Za-z0-9_-]{1,40}", session_id):
        return found
    pending = _REVIVING.get(session_id)
    if pending is not None:
        return await asyncio.shield(pending)
    done: asyncio.Future = asyncio.get_running_loop().create_future()
    _REVIVING[session_id] = done
    result = None
    try:
        result = await _reload(session_id)
    except Exception:  # noqa: BLE001 - unreadable or database away: as an unknown lesson
        log.exception("fil %s: not reloaded", session_id)
    finally:
        _REVIVING.pop(session_id, None)
        done.set_result(result)
    return result


async def _reload(session_id: str) -> tuple[FilSession, FilGenerator] | None:
    kept = await durable.load(session_id)
    if kept is None:
        return None
    found = _FIL.get(session_id)
    if found is not None:  # started again meanwhile
        return found
    _owner, data = kept
    session = durable.restored(data)
    meta = dict(data.get("meta") or {})
    settings = get_settings()
    generator = fil_generator_for(settings)
    generator.tone = str(meta.get("tone") or "")
    # SV3: the lesson's tutor (its backup chain names its own Inworld voice)
    tutor = get_tutors(settings).tutors.get(str((meta.get("tutor") or {}).get("id") or ""))
    try:
        voice = lesson_voice(
            settings,
            meta.get("voix") or None,
            session.id,
            str(meta.get("student") or "anonyme"),
            bool(meta.get("voix_active")),
            tutor,
        )
    except HTTPException:  # a voice gone from the registry: the lesson's default one
        voice = lesson_voice(
            settings, None, session.id, str(meta.get("student") or "anonyme"), False
        )
    hello = dict(meta.pop("hello", None) or {"type": "session", "id": session.id})
    # V3: read again (the flag may change); AG1: a lesson of the agent stays one
    hello["intervention"] = _intervention_path(settings, session)
    if meta.get("tutor"):
        hello["tutor"] = meta["tutor"]
    feed = _Feed()
    feed.add(hello)
    feed.add({"type": "end", "status": "valide", "lesson": session.id, "repris": True})
    _forget_old()
    _FIL[session.id] = (session, generator)
    _VOICE[session.id] = voice
    generator.on_temps = _temps_voice  # F1
    _FEEDS[session.id] = feed
    _META[session.id] = meta
    temps_routes.serving(session.id)
    # the steps played and sent: their voices come from the cache (said before the restart)
    voice.prepare(dump_model(session.steps[-1]))
    for w in session.written.values():
        voice.prepare(dump_model(w.task.result()[0]))
    log.info(
        "fil %s: reloaded from the database (%d steps, %d sent ahead)",
        session.id,
        len(session.steps),
        len(session.written),
    )
    return _FIL[session.id]


_CACHES: dict[str, VoiceCache] = {}


def voice_cache(settings: Settings) -> VoiceCache:
    """One cache per folder and process (so that the same text said at once is said once)."""
    folder = settings.voix_cache_dir or str(DEFAULT_CACHE_DIR)
    if folder not in _CACHES:
        index = None
        if settings.database_url:
            from app.db import Deferred, get_sessionmaker

            index = Deferred(DbCacheIndex(get_sessionmaker()))
        _CACHES[folder] = VoiceCache(Path(folder), index)
    return _CACHES[folder]


def voice_chain(
    settings: Settings, name: str | None, tutor: Tutor | None = None
) -> tuple[VoiceSpec, list[VoiceSpec]]:
    """SV3: the voice of a lesson and its backup voices, in order (VOIX_SECOURS; `inworld`:
    the tutor's `voix_inworld`). A voice whose provider is cut (VOIX_FOURNISSEURS_COUPES, no
    credit) gives way to the first backup voice from the start; kept when there is none."""
    name = name or settings.voix_lecon
    spec = get_voices(settings).get(name)
    if spec is None:
        raise HTTPException(422, f"Voix inconnue : {name!r}.")
    chain = backup_voices(settings, tutor.sets if tutor else None, spec.name)
    if spec.provider in cut_providers(settings) and chain:
        spec, chain = chain[0], chain[1:]
    # SV1b: never the provider that just failed (the same failure again)
    return spec, [b for b in chain if b.provider != spec.provider]


def lesson_voice(
    settings: Settings,
    name: str | None,
    lesson: str,
    student: str,
    enabled: bool,
    tutor: Tutor | None = None,
) -> LessonVoice:
    spec, chain = voice_chain(settings, name, tutor)
    tts = _tts_for(settings, spec)
    if settings.database_url:
        from app.db import get_sessionmaker, shared_ledger
        from app.voice.journal import TtsDbJournal

        maker = get_sessionmaker()  # B0h: never dropped, as the text's records
        journal = shared_ledger("tts_calls", maker, lambda: TtsDbJournal(maker))
    else:
        journal = MemoryTtsJournal()
    student = "" if student == "anonyme" else student
    voice = LessonVoice(spec, tts, voice_cache(settings), journal, lesson, student, enabled)
    voice.groups = settings.voix_groupes  # SN1: off by default
    # SV5: said in pieces when VOIX_FLUX names the provider (and its adapter streams)
    voice.flux = spec.provider in flux_providers(settings)
    # SV1b: a sentence that fails at the provider is said again by the backup voices
    # (VOIX_SECOURS, SV3: a chain), each through its own adapter and limits
    voice.backups = _backups(settings, chain, tts)
    return voice


def flux_providers(settings: Settings) -> set[str]:
    """SV5: the providers of VOIX_FLUX."""
    return {p.strip().lower() for p in settings.voix_flux.split(",") if p.strip()}


def _tts_for(settings: Settings, spec: VoiceSpec):
    override = settings.tts_provider.strip().lower()
    return get_tts(provider=spec.provider if override == "registre" else override)


def _backups(settings: Settings, chain: list[VoiceSpec], tts) -> list:
    return [(b, get_tts(provider=b.provider)) for b in chain if b.provider != tts.name]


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
    figure = settings.role_figure.strip()
    plan_notion = settings.role_plan_notion.strip()
    return FilGenerator(
        main,
        backup if backup.name != main.name else None,
        llm_for=llm_for,
        journal=journal_for(settings),
        max_repairs=settings.max_reprises,
        redraw_spec=registry.get(figure) if figure else None,  # D2
        # Q7: the plan of a notion (ROLE_PLAN_NOTION), in parallel with the start
        plan_spec=registry.get(plan_notion) if plan_notion else None,
        plan_wait_s=settings.plan_notion_attente_s,
        starts=starts_for(settings),  # R26
    )


def _drop(key: str) -> None:
    """R1: a lesson leaves the memory with everything kept for it; its answer and its hook
    still being written are cancelled (nobody can read them any more)."""
    _FIL.pop(key, None)
    _VOICE.pop(key, None)
    _FEEDS.pop(key, None)
    _META.pop(key, None)
    _MINI_FLUXES.pop(key, None)
    for tasks in (_MINIS, _HOOKS, _CHECKS, _LATE_CHECKS, _AHEAD):
        task = tasks.pop(key, None)
        if task is not None and not task.done():
            task.cancel()


def _forget_old() -> None:
    now = time.monotonic()
    for key, (session, _) in list(_FIL.items()):
        if now - session.last_used > FIL_TTL_S:
            _drop(key)
    while len(_FIL) >= FIL_SESSIONS_MAX:
        # R1: the lesson idle for the longest time leaves, not the first one created (it
        # may still be played)
        _drop(min(_FIL, key=lambda k: _FIL[k][0].last_used))


def _wake(session_id: str) -> None:
    """F1: the lesson's voice woken before a decision (no synthesis paid)."""
    voice = _VOICE.get(session_id)
    if voice is not None:
        voice.wake()


@router.post("/fil/{session_id}/voix/reveil", status_code=204)
async def fil_voice_wake(session_id: str) -> None:
    """F1: the student starts speaking: the voice is woken before his intervention is decided
    (its connection opened; nothing said nor billed)."""
    _fil(session_id)
    _wake(session_id)


def _temps_voice(session: FilSession, step: dict) -> None:
    """F1: a beat of a step validated in the stream: the voice of the step made of the beats so
    far is asked at once, first in the queue (LIVE), beat by beat (never by groups: the whole
    step then finds each beat in the cache)."""
    if step.get("id") in session.ahead:
        return  # R47 (V5 point 6): written ahead, nobody waits for it yet: said once whole
    voice = _VOICE.get(session.id)
    if voice is not None:
        voice.prepare(step, _announce(session.id, step), priority=Priority.LIVE, alone=True)


def _say(session_id: str, answer: dict) -> dict:
    """S11c: the step of an answer starts being said (when the voice is on)."""
    voice = _VOICE.get(session_id)
    if voice is not None and answer.get("type") == "temps":  # C4: the first beat, said first
        step = answer["step"]
        if answer.get("after"):  # F1: a beat of a later step (its announce with it)
            voice.prepare(step, _announce(session_id, step), priority=Priority.LIVE, alone=True)
        else:
            voice.prepare(step, priority=Priority.LIVE)
    elif voice is not None and answer.get("type") == "step":
        voice.prepare(answer["step"], _announce(session_id, answer["step"]))
        tail = (answer.get("split") or {}).get("tail")
        if isinstance(tail, dict) and (answer["split"] or {}).get("relance"):
            voice.prepare(tail)  # R11: « Revenons à la question. » has no voice yet
    return answer


def _announce(session_id: str, step: dict) -> str:
    """S11f: « Étape suivante : … » said before a step of the plan, the first one excepted
    (the player plays it only when the step opens a section and the lesson has its
    « Au programme »)."""
    found = _FIL.get(session_id)
    step_id = str(step.get("id", ""))
    if found is None or found[0].header is None:
        return ""
    # R48: the method question the code added is no line of the programme: the passage before
    # it names the step it opens, and no passage is said between the two
    full = [p for p in found[0].header.plan if not _mini_id(p.id)]
    at = next((i for i, p in enumerate(full) if p.id == step_id), -1)
    off = off_programme(full)
    if at > 0 and full[at - 1].id in off:
        return ""
    step_id = off.get(step_id, step_id)
    plan = programme_lines(full)
    rank = next((i for i, p in enumerate(plan) if p.id == step_id), -1)
    return next_text(plan[rank].title) if rank > 0 and at > 0 else ""


def _mini_id(step_id: str) -> bool:
    return is_mini(step_id)


def _counted_again(session_id: str, answer: dict) -> dict:
    """FIA1: an answer that stops the lesson in the browser (`error`: the card « Gribou n'a
    pas pu finir ce tableau ») stops its minutes at once (`temps_routes.failed`); any other
    answer of a step (written, the end, a mini-step) lets a stopped lesson go on
    (`temps_routes.recovered`). A `stale` answer changes nothing."""
    kind = answer.get("type")
    if kind == "error":
        temps_routes.failed(session_id)
    elif kind != "stale":
        temps_routes.recovered(session_id)
    return answer


def _fil(session_id: str) -> tuple[FilSession, FilGenerator]:
    found = _FIL.get(session_id)
    if found is None:
        raise HTTPException(404, "Leçon inconnue ou expirée.")
    found[0].last_used = time.monotonic()  # S11g: a lesson in use is kept
    temps_routes.served(session_id)  # B0f: counted even when the browser reports nothing
    if found[0].source:  # S09: its document (thumbnail) too
        entree_store.get(found[0].source["lecture"])
    return found


def _source(
    session: FilSession,
    up: entree_store.Upload,
    index: int,
    no_exercise: bool = False,
    choice: int | None = None,
) -> dict:
    """S09: what the board shows of the document read (title, thumbnail), never the file.
    D1: `index` is the exercise of the reading, `choice` the one chosen on the card (the code
    found the exercises: their list is the document's); the pin shows the exercise's pages."""
    assert up.result is not None
    reading = up.result.reading
    notion = session.request.mode == "notion"
    ex = reading.exercises[index] if reading.exercises and not notion else None
    title = ex.title if ex is not None else ""
    if notion and up.notion:
        title = up.notion[:1].upper() + up.notion[1:]
    pages = [
        n
        for n in (ex.pages if ex is not None else list(up.part))
        if n in up.page_images or n in up.pages_coming
    ]  # R4: being drawn
    urls = [f"/api/entree/{up.id}/page/{n}" for n in pages[:4]]
    thumbnail = urls[0] if urls else (f"/api/entree/{up.id}/vignette" if up.thumbnail else "")
    if up.found:
        count = len(up.found)
        rank = choice if choice is not None else index
    else:
        count, rank = len(reading.exercises), index
    return {
        "type": "lecture",
        "lecture": up.id,
        "exercice": rank,
        "numero": ex.number if ex is not None else "",
        "title": title or document_title(reading),
        # S10c: a lesson on the notion of the document (« Une notion », or « Mon exercice »
        # on a document without exercise: `sans_exercice`, said at the start)
        "notion": notion,
        "sans_exercice": no_exercise,
        "thumbnail": thumbnail,
        "pages": urls,  # D1: the pages of the exercise, opened in large from the pin
        "doubt": up.result.reading.doubt.flag,
        # S10: what the document is (a video: its title and link) and the time it counted
        "kind": up.doc.kind if up.doc else "",
        "name": up.doc.name if up.doc else "",
        "url": up.doc.url if up.doc else "",
        "minutes": up.minutes,
        # S13k, a whole TD: how many exercises the document holds and the one after this
        # lesson (the card « On passe à l'exercice N+1 ? »: same reading, nothing read again)
        "exercices": 0 if notion or no_exercise else count,
        "suivant": _next_exercise(up, rank) if not (notion or no_exercise) else None,
        # D1: the other notions of the course (the end card « Une autre notion du cours ? »)
        "notions": list(up.outline) if notion else [],
        "note": up.doc.note if up.doc else "",
    }


def _next_exercise(up: entree_store.Upload, index: int) -> dict | None:
    """The exercise after `index`, named as in the document (D1)."""
    following = index + 1
    if up.found:
        if following >= len(up.found):
            return None
        f = up.found[following]
        return {"index": following, "title": f.title, "numero": f.number}
    assert up.result is not None
    exercises = up.result.reading.exercises
    if following >= len(exercises):
        return None
    ex = exercises[following]
    title = re.sub(r"\s+", " ", ex.title).strip() or "Exercice"
    return {"index": following, "title": title, "numero": ex.number}


def chosen_name(up: entree_store.Upload | None, index: int) -> str:
    """D1: how the tutor names the exercise chosen on the card: its number in the document
    (« l'exercice 6 »), never a rank when the document gives one."""
    if up is not None and up.found and 0 <= index < len(up.found):
        f = up.found[index]
        return said_name(f.title, f.number, index)
    if up is not None and up.result is not None:
        exercises = up.result.reading.exercises
        if 0 <= index < len(exercises):
            ex = exercises[index]
            return said_name(ex.title, ex.number, index)
    return said_name("", "", index)


def exam_notion(text: str) -> str:
    """E1: the notion's name sent by the page (a title of the course or of the chapter)."""
    return re.sub(r"\s+", " ", text or "").strip(" .;:«»\"'?")[:NOTION_CHARS]


def _quoted(names: list[str]) -> str:
    return ", ".join(f"« {exam_notion(n)} »" for n in names if exam_notion(n))


def exam_statement(
    kind: str, notion: str, subject: str, notions: list[str] | None, course: bool
) -> str:
    """E1: the statement of a board of the page « Mon examen » (its directions are recalled by
    `EXAM_REMINDERS` next to it)."""
    subject = exam_notion(subject)
    of = f" (examen : {subject})" if subject else ""
    if kind == "notion":
        if course:
            return (
                f"Révise la notion « {notion} » pour l'examen{of}, d'après le cours déposé, et "
                "seulement elle : définitions, notations et exemples tels que le cours les donne."
            )
        return f"Révise la notion « {notion} » pour l'examen{of}, selon le programme officiel."
    listed = _quoted(list(notions or []))
    where = "le cours déposé" if course else f"« {subject or notion} »"
    return f"Examen blanc sur {where}" + (f" : notions {listed}." if listed else ".")


NOTION_STATEMENT = (
    "Explique la notion « {notion} » d'après le cours déposé, et seulement elle : ses "
    "définitions, notations et exemples tels que le cours les donne, et ce dont elle dépend "
    "dans le cours. Les autres notions du cours ne sont pas expliquées."
)


MOCK_TITLE = "Examen blanc"
PREPARED_WAIT_S = 2.0  # E2: a preparation under way is waited for at most this long


async def _exam_text(
    up: entree_store.Upload,
    settings,
    exam: str,
    named: str,
    notions: list[str] | None,
) -> None:
    """E2 (feedback 63, 64): a board of the page « Mon examen » takes the text of its pages as
    the code extracted it (prepared when the page opened, `exam.prepare`; done here when it
    was not), never a reading by a model. A notion the code cannot place is looked for as R9
    does (lexicon, then a short call on the titles); not found: the whole course's text."""
    assert up.doc is not None
    t0 = time.monotonic()
    task = up.prepare_task
    if task is not None and not task.done():
        with contextlib.suppress(Exception):
            await asyncio.wait_for(asyncio.shield(task), PREPARED_WAIT_S)
    known = up.prepared
    key = MOCK_KEY if exam == "blanc" else notion_key(named)
    if known is not None and known.texts.get(key):
        pages, text = known.pages[key], known.texts[key]
    else:
        if exam == "blanc":
            pages = mock_pages(up.doc, notions)
        else:
            pages = notion_pages(up.doc, named)
            if not pages:  # R9: the lexicon, then a short call on the titles
                pages = await entree_routes.locate_notion(up, settings, named)
        text = part_text(up.doc, pages)
    if not text.strip():  # nothing in those pages: the whole course
        pages, text = [], part_text(up.doc, [])
    up.notion = named
    title = MOCK_TITLE if exam == "blanc" else ""
    entree_routes.text_part(up, pages, text, time.monotonic() - t0, title)


def reading_progress(up: entree_store.Upload) -> dict:
    """G2: the pages being read now (the first pages of a notion; all the document when no
    part was asked), for the start screen (« Je lis ton cours (page N) »): never a share."""
    if getattr(up, "raw_start", ()):  # R11: the start on the text of the first pages
        pages = list(up.raw_start)
    elif up.part:
        pages = [n for n in up.part if n not in up.rest_pages]
    else:
        pages = [p.number for p in up.doc.pages] if up.doc is not None else []
    return {"type": "progression", "etape": "lecture", "pages": sorted(pages)}


def _no_exercise(session: FilSession) -> bool:
    """S10c: « Mon exercice » on a document without exercise (said at the start)."""
    return bool(session.source and session.source.get("sans_exercice"))


async def _from_reading(
    session: FilSession,
    generator: FilGenerator,
    up: entree_store.Upload,
    index: int | None,
    figure: str | None = None,
    demande: str = "",
    clock: StartClock | None = None,
    exam_subject: str = "",
    exam_notions: list[str] | None = None,
    progress: Callable[[dict], None] | None = None,
) -> dict:
    """S09: wait for the reading, then the statement of the lesson (its exercise, data and
    figures described); several exercises and none chosen: a `choix` event (the lesson stops
    there, the student picks one and starts again). The reading cost joins the first lesson.
    D1: a request naming a notion (« c'est quoi le bagging ? ») is a lesson on that notion
    alone, from the course, never a choice; exercises found by the code: only the pages of
    the chosen one (and the page before) are read, and it is found again by its number."""
    settings = get_settings()
    exam = session.request.exam  # E1: a board of the page « Mon examen »
    if exam == "notion":
        named = notion_of(demande) or exam_notion(demande)
    elif exam:
        named = ""
    else:
        named = notion_of(demande or up.demande) if session.request.mode != "exam" else ""
    choice: int | None = None
    number = ""
    if exam and up.exam and up.partial and up.doc is not None and has_text(up.doc):
        # E2 (feedback 63, 64): the text of the notion's pages (or the mock exam's), prepared
        # by the code when the page opened: no reading, the generation starts at once
        await _exam_text(up, settings, exam, named, exam_notions)
    elif up.partial and up.doc is not None:
        if named:
            if named != up.notion or not up.part:
                pages = await entree_routes.locate_notion(up, settings, named)
                if pages:
                    up.notion = named
                    if not exam:  # E1: the page lists the notions (no end card, no call)
                        entree_routes.set_outline(
                            up, settings, entree_routes.course_notion(named, up.notion_term), pages
                        )
                    entree_routes.read_part(up, settings, pages, notion=True)
                elif exam:  # E1: not found in the course: the whole course is read
                    up.notion = named
                    entree_routes.read_part(up, settings, [])
        elif exam == "blanc":  # E1: the pages of the notions of the page, else the whole course
            up.notion = ""
            entree_routes.read_part(up, settings, mock_pages(up.doc, exam_notions))
        elif up.found:
            if index is None:
                if clock is not None:
                    clock.mark("choix", f"{len(up.found)} exercices, rien lu")
                return {"type": "choix", "lecture": up.id, "exercises": entree_routes.choices(up)}
            choice = min(index, len(up.found) - 1)
            found = up.found[choice]
            number = found.number
            entree_routes.read_part(up, settings, exercise_pages(found, up.doc))
    if progress is not None and up.result is None:
        progress(reading_progress(up))  # G2: the start screen says which pages are read
    try:
        result = await up.wait()
    except asyncio.CancelledError:
        task = asyncio.current_task()
        if task is not None and task.cancelling():  # this lesson is stopped: never swallowed
            raise
        return {"type": "end", "status": "echec", "reason": "lecture", "message": READ_FAILED}
    except Exception:  # noqa: BLE001 - the reading failed: said to the student
        return {"type": "end", "status": "echec", "reason": "lecture", "message": READ_FAILED}
    if clock is not None:
        if up.notion_path:  # R9: how the notion was found in the course, and how long it took
            term = f", « {up.notion_term} »" if up.notion_term else ""
            clock.mark("notion", f"{up.notion_path}, {up.notion_s:.2f} s{term}")
        clock.mark("lecture", f"{up.read_s:.1f} s, {len(up.part) or 'toutes les'} page(s)")
        rest = f", {len(up.rest_pages)} lue(s) ensuite" if up.rest_pages else ""
        clock.mark("pages lues", f"{len(up.part) - len(up.rest_pages)} page(s){rest}")  # C4
    # R4 (night test, point 42): the notions of the end card are not waited for here (sent
    # later, event `notions`, see `_later_notions`)
    reading = result.reading
    exercises = reading.exercises
    if exam:  # E1: always a lesson on the course (a notion, or the mock exam)
        session.request = replace(session.request, mode="notion")
    if named and session.request.mode != "notion":  # D1: a notion named: never a choice
        session.request = replace(session.request, mode="notion")
    if named:  # D1: the typed request decides the subject (the title of the board too)
        up.notion = named
    no_exercise = session.request.mode != "notion" and not exercises
    if session.request.mode == "notion" or not exercises:
        # S09b: a course document is not cut into exercises: its whole text is the source;
        # S10c: « Mon exercice » on a document without exercise (a course, a film) too
        source = reading.text or "\n\n".join(ex.statement for ex in exercises)
        statement = f"Explique la notion du document : {document_title(reading)}"
        if exam:
            statement = exam_statement(exam, named, exam_subject, exam_notions, course=True)
        elif named:
            statement = NOTION_STATEMENT.format(notion=named)
            if up.notion_term and up.notion_path in ("lexique", "modèle"):
                # R9: the course names it in its own words (« Random forests »)
                statement += f" Le cours l'appelle « {up.notion_term} »."
        session.request = replace(
            session.request, mode="notion", statement=statement, source=source[:SOURCE_MAX]
        )
        index = 0
    elif index is None and len(exercises) > 1:
        if clock is not None:
            clock.mark("choix", f"{len(exercises)} exercices")
        return {"type": "choix", "lecture": up.id, "exercises": entree_routes.choices(up)}
    else:
        if choice is not None:  # D1: the chosen exercise, found again by its number
            same = [i for i, ex in enumerate(exercises) if number and ex.number == number]
            index = same[0] if same else None
            if index is None:
                page = up.found[choice].page
                index = next((i for i, ex in enumerate(exercises) if page in ex.pages), 0)
        index = min(index or 0, len(exercises) - 1)
        ex = exercises[index]
        if ex.figures_manquantes and figure != "sans":
            # S13k2: the statement refers to a figure the document does not hold: the lesson
            # stops before anything is written (nothing paid) and the student chooses
            return {
                "type": "figure",
                "lecture": up.id,
                "exercice": choice if choice is not None else index,
                "figures": ex.figures_manquantes,
                "message": missing_figure_text(ex.figures_manquantes),
            }
        session.request = replace(
            session.request,
            statement=lesson_statement(ex, reading.context),
            correction=ex.correction,
            source=reading.course[:SOURCE_MAX],  # S09c: the teacher's course, same document
            missing_figures=tuple(ex.figures_manquantes),  # « Continuer sans »
        )
    for record in up.extra_records:  # S13k2: a figure read since, billed with this lesson
        record = replace(record, lesson=session.id)
        generator.records.append(record)
        await generator.journal.add(record)
    up.extra_records = []
    if not up.billed:
        up.billed = True
        session.video_minutes = up.minutes  # S10: counted once, with the cost of the lesson
        for record in result.records:
            record = replace(record, lesson=session.id)
            generator.records.append(record)
            await generator.journal.add(record)
    session.source = _source(session, up, index, no_exercise, choice)
    return session.source


def _later_notions(session: FilSession, up: entree_store.Upload, feed: "_Feed") -> None:
    """R4: the notions named by the model for the end card, once there (OUTLINE_WAIT_S at
    most), sent as an event `notions` when they differ from those already sent; the lesson
    never waits for them (before, its first step did, up to 4 s)."""
    sent = list(up.outline)

    async def run() -> None:
        await entree_routes.outline_ready(up)
        if list(up.outline) != sent:
            if isinstance(session.source, dict):
                session.source = {**session.source, "notions": list(up.outline)}
            feed.add({"type": "notions", "notions": list(up.outline)})

    task = asyncio.create_task(run())
    _LATER.add(task)
    task.add_done_callback(_LATER.discard)


_LATER: set[asyncio.Task] = set()
PLAN_PART = "_plan"  # the voice of the programme (LessonVoice.PLAN)


def _voice_ready(voice: LessonVoice, part: str, clock: StartClock, stage: str) -> None:
    """C4: a stage marked once the voice of `part` is ready."""
    task = voice.tasks.get(part)
    if task is not None:
        task.add_done_callback(lambda t: t.cancelled() or clock.mark(stage))


def _first_voice(voice: LessonVoice, step: dict, clock: StartClock) -> None:
    """C4: « 1re voix prête »: the voice of step 1's first beat (cached or under way: never
    said twice)."""
    if "1re voix prête" in clock.seen or not voice.enabled:
        return
    _, says, _ = says_of(step)
    if not says:
        return

    async def run() -> None:
        if await voice.beat(str(step.get("id", "")), says[0]) is not None:
            clock.mark("1re voix prête")

    task = asyncio.create_task(run())
    _LATER.add(task)
    task.add_done_callback(_LATER.discard)


def _later_pages(session: FilSession, generator: FilGenerator, up: entree_store.Upload) -> None:
    """C4: the rest of the notion's pages, read beside the start: given to the next steps once
    read (`session.rest_text`), its calls billed with the lesson once; the start never waits
    for it, step 2 at most LECTURE_SUITE_ATTENTE_S."""
    task = up.rest_task
    if task is None or not up.rest_pages:
        return
    session.rest_ready = ready = asyncio.Event()
    pages = len(up.rest_pages)

    async def run() -> None:
        try:
            result = await asyncio.shield(task)
        except (Exception, asyncio.CancelledError) as err:  # noqa: BLE001 - the lesson goes on
            log.warning("lesson %s: rest of the pages not read (%s)", session.id, err)
            return
        finally:
            ready.set()
        session.rest_text = result.reading.text[:SOURCE_MAX]
        if session.clock is not None:
            session.clock.mark("reste lu", f"{pages} page(s)")
        if not up.rest_billed:
            up.rest_billed = True
            for record in result.records:
                record = replace(record, lesson=session.id)
                generator.records.append(record)
                await generator.journal.add(record)

    later = asyncio.create_task(run())
    _LATER.add(later)
    later.add_done_callback(_LATER.discard)


def _first_step(session: FilSession, clock: StartClock, delay_ms: int | None) -> dict:
    """R8 (point 4): step 1 ready: its time from the click and from the real start of the
    generation (after the reading and the card of choice), with the browser's delay, in the
    log (one line) and in `/cout` (`start_times`)."""
    if session.start_times:
        return session.start_times
    at = clock.mark("1re étape")
    gen = clock.seen.get("génération", 0.0)
    session.start_times = {
        "first_step_s": at,
        "first_step_generation_s": round(at - gen, 1),
        "browser_delay_s": round(delay_ms / 1000, 1) if delay_ms else None,
        "plan_fit": session.plan_fit,
    }
    log.info(
        "start %s: first_step_s %.1f s from the click, %.1f s from the generation"
        " (browser delay %s)",
        session.id,
        at,
        at - gen,
        f"{delay_ms / 1000:.0f} s" if delay_ms else "unknown",
    )
    return session.start_times


@router.post("/fil")
async def fil_start(body: FilBody, http: Request) -> StreamingResponse:
    garde.check(http, "demarrage")  # B0b: the limits of starts, before anything else
    # B0b: limits of starts, the balance (a lesson started always ends), the daily cap
    settings = get_settings()
    upload = None
    if body.lecture:
        upload = await kept.find(body.lecture, http)  # V1: a course kept 30 days
        if upload is None:
            raise HTTPException(404, "Document inconnu ou expiré : envoie-le à nouveau.")
        # C1 (review M1): the document of another account is unknown here
        await check_owner(http, upload.owner, "Document inconnu ou expiré : envoie-le à nouveau.")
    elif not body.statement.strip():
        raise HTTPException(422, "Énoncé vide.")
    slots = _slots(settings.generations_per_student)
    if slots.running.get(body.student, 0) >= slots.per_student:
        raise HTTPException(409, "Une leçon est déjà en cours d'écriture pour toi.")
    # B0f: the lesson's id is known before the check, which takes the start's minutes (after
    # the checks of the request: a start refused for them costs nothing)
    lesson_id = uuid.uuid4().hex[:24]  # SEC1: 96 random bits, never guessed
    start = await temps_routes.start_check(http, lesson_id, limited=True)
    student_id, device_id = start.student_id, start.device_id
    # S09: while a document is read, a placeholder statement (replaced before any writing)
    statement = body.statement if upload is None else "(lecture du document en cours)"
    mode = body.mode
    if body.examen:  # E1: a board of the page « Mon examen », always a lesson on a notion
        mode = "notion"
        if upload is None:
            statement = exam_statement(
                body.examen, exam_notion(body.statement), body.sujet, body.notions, course=False
            )
    request = LessonRequest(
        statement, mode, body.level, body.stops, body.lang, exam=body.examen or ""
    )
    tutor = tutor_for(settings, body.tuteur)
    generator = fil_generator_for(settings)
    generator.tone = tutor.tone()  # S11d
    session = FilSession(request, body.fil_mode)
    session.agent = agent_on(settings, start.admin)  # AG1: decided now, kept to the end
    if session.mock:  # E2 (feedback 64): the mock exam asks, whatever the mode chosen
        session.mode = "interactif"
    session.id = lesson_id
    if body.examen == "notion" and body.notions:  # R10 (feedback 68): the page's notions
        session.exam_notions = list(body.notions)
        named = exam_notion(body.demande or body.statement).casefold()
        session.exam_rank = next(
            (i for i, n in enumerate(body.notions) if exam_notion(n).casefold() == named), None
        )
    if settings.database_url and not start.deferred:  # C1 (review M1): its owner
        session.owner = owner_key(student_id, device_id)
        if student_id:
            remember_owner(http.cookies.get(SESSION), student_id)
    elif settings.database_url:  # SEC1: checked later: this browser only until then
        session.owner = pending_owner(http) or f"{PENDING}-"
    temps_routes.started(session.id, student_id, device_id)  # B0b: reports bounded from here
    temps_routes.serving(session.id)  # B0f: the time the server serves it is counted
    name = body.voix or tutor_voice(settings, tutor)
    voice = lesson_voice(settings, name, session.id, body.student, body.voix_active, tutor)
    _forget_old()
    _FIL[session.id] = (session, generator)
    _VOICE[session.id] = voice
    _META[session.id] = {  # R20: to revive it after a restart
        "student": body.student,
        "student_id": student_id,
        "device_id": device_id,
    }
    generator.on_beat = voice.warm  # S11g2: the beats of step 1 said as they come
    generator.on_temps = _temps_voice  # F1: the beats of every step said as they come
    # S11d: the spoken start while step 1 is written; S11g: « Bonjour … ! »; S11g2: no
    # statement read (step 1 explains it), the texts go to the player (its step `accueil`)
    # S13j: one « Bonjour » per lesson: after the card of the exercises, no second greeting
    greeting = (
        hello_text(body.prenom)
        if body.exercice is None
        else chosen_text(chosen_name(upload, body.exercice))  # D1: its number, not a rank
    )
    if upload is not None and body.figure:  # S13k2: after the card of the missing figure
        greeting = FIGURE_ADDED if body.figure == "ajoutee" else FIGURE_WITHOUT
    # S13s: no generic second sentence any more: the hook on the subject (one call without
    # thinking, sent now) is said if the board is late, or one generic sentence, never both
    wait = ""
    # D1: a line per stage of the start, timed. R6 (point 47): from the click when a document
    # was sent for this lesson (no card of choice in between): the upload, the page's waits and
    # the request are counted too (`demande` : when the lesson was asked)
    fresh = upload is not None and body.exercice is None and not upload.billed
    clock = StartClock(session.id, log, upload.received if fresh else None)
    session.clock = clock  # C4: the browser's stages are marked on it (POST …/depart)
    if fresh:
        clock.mark("document reçu", at=clock.t0)  # C4: the start is timed from it
        clock.mark("demande")
    voice.start(greeting)
    said = voice.tasks.get(START_PART)
    if said is not None:
        said.add_done_callback(lambda t: t.cancelled() or clock.mark("1re voix", "accueil"))
    if upload is None:  # S13k: checked from the click, in parallel with the plan
        _CHECKS[session.id] = asyncio.create_task(_check(session, generator))
    if upload is None and voice.enabled:
        _HOOKS[session.id] = asyncio.create_task(_hook(session, voice, tutor.tone()))
    hello = {
        "type": "session",
        "id": session.id,
        "mode": session.mode,
        "hello": greeting,
        "wait": wait,
        "voice": {
            "name": voice.spec.name,
            "active": voice.enabled,
            "pause": settings.voix_pause_s,
            "step_pause": settings.voix_pause_etape_s,
            "pauses": {  # SN1: by the meaning of the beat (web lib/lesson/voice.ts)
                "linked": settings.voix_pause_liee_s,
                "definition": settings.voix_pause_definition_s,
                "before": settings.voix_pause_avant_s,
            },
        },
        "tutor": tutor.public(),
        # V3: the browser's path of interventions; AG1: « agent » (POST …/agent)
        "intervention": _intervention_path(settings, session),
    }
    if start.deferred:  # B0e: slow database: the balance is checked just after the start
        hello["controle"] = "differe"

    feed = _Feed()
    feed.add(hello)
    _FEEDS[session.id] = feed

    async def write() -> None:
        # S11g: apart from the connection: a stream cut does not stop (nor restart) it
        try:
            if upload is None:  # R8: no reading: the generation starts at once
                clock.mark("génération")
            if upload is not None:  # S09: the document is read while the tutor says hello
                found = await _from_reading(
                    session,
                    generator,
                    upload,
                    body.exercice,
                    body.figure,
                    demande=body.demande,
                    clock=clock,
                    exam_subject=body.sujet,
                    exam_notions=body.notions,
                    progress=feed.add,
                )
                if found["type"] == "figure":  # S13k2: the tutor says it, then waits
                    found["voice"] = await _spoken(session.id, "_figure", found["message"])
                if found.get("status") == "echec":  # the reading failed: no minute owed
                    temps_routes.failed(session.id)
                feed.add(found)
                if found["type"] == "lecture" and found.get("notion"):
                    _later_notions(session, upload, feed)
                    kept.keep_later(upload)  # V1: a course: its text kept 30 days
                if found["type"] == "lecture":
                    _later_pages(session, generator, upload)  # C4
                if found["type"] != "lecture":
                    if found["type"] in ("choix", "figure"):
                        feed.add({"type": "end", "status": found["type"]})
                    return
            # S13k: the plan is written while the request is checked; nothing is shown,
            # said nor voiced before the verdict; `refus`: the plan is cancelled
            clock.mark("génération")  # R8: after the reading and the card of choice
            checking = _CHECKS.get(session.id)
            if checking is None:  # a document: checked once read (its exercise, its course)
                checking = _CHECKS[session.id] = asyncio.create_task(_check(session, generator))
            gate = _Gate(feed)
            warmed: list[str] = []

            def on_beat(say: str) -> None:  # C4: the first beat's voice goes first
                priority = Priority.VOICE if warmed else Priority.LIVE
                warmed.append(say)
                gate.add(lambda: voice.warm(say, priority))

            generator.on_beat = on_beat

            def shown(event: dict):
                if event.get("type") == "header":
                    clock.mark("plan")
                elif event.get("type") == "temps":  # C4: the first beat of step 1, alone
                    clock.mark("1er temps")
                elif event.get("type") == "step":
                    if "1er temps" not in clock.seen:
                        clock.mark("1er temps", "avec l'étape entière")
                    _first_step(session, clock, body.delai_ms)

                def make() -> dict:
                    out = event
                    if event.get("type") == "header":  # S11d: the plan announced
                        # S11g2: two beats of the step `programme` of the player
                        texts = start_texts(
                            event["header"]["title"],
                            [p["title"] for p in programme_lines(event["header"]["plan"])],
                            no_exercise=_no_exercise(session),
                            objectifs=event["header"].get("objectifs") or [],
                        )
                        voice.announce(texts)
                        _voice_ready(voice, PLAN_PART, clock, "voix du plan prête")
                        out = {**event, "start": texts}
                    out = _say(session.id, out)
                    if event.get("type") in ("temps", "step"):
                        _first_voice(voice, event["step"], clock)  # C4
                    if event.get("type") == "step":  # C4: what step 1 waited for before
                        _voice_ready(voice, event["step"]["id"], clock, "voix de l'étape 1 prête")
                    return out

                return make

            async def produce() -> None:
                # R11 (feedback 77): the warm-up of the API gives way while this lesson starts
                with warming_paused():
                    async with slots.hold(body.student):
                        async for event in generator.start(session):
                            gate.add(shown(event))

            writing = asyncio.create_task(produce())
            try:
                verdict = await asyncio.shield(checking)
                clock.mark("vérification")  # R6: the plan waits for it before being shown
                if verdict.level == "refus":
                    writing.cancel()
                    with contextlib.suppress(asyncio.CancelledError, Exception):
                        await writing
                    session.refused = True
                    feed.add(
                        {
                            "type": "end",
                            "status": "refus",
                            "reason": "refus",
                            "message": safety.REFUSAL,
                        }
                    )
                    return
                if verdict.level == "sensible":  # sobriety, for every call that follows
                    session.sensitive = True
                    generator.tone = f"{generator.tone}\n\n{safety.SOBER}".strip()
                gate.open()
                await writing
                _write_ahead(session, generator)  # MOB2: step 2 written during the opening
            finally:
                if not writing.done():
                    writing.cancel()
        except StudentBusy:
            temps_routes.failed(session.id)  # never a minute for a lesson that did not start
            feed.add({"type": "end", "status": "echec", "reason": "busy"})
        except Exception as err:  # noqa: BLE001 - the student sees a stop, never a hang
            log.exception("fil start failed")
            temps_routes.failed(session.id)  # only what was shown before the error is owed
            feed.add({"type": "end", "status": "echec", "reason": str(err)[:200]})
        finally:
            feed.close()
            persist(session.id)  # R20: the start written: kept

    feed.task = asyncio.create_task(write())
    if start.deferred:

        def stop(_refused) -> None:  # no minutes (or the cap): the lesson stops here
            _LATE_CHECKS.pop(session.id, None)  # this very task: never cancelled by _drop
            if feed.task is not None and not feed.task.done():
                feed.task.cancel()
            _drop(session.id)
            durable.drop(session.id)  # R20: never reloaded after a restart

        def owned(student_id: str | None, device_id: str | None) -> None:  # SEC1
            session.owner = owner_key(student_id, device_id) or session.owner
            if student_id:
                remember_owner(http.cookies.get(SESSION), student_id)

        _LATE_CHECKS[session.id] = temps_routes.check_late(http, session.id, stop, owned)
    return _event_stream(feed.follow())


_AHEAD: dict[str, asyncio.Task] = {}  # MOB2: step 2 written as soon as step 1 is


def _write_ahead(session: FilSession, generator: FilGenerator) -> None:
    """MOB2 (trial of 19/12: a long « Je prépare la suite… » after step 1): step 2 is written
    as soon as step 1 is whole, while the greeting and the programme are still said, instead
    of when step 1 starts playing (the site asks it then: it joins this very writing, same
    events). Not awaited (R47: no voice beat by beat); its voice is asked once it is whole,
    as for any step. SUITE_DES_ETAPE1=0: as before (asked by the site only)."""
    if not get_settings().suite_des_etape1 or session.refused or len(session.steps) != 1:
        return

    async def write() -> None:
        try:
            answer = await generator.next_step(session, session.steps[-1].id, [], awaited=False)
        except Exception as err:  # noqa: BLE001 - the site asks it again anyway
            log.info("fil %s: step 2 written ahead failed: %s", session.id, str(err)[:120])
            return
        finally:
            _AHEAD.pop(session.id, None)
        if answer.get("type") == "step":
            _say(session.id, answer)

    _AHEAD[session.id] = asyncio.create_task(write())


_HOOKS: dict[str, asyncio.Task] = {}
HOOK_PART = "_accroche"
_CHECKS: dict[str, asyncio.Task] = {}  # S13k: the content check of a lesson's request
_LATE_CHECKS: dict[str, asyncio.Task] = {}  # B0e: the balance checked after a slow start


class _Gate:
    """S13k: what the start of a lesson shows or voices waits here for the verdict of the
    content check (sent in parallel with the plan): nothing is shown nor said before it."""

    def __init__(self, feed: _Feed) -> None:
        self.feed = feed
        self.opened = False
        self.held: list = []

    def add(self, make) -> None:
        """`make`: a call that gives the event (it may start its voice), or None."""
        if not self.opened:
            self.held.append(make)
            return
        event = make()
        if event is not None:
            self.feed.add(event)

    def open(self) -> None:
        self.opened = True
        held, self.held = self.held, []
        for make in held:
            self.add(make)


async def _check(session: FilSession, generator: FilGenerator) -> safety.Verdict:
    """S13k: the request (and the document it comes with) checked by the exchange model; its
    cost joins the lesson's."""
    spec, llm = _exchange_model(get_settings())
    request = session.request
    found = await safety.check(llm, spec, request.statement, request.source, session.id)
    usage = found.usage
    record = CallRecord(
        lesson=session.id,
        role="echanges",
        model=spec.name,
        model_id=spec.id,
        attempt="controle",
        step="",
        input_tokens=usage.input_tokens,
        cache_read_tokens=usage.cache_read_tokens,
        cache_write_tokens=usage.cache_write_tokens,
        output_tokens=usage.output_tokens,
        thinking_tokens=usage.thinking_tokens,
        cost_usd=found.cost_usd,
        ttft_s=round(found.latency_s, 3),
        total_s=round(found.latency_s, 3),
        outcome=found.level if found.ok else "echec",
    )
    generator.records.append(record)
    await generator.journal.add(record)
    return found


async def _hook(session: FilSession, voice: LessonVoice, tone: str) -> dict:
    """S13s: the hook written then said in the lesson's voice: {"text", "url", "duration",
    "write_s"}; {"text": ""} when it failed."""
    from app.generation.hook import make_hook

    spec, llm = _exchange_model(get_settings())
    text, took = await make_hook(llm, spec, session.request.statement, session.request.mode, tone)
    checking = _CHECKS.get(session.id)
    if checking is not None and (await asyncio.shield(checking)).level != "ok":
        return {"text": ""}  # S13k: no hook on a refused or sensitive subject (nothing voiced)
    said = await _spoken(session.id, HOOK_PART, text) if text else None
    if said is None:
        return {"text": ""}
    return {
        "text": text,
        "url": said["url"],
        "duration": said["duration"],
        "write_s": round(took, 3),
    }


@router.post("/essai/redemarrage", status_code=204, dependencies=DEV_ONLY)
async def fil_restart_test() -> None:
    """R20, e2e only (ESSAI_REDEMARRAGE=true, never in production; 404 otherwise): the API
    « restarts »: the states waiting are written, then no lesson is left in memory (the next
    request about one reloads it from the database)."""
    if not get_settings().essai_redemarrage:
        raise HTTPException(404, "Not Found")
    from app.db import drain

    await drain()
    for key in list(_FIL):
        _drop(key)
    durable._PENDING.clear()
    log.info("R20: lessons dropped from memory (restart simulated)")


@router.get("/fil/{session_id}/accroche")
async def fil_hook(session_id: str, attente: float = 1.2) -> dict:
    """S13s: the hook on the subject, once: waited for `attente` s at most (then {"text": ""}:
    the browser says one generic sentence instead)."""
    _fil(session_id)
    task = _HOOKS.pop(session_id, None)
    if task is None:
        return {"text": ""}
    try:
        return await asyncio.wait_for(asyncio.shield(task), max(0.0, min(attente, 3.0)))
    except Exception:  # noqa: BLE001 - late or failed: never said after the generic one
        task.cancel()
        return {"text": ""}


@router.get("/fil/{session_id}/flux")
async def fil_follow(session_id: str, depuis: int = 0) -> StreamingResponse:
    """S11g: the events of the start again, from the `depuis`-th (0: the `session` one)."""
    _fil(session_id)
    feed = _FEEDS.get(session_id)
    if feed is None:
        raise HTTPException(404, "Leçon inconnue ou expirée.")
    return _event_stream(feed.follow(depuis))


@router.get("/fil/{session_id}")
async def fil_state(session_id: str) -> dict:
    """S11g: the lesson written so far, to take it up again after the page was loaded again
    (nothing is written again: the steps and their voices come from memory and the cache)."""
    session, _ = _fil(session_id)
    feed = _FEEDS.get(session_id)
    hello = feed.events[0] if feed and feed.events else {}
    steps = [dump_model(s) for s in session.steps]
    if session.steps:  # the step written after the one being played, when it is there
        pending = session.written.get(session.steps[-1].id)
        if pending is not None and pending.task.done() and not pending.task.cancelled():
            if pending.task.exception() is None:
                steps.append(dump_model(pending.task.result()[0]))
    return {
        "type": "state",
        "id": session.id,
        "mode": session.mode,
        "header": dump_model(session.header) if session.header else None,
        "steps": steps,
        "revision": session.plan_rev,  # C3: the active plan revision
        "pages": dict(session.pages),  # R18: mini-steps written on the page of another one
        "ancres": dict(session.anchors),  # A2: each answer zone level with this element
        "started": bool(feed and feed.over),
        "events": len(feed.events) if feed else 0,
        "voice": hello.get("voice"),
        "tutor": hello.get("tutor"),
        "statement": session.request.statement,
        "source": session.source or None,  # S09: the document read (title, thumbnail)
        "hello": hello.get("hello", ""),  # S11g2: the texts of the start said on the board
        "wait": hello.get("wait", ""),
        "start": start_texts(
            session.header.title,
            [p.title for p in programme_lines(session.header.plan)],  # R48
            no_exercise=_no_exercise(session),
            objectifs=session.header.objectifs,
        )
        if session.header
        else [],
    }


def _normal_seconds(session: FilSession, step_id: str) -> float:
    """B0g: the normal duration at 1x of a step shown: its voice (the beats, when said), else
    the duration of its plan item (C1: ETAPE_SANS_VOIX_MAX_S at most); 0 for a step that is
    not in the lesson."""
    if not any(s.id == step_id for s in session.steps):
        return 0.0
    voice = _VOICE.get(session.id)
    task = voice.tasks.get(step_id) if voice is not None else None
    if task is not None and task.done() and not task.cancelled() and task.exception() is None:
        said = task.result() or {}
        total = sum(
            float(b.get("duration") or 0.0) for b in said.get("beats") or [] if isinstance(b, dict)
        )
        if total > 0:
            return total
    if session.header is not None:
        for item in session.header.plan:
            if item.id == step_id:
                # C1 (review M5): written by the model: bounded (2 min by default)
                return min(float(item.dur), get_settings().etape_sans_voix_max_s)
    return 0.0


@router.post("/fil/{session_id}/suite", dependencies=OLD_ROUTE)
async def fil_next(session_id: str, body: SuiteBody) -> dict:
    return await _next_answer(session_id, body)


async def _next_answer(
    session_id: str, body: SuiteBody, on_temps: Callable[[dict], None] | None = None
) -> dict:
    """The answer of …/suite (F1: `on_temps`, each beat of the step while it is written)."""
    session, generator = _fil(session_id)
    events = [event_of(e.model_dump()) for e in body.events]
    voice = _VOICE.get(session_id)
    # B0g (DECISIONS 10/12): the step played (or skipped) counts at least its normal duration
    temps_routes.step_shown(session_id, body.after, _normal_seconds(session, body.after))
    if voice is not None and body.voix_active is not None:
        voice.enabled = body.voix_active
    try:
        found = await generator.next_step(
            session,
            body.after,
            events,
            body.mode,
            body.absents,
            on_temps=on_temps,
            awaited=body.attendu is not False,
        )
    except FilRequestError as err:
        temps_routes.failed(session_id)  # FIA1: the lesson stops here (the card)
        if on_temps is not None:  # F1: in a stream, told as a line
            return {"type": "error", "status": 422, "reason": str(err)}
        raise HTTPException(422, str(err)) from err
    except FilError as err:
        # S13n: the reason a lesson stops, in the API log too (lesson and step)
        log.warning(
            "fil %s: the step after %s could not be written: %s", session_id, body.after, err
        )
        temps_routes.failed(session_id)  # FIA1: no minute counted after the error
        return {"type": "error", "reason": str(err)}
    except Exception as err:  # noqa: BLE001 - S13z: never a bare 500, the cause is logged
        # the type of the failure (provider overload, timeout, a bug) with its traceback;
        # the browser tries once more by itself before showing the card
        log.exception(
            "fil %s: the step after %s failed (%s)", session_id, body.after, type(err).__name__
        )
        temps_routes.failed(session_id)  # FIA1: no minute counted after the error
        return {"type": "error", "reason": f"{type(err).__name__}: {str(err)[:160]}"}
    return _say(session_id, _counted_again(session_id, found))


@router.post("/fil/{session_id}/suite/flux")
async def fil_next_stream(session_id: str, body: SuiteBody) -> StreamingResponse:
    """F1: the same as POST …/suite, one JSON object per line: {"type": "temps", "step",
    "after", "revision"} each time a beat of the step is validated while it is written (the
    step made of the beats so far; its voice is asked), then the answer of …/suite."""
    _fil(session_id)

    async def lines():
        queue: asyncio.Queue = asyncio.Queue()
        task = asyncio.create_task(
            _next_answer(session_id, body, lambda out: queue.put_nowait(("temps", out)))
        )
        task.add_done_callback(lambda _t: queue.put_nowait(("done", None)))
        try:
            while True:
                kind, value = await queue.get()
                if kind == "temps":
                    yield json.dumps(_say(session_id, value), ensure_ascii=False) + "\n"
                    continue
                yield json.dumps(task.result(), ensure_ascii=False) + "\n"
                return
        finally:
            if not task.done():
                task.cancel()  # the browser left: the step itself goes on being written

    return StreamingResponse(lines(), media_type="application/x-ndjson", headers=SSE_HEADERS)


class IncidentBody(BaseModel):
    """S13n: why a lesson stopped in the browser (shown on its card), kept in the API log."""

    kind: str = Field(max_length=20)
    reason: str = Field(max_length=500)
    step: str = Field("", max_length=40)


# C4: the stages of the start seen by the browser, and the summary of the start (log, /cout)
SEEN_STAGES = {"mot": "1er mot joué", "etape1": "1er mot de l'étape 1"}
START_STAGES = (  # (key in /cout, stage of the clock)
    ("document_s", "document reçu"),
    ("pages_s", "pages lues"),
    ("generation_s", "génération"),  # R34: the start call sent (after the reading)
    ("plan_s", "plan"),
    ("first_beat_s", "1er temps"),
    ("first_voice_s", "1re voix prête"),
    ("first_word_s", "1er mot joué"),
    ("first_step_word_s", "1er mot de l'étape 1"),
    ("rest_s", "reste lu"),
)


def start_stages(session: FilSession) -> dict:
    """C4: the times of the start from the click (s), by stage; a stage not reached is left out."""
    clock = session.clock
    if clock is None:
        return {}
    return {key: clock.seen[stage] for key, stage in START_STAGES if stage in clock.seen}


class SeenBody(BaseModel):
    quoi: Literal["mot", "etape1"]
    depuis_ms: int = Field(ge=0, le=600_000)  # since the browser sent POST /generation/fil


@router.post("/fil/{session_id}/depart", status_code=204)
async def fil_seen(session_id: str, body: SeenBody) -> None:
    """C4: the browser played the first word at the board (`mot`: the programme or step 1)
    or the first word of step 1 (`etape1`): marked on the start's clock, then one line with
    every time of the start (journal) and `/cout` (`start_times.etapes`)."""
    session, _ = _fil(session_id)
    clock = session.clock
    if clock is None:
        return
    stage = SEEN_STAGES[body.quoi]
    if stage in clock.seen:
        return
    clock.mark(stage, "navigateur", at=clock.posted + body.depuis_ms / 1000)
    times = ", ".join(f"{k} {v:.1f}" for k, v in start_stages(session).items())
    log.info("start %s times: %s", session.id, times)


@router.post("/fil/{session_id}/intervention/temps", status_code=204)
async def fil_intervention_times(session_id: str, body: OralTimesBody) -> None:
    """O1: the times of an oral intervention seen by the browser, from the end of the speech
    (last words heard): final text sent, decision received, first sentence played, lesson
    resumed (None: not reached). Kept on the intervention of that turn (`/cout` →
    `interventions[].temps`) and one line in the journal."""
    session, _ = _fil(session_id)
    times = body.model_dump(exclude={"tour"})
    entry = next(
        (
            e
            for e in reversed(session.interventions)
            if body.tour is not None and e.get("tour") == body.tour
        ),
        None,  # no turn (an answer to the step's question): logged only
    )
    if entry is not None:
        entry["temps"] = times
    shown = ", ".join(
        f"{k} {v / 1000:.2f} s"
        for k, v in times.items()
        if isinstance(v, int | float) and not isinstance(v, bool)
    )
    if body.fin_texte:
        shown = f"{shown or '-'}, fin_texte {body.fin_texte}"
    log.info("intervention %s times (tour %s): %s", session.id, body.tour, shown or "-")


@router.post("/fil/{session_id}/intervention/trace", status_code=204)
async def fil_intervention_trace(session_id: str, body: traces.TraceBody) -> None:
    """Q1: the trace of an oral intervention, sent by the browser at its end (what it heard,
    the board before and after, the sentence said, the times), joined to what the API knows of
    the same turn (the path, the decision, its checks). Kept in memory (`/cout` →
    `interventions[].trace`, `/generation/fil/{id}/traces`); one journal line without the
    student's words."""
    session, _ = _fil(session_id)
    joined = None
    if body.tour is not None:
        joined = next((e for e in reversed(session.orders) if e.get("tour") == body.tour), None)
    if joined is None and not body.ordre:
        # R28: the turn's intervention, else the last one without times (never lost)
        joined = traces.unjoined(session.interventions, body.tour)
    trace = traces.build(body, joined, received_ms=int(time.time() * 1000), plan=_plan_ids(session))
    if joined is not None:
        joined["trace"] = trace
        if body.temps and "ordre" not in joined:
            joined["temps"] = dict(body.temps)  # O1: the times, as …/temps keeps them
    session.traces.append(trace)
    del session.traces[:-200]
    stages = traces.classify(session.traces)[-1]["categories"]
    log.info("intervention %s trace: %s", session.id, traces.journal_line(trace, stages))


@router.post("/fil/{session_id}/fluidite", status_code=204)
async def fil_fluidity(session_id: str, body: fluidite.FluidityBody) -> None:
    """F1: the waits of the player and the freezes of the page, measured by the browser (the
    last report is kept: it grows with the lesson). `/cout` → `fluidite` (p50, p95, targets)."""
    session, _ = _fil(session_id)
    session.fluidity = body.model_dump()
    found = fluidite.summary(session.fluidity, session.interventions)
    log.info(
        "fluidity %s: step p95 %s ms, beat gaps over 1 s %s, freezes %s",
        session.id,
        found["etape"]["p95_ms"],
        found["temps"]["plus_d_1_s"],
        found["gels"],
    )


@router.get("/fil/{session_id}/traces", dependencies=DEV_ONLY)
async def fil_traces(session_id: str) -> dict:
    """Q1 (`/dev/traces`): the traces of a lesson, each with its stages; never in
    production (the student's words are in them)."""
    if production(get_settings()):
        raise HTTPException(404, "Introuvable.")
    session, _ = _fil(session_id)
    done = traces.classify(session.traces)
    return {
        "id": session.id,
        "traces": done,
        **traces.summary(session.traces),
        "fluidite": fluidite.summary(session.fluidity, session.interventions),  # F1
    }


# FIA1: the stops of a lesson the browser reports (its card « Gribou n'a pas pu finir ce
# tableau »); `relance` (tried again unseen) and `gel` (a frozen page) are only logged
STOP_KINDS = {"echec", "preparation", "delai"}


@router.post("/fil/{session_id}/incident", status_code=204)
async def fil_incident(session_id: str, body: IncidentBody) -> None:
    """S13n: the browser reports a stop (`echec`, `preparation`, `delai`); logged, nothing else.
    The text is data written by the browser: one line, cut, never interpreted."""
    flat = " ".join(body.reason.split())
    if body.kind in STOP_KINDS and session_id in _FIL:  # FIA1: the card shown: no minute now
        temps_routes.failed(session_id)
    log.warning(
        "fil %s: lesson stopped in the browser (%s) at %s: %s",
        session_id[:40],
        body.kind,
        body.step or "-",
        flat,
    )


@router.post("/fil/{session_id}/tuteur")
async def fil_tutor(session_id: str, body: TutorBody) -> dict:
    """S11d: another tutor during the lesson. The voice changes for the next beats (the steps
    already written are said again with it, texts unchanged: ask their voice again); the tone
    from the next step written."""
    session, generator = _fil(session_id)
    settings = get_settings()
    tutor = tutor_for(settings, body.tuteur)
    generator.tone = tutor.tone()
    _META.setdefault(session_id, {})["tutor"] = tutor.public()  # R20: told after a reload
    if session.sensitive:  # S13k: the sobriety instruction stays with the new tutor
        generator.tone = f"{generator.tone}\n\n{safety.SOBER}".strip()
    voice = _VOICE.get(session_id)
    if voice is not None:
        # SV3: the new tutor's voice with its own provider, and its backup chain
        spec, chain = voice_chain(settings, tutor_voice(settings, tutor), tutor)
        tts = _tts_for(settings, spec)
        voice.switch(
            spec,
            tts if tts.name != voice.tts.name else None,
            _backups(settings, chain, tts),
            # SV6: in pieces only when VOIX_FLUX names the new tutor's provider
            flux=spec.provider in flux_providers(settings),
        )
    return {"type": "tutor", "tutor": tutor.public(), "voice": voice.spec.name if voice else ""}


@router.post("/fil/{session_id}/question", dependencies=[limit("intervention")])
async def fil_question(session_id: str, body: QuestionBody) -> dict:
    session, generator = _fil(session_id)
    events = [event_of(e.model_dump()) for e in body.events]
    try:
        out = await generator.ask(session, body.after, body.text, events, page=body.page or None)
        return _say(session_id, out)
    except FilRequestError as err:
        raise HTTPException(422, str(err)) from err


def _exchange_model(settings: Settings):
    """S12: the exchange model (ROLE_ECHANGES) and its provider (adaptation module)."""
    spec = get_registry(settings).get(settings.role_echanges)
    override = settings.llm_provider.strip().lower()
    return spec, get_llm(provider=spec.provider if override == "registre" else override)


async def _log_exchange(
    session: FilSession,
    generator: FilGenerator,
    spec: ModelSpec,
    step: str,
    label: str,
    found: Judgement | Decision,
) -> None:
    """The cost of a judgement / raised hand joins the lesson's (journal, /cout)."""
    usage = found.usage
    ok = found.verdict is not None if isinstance(found, Judgement) else found.ok
    record = CallRecord(
        lesson=session.id,
        role="echanges",
        model=spec.name,
        model_id=spec.id,
        attempt=label,
        step=step,
        input_tokens=usage.input_tokens,
        cache_read_tokens=usage.cache_read_tokens,
        cache_write_tokens=usage.cache_write_tokens,
        output_tokens=usage.output_tokens,
        thinking_tokens=usage.thinking_tokens,
        cost_usd=found.cost_usd,
        ttft_s=round(found.latency_s, 3),
        total_s=round(found.latency_s, 3),
        outcome="valide" if ok else "echec",
    )
    cause = getattr(found, "cause", "")
    if cause and not ok:  # S13ze: why it failed (error, timeout, format), never a text said
        cause = traces.redacted(cause)  # Q1: never the student's words in a journal
        record.escalation_reason = cause
        record.error_messages = [cause]
        log.warning("exchange failed (%s, %s, %s): %s", label, step, session.id, cause)
    if found.notes:  # P1: outside the contract: never silent (counted: `unknown_fields`)
        record.error_messages = [*record.error_messages, *found.notes]
        log.warning(
            "exchange outside the contract (%s, %s, %s): %s",
            label,
            step,
            session.id,
            "; ".join(found.notes),
        )
    generator.records.append(record)
    await generator.journal.add(record)


async def _spoken(session_id: str, key: str, text: str) -> dict | None:
    """A sentence of the model said at once in the lesson's voice (priority LIVE); None when
    the voice is off or the synthesis failed (the text is shown anyway)."""
    voice = _VOICE.get(session_id)
    if voice is None or not voice.enabled or not text:
        return None
    before = voice.priority
    voice.priority = Priority.LIVE
    try:
        return await voice.beat(key, text)
    except Exception:  # noqa: BLE001
        return None
    finally:
        voice.priority = before


def _over(session: FilSession) -> dict | None:
    """S12: ECHANGES_MAX reached: « je continue la leçon » (nothing asked to the model)."""
    limit = get_settings().echanges_max
    if session.exchanges >= limit:
        return {
            "type": "plafond",
            "exchanges": session.exchanges,
            "max": limit,
            "message": PLAFOND_TEXT,
        }
    session.exchanges += 1
    return None


# S13y: the calls cancelled (the student went on speaking: the answer prepared is thrown away)
# do not count in the student's ECHANGES_MAX exchanges; they have their own guards
INTERVENTION_CALLS_MAX = 60  # intervention calls started per lesson, cancelled ones included
CANCELLED_PER_QUESTION = 3  # prepared answers thrown away in a row: no more is prepared early


def _intervention_gate(session: FilSession, early: bool) -> dict | None:
    """S13y: the stream of an intervention may start (None), else what is answered instead.
    The exchange itself is counted when the answer is whole (`_over` counted it at the start)."""
    limit = get_settings().echanges_max
    if session.exchanges >= limit or session.intervention_calls >= INTERVENTION_CALLS_MAX:
        return {
            "type": "plafond",
            "exchanges": session.exchanges,
            "max": limit,
            "message": PLAFOND_TEXT,
        }
    if early and session.cancelled_run >= CANCELLED_PER_QUESTION:
        return {"type": "refus"}  # asked again at the end of the speech, with the final words
    session.intervention_calls += 1
    return None


def _log_cancelled(session: FilSession, generator: FilGenerator, step: str, why: str) -> None:
    """S13y: a cancelled intervention in the cost journal (its tokens, if any were paid before
    the abort, are not known: the line records the call, not a cost)."""
    session.cancelled += 1
    session.cancelled_run += 1
    spec = get_registry(get_settings()).get(get_settings().role_echanges)
    generator.records.append(
        CallRecord(
            lesson=session.id,
            role="echanges",
            model=spec.name,
            model_id=spec.id,
            attempt=f"intervention annulée ({why})",
            step=step,
            outcome="annule",
        )
    )
    log.info(
        "intervention cancelled (%s): %d cancelled, %d calls, %d exchanges (%s)",
        why,
        session.cancelled,
        session.intervention_calls,
        session.exchanges,
        session.id,
    )


@router.post("/fil/{session_id}/reponse", dependencies=[limit("intervention")])
async def fil_answer(session_id: str, body: AnswerBody) -> dict:
    """S12: the answer judged, by the code (choice, number, expression), else by the exchange
    model. {"type": "verdict", "verdict", "by", "missing", "relance", "voice", "exchanges",
    "max"}; verdict null: not judged (the solution is shown); {"type": "plafond"} past
    ECHANGES_MAX; R12: {"type": "question"} when the text is a question of the student (not
    judged: the browser sends it as an intervention)."""
    session, generator = _fil(session_id)
    step = session.find_step(body.step)
    if step is None or step.question is None:
        raise HTTPException(422, f"Pas de question à l'étape {body.step!r}.")
    if typed_question(step.question, body.text):
        # R12 (point 78): a question of the student, never judged: no exchange, no try
        # counted; the browser asks it as an intervention (the question of the step awaited)
        log.info("fil %s: question typed at %s, asked as an intervention", session.id, body.step)
        return {"type": "question"}
    over = _over(session)
    if over is not None:
        return over
    settings = get_settings()
    spec, llm = _exchange_model(settings)
    found = await judge(
        step.question,
        body.text,
        statement=session.request.statement,
        spec=spec,
        llm=llm,
        tone=generator.tone,
        gribou=body.gribou,
        wrong=body.faux,
        # R28: « je sais pas » again at this question: the answer explained; a hint is new
        unknown_before=sais_pas.count_before(session.answers, body.step),
        hints_given=sais_pas.hints_given(session.answers, body.step),
    )
    if found.by == "modele":
        await _log_exchange(session, generator, spec, body.step, "jugement", found)
    referent.count(session.referent)  # R16: an answer judged is one of the student's turns
    # O1: kept for the decision of a later intervention (« pourquoi c'est faux ? »)
    session.answers = [
        *session.answers[-19:],
        {
            "step": body.step,
            "text": body.text[:200],
            "verdict": found.public().get("verdict") or "",
            "relance": found.relance[:300],  # R28: never the same advice twice
        },
    ]
    voice = None
    if found.relance:
        voice = await _spoken(session_id, f"{body.step}-r{body.attempt}", found.relance)
    return {
        "type": "verdict",
        **found.public(),
        "voice": voice,
        "exchanges": session.exchanges,
        "max": settings.echanges_max,
    }


# S13: the mini-steps being written after an intervention « tableau », by lesson
_MINIS: dict[str, asyncio.Task] = {}


@router.post("/fil/{session_id}/intervention", dependencies=[*OLD_ROUTE, limit("intervention")])
async def fil_intervene(session_id: str, body: HandBody) -> dict:
    """S13: the student intervenes; the exchange model chooses the answer: `orale` (said),
    `recentrer` (said, back to the lesson) or `tableau` (a sentence, then a mini-step written in
    background: GET /fil/{id}/intervention/etape). `suite`: the prepared step kept or written
    again. {"type": "intervention", "forme", "dit", "voice", "suite", "exchanges", "max",
    "latency_s"} or {"type": "plafond"}."""
    session, generator = _fil(session_id)
    _wake(session_id)  # F1
    over = _over(session)
    if over is not None:
        return over
    if _late(session, body):  # C3: an older turn: no model asked
        return _stale(session, body)
    settings = get_settings()
    spec, llm = _exchange_model(settings)
    found = await decide(body.text, **_decide_args(session, generator, body, spec, llm))
    if _late(session, body):  # C3: the student spoke again meanwhile: nothing applied
        return _stale(session, body)
    return await _answered(session_id, session, generator, body, spec, found)


def _late(session: FilSession, body: HandBody) -> bool:
    """C3: `body` answers an older turn than the latest one seen (the latest is kept)."""
    if body.tour is None:
        return False
    if not body.early:  # an answer prepared from provisional words never takes the turn
        session.turn = max(session.turn, body.tour)
    return body.tour < session.turn


def _stale(session: FilSession, body: HandBody) -> dict:
    """C3: the answer of an older turn: ignored by the browser, nothing done here."""
    log.info("fil %s: answer of turn %s ignored (turn %s)", session.id, body.tour, session.turn)
    return {"type": "stale", "tour": body.tour, "revision": session.plan_rev}


def _awaiting(session: FilSession, body: HandBody) -> bool:
    """R11: the question of the step `body.after` awaits the student's answer (what the
    browser says it presented)."""
    asked = " ".join((body.etat.question if body.etat else "").split())
    step = session.find_step(body.after) if asked else None
    if step is None or step.question is None:
        return False
    return asked == " ".join(step.question.ask.split())[:400]


def _known_verdict(session: FilSession, body: HandBody) -> str:
    """I3: the student speaks while the question of the step awaits his answer: the code's
    judgement of his words when it can decide (a number, an expression, a choice), the
    verdict the tutor must keep; "" otherwise (free text, another question, nothing pending)."""
    asked = " ".join((body.etat.question if body.etat else "").split())
    step = session.find_step(body.after) if asked else None
    if step is None or step.question is None:
        return ""
    if asked != " ".join(step.question.ask.split())[:400]:
        return ""
    try:
        found = by_code(step.question, body.text)
    except Exception:  # noqa: BLE001 - an unreadable answer: the model judges
        return ""
    return found.verdict if found is not None else ""


def _plan_ids(session: FilSession) -> list[str]:
    return [p.id for p in session.header.plan] if session.header else []


def _presented(session: FilSession, body: HandBody) -> PresentationState:
    """I1: the state really presented when the student spoke (never what is only generated).
    R16: the last exchange first, and the clarifying question pending."""
    return present(
        last=referent.last_exchange(session.referent, body.after, _plan_ids(session)),
        clarify=referent.pending(session.referent),
        verdict=_known_verdict(session, body),
        plan=[(p.id, p.title) for p in session.header.plan] if session.header else [],
        after=body.after,
        shown=body.etat,
        board=[(b.id, b.texte, b.type) for b in body.tableau],
        events=[e.model_dump() for e in body.events],
        attempts=session.interventions,
        sentence=body.sentence,
        answers=session.answers,
    )


PLAN_SAID_CHARS = 120  # R33: the start of what a step said, shown with its title


def plan_lines(session: FilSession) -> list[str]:
    """R33 (trial of 12/12 17 h 45): the plan as the decision sees it: each title and, for a
    step already written, the start of what it said (an order that describes the step, « là où
    tu parlais de la pente », finds it). Model text, never the student's."""
    if session.header is None:
        return []
    said = {s.id: " ".join(" ".join(b.say for b in s.beats).split()) for s in session.steps}
    out = []
    for p in session.header.plan:
        text = said.get(p.id, "")
        if len(text) > PLAN_SAID_CHARS:
            text = text[:PLAN_SAID_CHARS].rsplit(" ", 1)[0] + "…"
        out.append(f"{p.title} — « {text} »" if text else p.title)
    return out


def _decide_args(session: FilSession, generator: FilGenerator, body: HandBody, spec, llm) -> dict:
    plan = plan_lines(session)
    title = ""
    if session.header is not None:
        title = next((p.title for p in session.header.plan if p.id == body.after), "")
    return {
        "statement": for_decision(session.request.statement),  # R10 (feedback 68)
        "plan": plan,
        "step_title": title,
        "sentence": body.sentence,
        "spec": spec,
        "llm": llm,
        "tone": generator.tone,
        "openings": session.openings,
        "mode": session.request.mode,
        "board": [(b.id, b.texte, b.type) for b in body.tableau],
        "state": _presented(session, body),
    }


@router.post("/fil/{session_id}/intervention/flux", dependencies=[limit("intervention")])
async def fil_intervene_stream(session_id: str, body: HandBody) -> StreamingResponse:
    """S13m: the same intervention, the decision streamed (one JSON object per line):
    {"type": "forme", "forme"} as soon as it is known (an annex page opens at once),
    {"type": "debut", "text", "voice"} the first sentence of an oral answer (I2: no restated
    question before it), then the same answer as POST …/intervention (or "plafond")."""
    session, generator = _fil(session_id)
    over = _intervention_gate(session, body.early)
    call = session.intervention_calls  # S13y: names the voices of this call (never reused)
    _wake(session_id)  # F1: the voice's connection opened while the model decides
    mini_before = _MINIS.get(session_id)
    counted: list[bool] = []  # S13ze: the exchange was counted (taken back if the answer fails)

    async def lines():
        if over is not None:
            yield json.dumps(over, ensure_ascii=False) + "\n"
            return
        if _late(session, body):  # C3: an older turn: no model asked
            yield json.dumps(_stale(session, body)) + "\n"
            return
        done = False
        why = "coupée"
        try:
            async for line in answer():
                yield line
            done = True
        except Exception as err:  # noqa: BLE001 - S13ze: told to the browser, which asks again
            log.exception("intervention stream failed (%s)", session.id)
            if counted:
                session.exchanges = max(0, session.exchanges - 1)
            reason = why = f"erreur {type(err).__name__}"
            yield json.dumps({"type": "error", "reason": reason}) + "\n"
        finally:
            if not done:
                # S13y: aborted by the browser: not one of the student's exchanges, and the
                # mini-step this call may have started is cancelled (nothing more is paid)
                task = _MINIS.get(session_id)
                if task is not None and task is not mini_before:
                    _MINIS.pop(session_id, None)
                    task.cancel()
                _log_cancelled(session, generator, body.after, why)

    async def answer():
        spec, llm = _exchange_model(get_settings())
        args = _decide_args(session, generator, body, spec, llm)
        queue: asyncio.Queue[tuple[str, Any]] = asyncio.Queue()

        spoken_first: list[str] = []

        async def first(text: str) -> None:  # S13r: the first sentence's voice, at once
            spoken_first.append(text)
            voice = await _spoken(session_id, f"intc{call}d", text)
            await queue.put(("debut", {"type": "debut", "text": text, "voice": voice}))

        async def model() -> None:
            async for kind, value in decide_stream(body.text, **args):
                if kind == "debut":
                    tasks.append(asyncio.create_task(first(value)))
                else:
                    await queue.put((kind, value))

        tasks: list[asyncio.Task] = []
        reading = asyncio.create_task(model())
        found: Decision | None = None
        try:
            while found is None:
                kind, value = await queue.get()
                if kind == "decision":
                    found = value
                elif kind == "forme":
                    yield json.dumps({"type": "forme", "forme": value}) + "\n"
                else:
                    yield json.dumps(value, ensure_ascii=False) + "\n"
            for task in tasks:  # the first sentence always comes before the answer
                await task
            while not queue.empty():
                _, value = queue.get_nowait()
                yield json.dumps(value, ensure_ascii=False) + "\n"
        finally:
            reading.cancel()
        said_first = spoken_first[0] if spoken_first else ""
        if _late(session, body):  # C3: the student spoke again meanwhile: nothing applied
            yield json.dumps(_stale(session, body)) + "\n"
            return
        session.exchanges += 1  # S13y: counted once the answer is whole
        counted.append(True)
        if not body.early:
            session.cancelled_run = 0
        out = await _answered(session_id, session, generator, body, spec, found, said_first)
        persist(session_id)  # R20: the decision applied: kept
        yield json.dumps(out, ensure_ascii=False) + "\n"

    return StreamingResponse(lines(), media_type="application/x-ndjson", headers=SSE_HEADERS)


@router.post("/fil/{session_id}/intervention/parole", dependencies=[limit("intervention")])
async def fil_intervene_speech(session_id: str, body: HandBody) -> StreamingResponse:
    """V2 (« parler d'abord, agir ensuite », INTERVENTION_MODE=parole): the speech (a) and the
    actions (b) decided in parallel, one JSON object per line:
    {"type": "phrase", "text", "voice", "index"} each sentence to say, as soon as it is written
    and filtered by the code (`reaction`: the code's cached reaction to a verdict it knows);
    {"type": "actions", "tableau", "ecrire"} once (b) is known (the board acts, carried out at
    the end of the sentence being said; `ecrire`: a mini-step begins, the speech stops at the
    end of its sentence); {"type": "fin", …} the same fields as POST …/intervention, plus
    `fait` (the cached phrase that announces the action done), `solution` (« je sais pas » a
    second time: the solution of the step), `reparations`. {"type": "plafond"} past the cap;
    409 while INTERVENTION_MODE is « decision »."""
    session, generator = _fil(session_id)
    settings = get_settings()
    if settings.intervention_mode.strip().lower() != "parole":
        raise HTTPException(409, "Chemin « parole » désactivé (INTERVENTION_MODE=decision).")
    over = _intervention_gate(session, body.early)
    call = session.intervention_calls
    _wake(session_id)  # F1: the voice's connection opened while the model speaks
    mini_before = _MINIS.get(session_id)
    counted: list[bool] = []

    async def lines():
        if over is not None:
            yield json.dumps(over, ensure_ascii=False) + "\n"
            return
        if _late(session, body):
            yield json.dumps(_stale(session, body)) + "\n"
            return
        done = False
        why = "coupée"
        try:
            async for line in answer():
                yield json.dumps(line, ensure_ascii=False) + "\n"
            done = True
        except Exception as err:  # noqa: BLE001 - told to the browser
            log.exception("intervention (parole) failed (%s)", session.id)
            if counted:
                session.exchanges = max(0, session.exchanges - 1)
            reason = why = f"erreur {type(err).__name__}"
            yield json.dumps({"type": "error", "reason": reason}) + "\n"
        finally:
            if not done:
                task = _MINIS.get(session_id)
                if task is not None and task is not mini_before:
                    _MINIS.pop(session_id, None)
                    task.cancel()
                _log_cancelled(session, generator, body.after, why)

    async def answer():
        ctx, before = _speech_context(session, generator, body)
        speech, acting, escalade = _speech_models(settings)
        tutor = _session_tutor(session_id)
        index = 0
        reaction = _verdict_reaction(tutor, ctx)
        if reaction is not None:
            text, voice = reaction[0], await _cached_voice(session_id, reaction[0])
            yield {"type": "phrase", "text": text, "voice": voice, "index": -1, "reaction": True}
        outcome: tour_parole.Outcome | None = None
        async for kind, value in tour_parole.run(
            ctx, speech, acting, escalade, dont_know_before=before
        ):
            if kind == "phrase":
                voice = await _spoken(session_id, f"intp{call}-{index}", value)
                yield {"type": "phrase", "text": value, "voice": voice, "index": index}
                index += 1
            elif kind == "actions":
                yield _actions_line(value, ctx)
            else:
                outcome = value
        assert outcome is not None
        if _late(session, body):  # C3: the student spoke again meanwhile: nothing applied
            yield _stale(session, body)
            return
        await _log_speech(session, generator, body.after, outcome)
        session.exchanges += 1
        counted.append(True)
        if not body.early:
            session.cancelled_run = 0
        found = outcome.decision
        out = await _answered(
            session_id, session, generator, body, speech[0], found, " ".join(outcome.said), True
        )
        entry = session.interventions[-1]
        entry |= {
            "chemin": "parole",
            "reparations": list(outcome.repairs),
            "parole_ms": dict(outcome.ms),  # V2: first sentence, end of (a), (b) known
            "appels": outcome.calls,
            "escalade": bool(outcome.acted and outcome.acted.escalated),
            "actions_ok": bool(outcome.acted.ok) if outcome.acted else None,
        }
        if ctx.dont_know:  # R28: « je sais pas » counted at this question (the second: solution)
            session.answers = [
                *session.answers[-19:],
                {
                    "step": body.after,
                    "text": body.text[:200],
                    "verdict": "faux",
                    "relance": " ".join(outcome.said)[:300],
                },
            ]
        fait = await _fait(session_id, tutor, outcome.fait)
        persist(session_id)  # R20: the decision applied: kept
        yield {
            **out,
            "type": "fin",
            "chemin": "parole",
            "dit": " ".join(outcome.said) if found.ok else out["dit"],
            "fait": fait,
            "solution": outcome.solution,
            "silence": outcome.silent,
            "reparations": list(outcome.repairs),
        }

    return StreamingResponse(lines(), media_type="application/x-ndjson", headers=SSE_HEADERS)


@router.post("/fil/{session_id}/agent", dependencies=[limit("intervention")])
async def fil_agent(session_id: str, body: HandBody) -> StreamingResponse:
    """AG1 (the tutor-agent, docs/recherche/AG0-agent.md § 1.4): one turn of the agent for the
    student's message, one JSON object per line:
    {"type": "phrase", "text", "voice", "index"} each sentence to say, as soon as it is whole;
    {"type": "outil", "nom", "args", "effet"} each tool carried out, in order (`effet`: what
    the browser does: `tableau` board acts at the end of the sentence being said, `ecrire` a
    mini-step begins, `plan` the plan rewritten (sent whole at the end), `revenir`, `attendre`,
    `pause`, `vitesse`, `refus`); {"type": "fin", "tour", "revision", "cout", …} the same fields
    as POST …/intervention (`plan`, `revenir`, `forme`, `actions_tableau`, `decision`…).
    {"type": "plafond"} past the caps; 409 when the lesson did not start with the agent; 422
    when the provider takes no tools."""
    session, generator = _fil(session_id)
    if not session.agent:
        raise HTTPException(409, "Cette leçon n'est pas en mode agent (TUTEUR_AGENT).")
    settings = get_settings()
    spec, llm = _agent_model(settings)
    if not llm.supports_tools:
        raise HTTPException(
            422, f"Outils non pris en charge par le fournisseur « {llm.name} » (ROLE_AGENT)."
        )
    over = _intervention_gate(session, body.early)
    call = session.intervention_calls
    _wake(session_id)  # F1: the voice's connection opened while the model speaks
    mini_before = _MINIS.get(session_id)

    async def lines():
        if over is not None:
            yield json.dumps(over, ensure_ascii=False) + "\n"
            return
        if _late(session, body):
            yield json.dumps(_stale(session, body)) + "\n"
            return
        done = False
        why = "coupée"
        try:
            async for line in turn():
                yield json.dumps(line, ensure_ascii=False) + "\n"
            done = True
        except Exception as err:  # noqa: BLE001 - told to the browser
            log.exception("agent turn failed (%s)", session.id)
            reason = why = f"erreur {type(err).__name__}"
            yield json.dumps({"type": "error", "reason": reason}) + "\n"
        finally:
            if not done:
                task = _MINIS.get(session_id)
                if task is not None and task is not mini_before:
                    _MINIS.pop(session_id, None)
                    task.cancel()
                _log_cancelled(session, generator, body.after, why)

    async def turn():
        state = _presented(session, body)
        playing = generator.playing(session, body.after)
        plan = session.header.plan if session.header is not None else []
        lesson = agent_state.Lesson(
            mode=session.request.mode,
            statement=for_decision(session.request.statement),
            level=session.request.level or "",
            programme=agent_state.programme_of(
                plan, set(session.ids()), session.origin.get(body.after, body.after)
            ),
            beat=body.beat,
            board=[(b.id, b.texte, b.type) for b in body.tableau],
            sentence=body.sentence,
            log=session.agent_log,
        )
        message = agent_state.message(lesson, state, body.text)
        events = [event_of(e.model_dump()) for e in body.events]

        def start_mini(quoi: str, genre: str, said: str) -> bool:
            # AG1: written now, the step being played cut at its beat (never « after it »)
            _MINIS[session_id] = _replace_task(
                session_id,
                generator.ask(
                    session,
                    body.after,
                    body.text,
                    events,
                    keep=True,
                    hint=f"{said} (Au tableau, {genre} : {quoi})".strip(),
                    flux=_mini_flux(session_id),
                    cut=body.beat,
                    waiting=_awaiting(session, body),
                ),
            )
            return True

        executor = AgentExecutor(
            session,
            generator,
            body.after,
            body.beat,
            register.context_of(state),
            playing,
            start_mini,
            late=lambda: body.tour is not None and body.tour < session.turn,
        )
        index = 0
        spent: agent_turn.Spent | None = None
        request = agent_turn.request(spec, message, generator.tone)
        async for kind, value in agent_turn.run(request, spec, llm, executor):
            if kind == "phrase":
                voice = await _spoken(session_id, f"ag{call}-{index}", value)
                yield {"type": "phrase", "text": value, "voice": voice, "index": index}
                index += 1
            elif kind == "outil":
                yield value.line()
            else:
                spent = value
        assert spent is not None
        await _log_agent(session, generator, spec, body.after, spent)
        out = executor.out
        if not spent.ok and not spent.said and not out.results:
            # nothing said nor done: the browser asks once more (S13ze), then waits
            yield {"type": "error", "reason": f"agent : {spent.cause.split(':', 1)[0]}"}
            return
        session.exchanges += 1
        if not body.early:
            session.cancelled_run = 0
        said = " ".join(spent.said)
        if out.refused:  # S13k: logged without the text
            safety.log_refusal(session.id, out.category, "agent")
        session.agent_log = [
            *session.agent_log[-11:],
            {"eleve": body.text[:300], "dit": said[:400], "outils": out.results[:8]},
        ]
        session.interventions.append(
            {
                "step": body.after,
                "forme": "tableau" if out.mini else "orale",
                "suite": "garder",
                "ok": spent.ok,
                "latency_s": spent.latency_s,
                "cost_usd": spent.cost_usd,
                "tour": body.tour,
                "debut_s": spent.first_s,
                "repris": False,
                "chemin": "agent",
                "decision": {},
                "controles": [] if spent.ok else [traces.redacted(spent.cause)[:200]],
                "redemande": None,
                "reparations": [],
                "outils": [r["nom"] for r in out.results],
            }
        )
        failed = out.impossible and not any(
            not r["resultat"].startswith(("impossible", "interrompu")) for r in out.results
        )
        impossible = f"Je n'ai pas pu le faire : {out.impossible}." if failed else ""
        persist(session_id)  # R20: the turn applied: kept
        yield {
            "type": "fin",
            "chemin": "agent",
            "tour": body.tour,  # C3: the turn it answers
            "revision": session.plan_rev,
            "cout": spent.cost_usd,
            "refus": out.refused,
            "forme": "tableau" if out.mini else "orale",
            "page": None,
            "reprendre": "",
            "dit": said,
            "voice": None,  # said sentence by sentence already
            "debut": "",
            "montrer": [],
            "effacer": [],
            "verifie": "",
            "reponses_rapides": out.quick,
            "reprise": "",
            "reprise_voice": None,
            "decision": {
                "reponse": "repondre" if said or out.results else "taire",
                "reprise": out.resume,
                "actions": list(out.actions),
                "intentions": [],
            },
            "suite": "garder",
            "plan": out.plan,
            "revenir": out.back,
            "actions_tableau": out.acts,
            "impossible": impossible,
            "impossible_voice": (
                await _spoken(session_id, f"ag{call}x", impossible) if impossible else None
            ),
            "examen_rang": None,
            "exchanges": session.exchanges,
            "max": settings.echanges_max,
            "latency_s": spent.latency_s,
            "fin": False,
            "entrainement": "",
            "entrainement_precision": "",
            "fait": None,
            "solution": False,
            "silence": not said,
        }

    return StreamingResponse(lines(), media_type="application/x-ndjson", headers=SSE_HEADERS)


def _agent_model(settings: Settings):
    """AG1: the agent's model (ROLE_AGENT) and its provider (the adaptation module)."""
    spec = get_registry(settings).get(settings.role_agent)
    override = settings.llm_provider.strip().lower()
    return spec, get_llm(provider=spec.provider if override == "registre" else override)


async def _log_agent(
    session: FilSession,
    generator: FilGenerator,
    spec: ModelSpec,
    step: str,
    spent: "agent_turn.Spent",
) -> None:
    """AG1: the turn's model call in the cost journal (`step="agent"`, the step it was said
    during in `attempt`); its cause when it failed (never the student's words)."""
    session.agent_cost_usd = round(session.agent_cost_usd + spent.cost_usd, 6)
    record = CallRecord(
        lesson=session.id,
        role="agent",
        model=spec.name,
        model_id=spec.id,
        attempt=f"agent:{step}"[:60],
        step="agent",
        input_tokens=spent.usage.input_tokens,
        cache_read_tokens=spent.usage.cache_read_tokens,
        cache_write_tokens=spent.usage.cache_write_tokens,
        output_tokens=spent.usage.output_tokens,
        thinking_tokens=spent.usage.thinking_tokens,
        cost_usd=spent.cost_usd,
        ttft_s=spent.first_s,
        total_s=spent.latency_s,
        outcome="valide" if spent.ok else "echec",
    )
    if not spent.ok:
        cause = traces.redacted(spent.cause)
        record.escalation_reason = cause
        record.error_messages = [cause]
        log.warning("agent turn failed (%s, %s): %s", step, session.id, cause)
    generator.records.append(record)
    await generator.journal.add(record)


def _intervention_path(settings: Settings, session: FilSession | None = None) -> str:
    """V3: « parole » (POST …/intervention/parole) or « decision » (…/intervention/flux). AG1:
    « agent » (POST …/agent) for a lesson started with the agent (`FilSession.agent`)."""
    if session is not None and session.agent:
        return "agent"
    return "parole" if settings.intervention_mode.strip().lower() == "parole" else "decision"


def agent_on(settings: Settings, admin: bool) -> bool:
    """AG1: TUTEUR_AGENT « 1 » (everybody), « admin » (ADMIN_EMAILS only) or « 0 » (nobody)."""
    value = settings.tuteur_agent.strip().lower()
    return value == "1" or (value == "admin" and admin)


def _speech_models(settings: Settings):
    """V2: (a) ROLE_PAROLE, (b) ROLE_ACTIONS and its escalation ROLE_ACTIONS_ESCALADE (None
    when empty), each with its provider (the adaptation module)."""
    registry = get_registry(settings)
    override = settings.llm_provider.strip().lower()

    def pair(name: str):
        spec = registry.get(name)
        return spec, get_llm(provider=spec.provider if override == "registre" else override)

    escalade = settings.role_actions_escalade.strip()
    return (
        pair(settings.role_parole),
        pair(settings.role_actions),
        pair(escalade) if escalade else None,
    )


def _speech_context(
    session: FilSession, generator: FilGenerator, body: HandBody
) -> tuple[SpeechContext, int]:
    """V2: what (a) and (b) receive (the same state presented as the decision path), and the
    « je sais pas » already said at the question awaited (R28)."""
    args = _decide_args(session, generator, body, None, None)
    dont_know = _awaiting(session, body) and sais_pas.dont_know(body.text)
    step = session.find_step(body.after)
    hints = list(step.question.hints) if step is not None and step.question is not None else []
    ctx = SpeechContext(
        heard=body.text,
        statement=args["statement"],
        plan=args["plan"],
        step_title=args["step_title"],
        sentence=body.sentence,
        mode=args["mode"],
        board=args["board"],
        state=args["state"],
        tone=generator.tone,
        openings=list(session.openings),
        dont_know=dont_know,
        hints_given=sais_pas.hints_given(session.answers, body.after) if dont_know else [],
        hints=hints,
    )
    before = sais_pas.count_before(session.answers, body.after) if dont_know else 0
    return ctx, before


def _session_tutor(session_id: str) -> Tutor | None:
    """The tutor of the lesson (its cached phrases), the default one when not told."""
    meta = _META.get(session_id) or {}
    tutor = meta.get("tutor") or {}
    return get_tutors(get_settings()).get(tutor.get("id") if isinstance(tutor, dict) else None)


_REACTIONS = {"juste": "bonne", "presque": "presque", "faux": "erreur"}


def _verdict_reaction(tutor: Tutor | None, ctx: SpeechContext) -> tuple[str, str] | None:
    """V2: the code's verdict of the student's answer, said first by a cached phrase (R31);
    the speech goes on knowing it (never « je sais pas »: its own path)."""
    known = ctx.state.verdict if ctx.state is not None else ""
    situation = _REACTIONS.get(known)
    if tutor is None or situation is None or ctx.dont_know:
        return None
    variants = tutor.relances.get(situation, ())
    if not variants:
        return None
    return variants[pick(len(variants), None)], situation


async def _cached_voice(session_id: str, text: str) -> dict | None:
    """A cached phrase in the lesson's voice, from the cache only (never synthesized now)."""
    voice = _VOICE.get(session_id)
    if voice is None or not voice.enabled:
        return None
    try:
        return await voice.cached_beat(text)
    except Exception:  # noqa: BLE001 - its text is shown anyway
        return None


async def _fait(session_id: str, tutor: Tutor | None, situation: str) -> dict | None:
    """V2: the cached phrase of the tutor that announces the action done (`fait_*`)."""
    if not situation or tutor is None:
        return None
    variants = tutor.relances.get(situation, ())
    if not variants:
        return None
    i = pick(len(variants), None)
    text = variants[i]
    return {"cle": f"{situation}.{i}", "text": text, "voice": await _cached_voice(session_id, text)}


def _actions_line(acted: Acted, ctx: SpeechContext) -> dict:
    """V2: the board acts known before the speech ends (carried out at the end of the sentence
    being said) and the mini-step that begins (`ecrire`)."""
    actes = acted.actes
    if actes.refus:
        return {"type": "actions", "tableau": [], "ecrire": None, "refus": True}
    acts = [
        register.Act(nom=a.nom, cible=a.cible, valeur=a.valeur, etape=a.etape)
        for a in actes.tableau
        if a.nom != "ecrire"
    ]
    kept, _ = register.check(acts, register.context_of(ctx.state))
    write = actes.writes
    return {
        "type": "actions",
        "tableau": register.board_acts(kept),
        "ecrire": {"quoi": write.quoi, "type": write.type} if write is not None else None,
        "refus": False,
    }


@dataclass
class _Spent:
    """One call of the speech path, for the cost journal (`_log_exchange` reads these)."""

    usage: Usage
    cost_usd: float
    latency_s: float
    ok: bool
    cause: str = ""
    notes: list[str] = field(default_factory=list)


async def _log_speech(
    session: FilSession, generator: FilGenerator, step: str, outcome: tour_parole.Outcome
) -> None:
    """V2: the calls of the turn in the cost journal, each with its model."""
    registry = get_registry(get_settings())
    spoken, acted = outcome.speech, outcome.acted
    if spoken is not None:
        spec = registry.get(spoken.model) if spoken.model else None
        if spec is not None:
            spent = _Spent(spoken.usage, spoken.cost_usd, spoken.latency_s, spoken.ok, spoken.cause)
            await _log_exchange(session, generator, spec, step, "intervention:parole", spent)
    if acted is not None and acted.calls:
        esc = acted.escalation
        if esc is not None:  # Haiku first, then the escalation
            esc_spec, esc_usage, esc_cost = esc
            first = _Spent(
                _minus_usage(acted.usage, esc_usage),
                round(acted.cost_usd - esc_cost, 6),
                acted.latency_s,
                True,
            )
            await _log_exchange(
                session,
                generator,
                registry.get(get_settings().role_actions),
                step,
                "intervention:actions",
                first,
            )
            spent = _Spent(esc_usage, round(esc_cost, 6), acted.latency_s, acted.ok, acted.cause)
            await _log_exchange(
                session, generator, esc_spec, step, "intervention:actions_escalade", spent
            )
        else:
            spec = registry.get(acted.model) if acted.model else None
            if spec is not None:
                spent = _Spent(
                    acted.usage,
                    acted.cost_usd,
                    acted.latency_s,
                    acted.ok,
                    acted.cause,
                    [f"actions: {n}" for n in acted.notes][:6],
                )
                label = "intervention:actions" + ("_escalade" if acted.escalated else "")
                await _log_exchange(session, generator, spec, step, label, spent)


def _minus_usage(a: Usage, b: Usage) -> Usage:
    from dataclasses import fields as dc_fields

    return Usage(**{f.name: getattr(a, f.name) - getattr(b, f.name) for f in dc_fields(Usage)})


async def _answered(
    session_id: str,
    session: FilSession,
    generator: FilGenerator,
    body: HandBody,
    spec,
    found: Decision,
    said_first: str = "",
    logged: bool = False,
) -> dict:
    """S13: what is done with the decision (said, refocus, a mini-step) and its answer.
    V2: `logged`, its calls already in the cost journal (the speech and the actions apart)."""
    settings = get_settings()
    if (
        not logged and found.failed is not None
    ):  # S13ze: the first attempt failed: logged with its cause
        await _log_exchange(session, generator, spec, body.after, "intervention", found.failed)
        await _log_exchange(session, generator, spec, body.after, "intervention:essai_2", found)
    elif not logged:
        await _log_exchange(session, generator, spec, body.after, "intervention", found)
    if first := opening(found):  # I2: to vary the next answers' openings
        session.openings.append(first)
    # R16: what the request refers to (the last answer, kept before this one replaces it)
    last = referent.last_exchange(session.referent, body.after, _plan_ids(session))
    if not body.early:
        referent.count(session.referent, body.tour)
    referent.record(session.referent, body.text, found, body.after, _plan_ids(session))
    if found.ok and found.about == "reponse" and found.forme == "tableau":
        found.suite = "garder"  # the explanation written: never the step written again
    said = found.said() if found.ok else HAND_FAILED
    if found.refused:  # S13k: logged without the text
        safety.log_refusal(session.id, found.category, "intervention")
    session.interventions.append(
        {
            "step": body.after,  # I1: the explanations already tried on a step
            "forme": found.forme,
            "suite": found.suite,
            "ok": found.ok,
            "latency_s": round(found.latency_s, 3),
            "cost_usd": found.cost_usd,
            "tour": body.tour,  # O1: the browser's times of this turn come later (…/temps)
            "debut_s": found.first_s,  # O1: the first sentence of `dit` streamed (0: none)
            "repris": bool(found.failed),  # O1: asked a second time (refused by the contract)
            # Q1: the path, the decision carried out and the checks that refused it (trace)
            "chemin": traces.path_of(found),
            "decision": traces.decision_of(found),
            "controles": traces.checks_of(found),
            # R29: the control that refused the first decision, the code's repairs
            "redemande": traces.retry_of(found),
            "reparations": list(found.repairs),
        }
    )
    events = [event_of(e.model_dump()) for e in body.events]
    playing = generator.playing(session, body.after)  # S13j: committed if prepared
    replanned: dict | None = None
    exam_to: int | None = None
    if (
        found.ok
        and session.exam_notions
        and (found.resume == "replanifier" or other_notion_asked(body.text))
    ):
        # R10 (feedback 68, exception): a board of « Mon examen »: another notion of the page
        # is opened on its own board of the page (the browser goes there), nothing rewritten
        exam_to = exam_target(found.title, body.text, session.exam_notions, session.exam_rank)
        if exam_to is not None:
            name = exam_notion(session.exam_notions[exam_to])
            found.resume, found.plan, found.title, found.skip, found.suite = (
                "auto",
                [],
                "",
                False,
                "garder",
            )
            found.forme, found.verifie, found.reprise, found.write = "orale", "", "", ""
            found.dit = f"D'accord, on passe à {name}."
            said = found.said()
            found.known, found.drop = "", []
    known_said = found.known or found.drop
    if found.ok and known_said and playing and (found.resume == "replanifier" or found.skip):
        # R8 (point 57): « je connais déjà les arbres »: the steps covering it left out; R9:
        # and the steps or sub-notions the decision lists with it (`sauter`)
        titles = generator.without_known(session, body.after, found.known, found.plan, found.drop)
        if titles is not None:
            found.plan, found.resume, found.skip = titles, "replanifier", True
    if found.ok and found.forward and _forward_reached(session, found):
        # R35 (point 7): « recommence » then « va à l'étape 2 »: a step already played is gone
        # back to (the board of every step before it drawn again), never skipped to (the step
        # played was cut there, empty, and the plan written again)
        found.back_to, found.forward = found.forward, 0
    ahead = _step_ahead(session, found) if playing else None
    if ahead:
        # C2: « va à l'étape 5 » past the step played: the steps before it are skipped (struck
        # on the programme), the plan goes on from it, no model asked to plan again
        before = generator.remaining(session, body.after)
        replanned = await generator.replan(session, body.after, ahead, cut=body.beat, skip=True)
        if replanned is not None:  # C3: the plan before the jump (« annule » brings it back)
            replanned["saut"] = {"de": body.after, "avant": before, "apres": ahead}
    elif found.ok and found.resume == "replanifier" and found.plan:
        # S13zb / C1 (I2): the student wanted something else (another notion, another way
        # on): the rest of the plan rewritten whatever the form of the answer (before, only
        # an oral answer did it: « au tableau » went back to the old plan)
        # R4: another notion: the step being played stops after its beat (the sentence said)
        replanned = await generator.replan(
            session,
            body.after,
            found.plan,
            found.title,
            cut=body.beat if playing else None,
            skip=found.skip,  # R6: same notion, the step useless: cut too
        )
    elif found.ok and found.skip and playing and found.forme == "orale":
        # R6 (DECISIONS 10/12 9 h 31): « j'ai compris, passe », « on avance »: the step being
        # played stops at the end of the sentence said, the plan stays (sent like a change of
        # plan: the browser cuts the voice and asks the next step at once)
        replanned = await generator.skip_rest(session, body.after, body.beat)
    # R18 (DECISIONS 10/12 23 h 15): an annex page open: an answer on the board is written on
    # it (never a second page); a change of the main board's subject follows its own rules
    page = body.etat.page if body.etat else ""
    root = generator.open_page(session, page) if page else None
    on_page = root is not None and replanned is None and found.ok
    if found.forme == "autrement" and playing:  # S13b: the step explained another way, at once
        _mini_task(
            session_id,
            generator,
            session,
            body.after,
            body.text,
            events,
            "autrement",
            beat=body.beat,
        )
        voice = None
    elif found.forme == "autrement":
        found.forme = "orale"
        voice = await _spoken(session_id, f"int{session.exchanges}", said)
        found.reprise = ""
    elif found.forme == "tableau" and (playing or on_page):
        _MINIS[session_id] = _replace_task(
            session_id,
            generator.ask(
                session,
                body.after,
                body.text,
                events,
                keep=found.suite == "garder" or on_page,
                # I3: what the decision said it writes, carried to the mini-step; R16: the
                # explanation just given, when the request is about it
                hint=" ".join(
                    [
                        f"{said} (Au tableau : {found.write})" if found.write else said,
                        referent.hint(found, last) if found.about == "reponse" else "",
                    ]
                ).strip(),
                flux=_mini_flux(session_id),  # F1: written beat by beat
                cut=None if on_page else body.beat,  # S13j: at once, after the beat played
                waiting=not on_page and _awaiting(session, body),  # R11: while « À toi » awaits
                page=root if on_page else None,  # R18: on the page open
            ),
        )
        voice = None
    else:
        if replanned is None and found.suite == "reecrire":
            await generator.drop_prepared(session, body.after)
        # S13r: its first sentence already said (streamed): only the rest is voiced.
        # S13ze: sentence by sentence: none is said twice (before, a first sentence that did
        # not open `said` to the letter was said again with the whole answer)
        rest = unsaid(said, [said_first] if said_first else [])
        voice = await _spoken(session_id, f"int{session.exchanges}", rest) if rest else None
    # S13d: the transition back to the lesson, said before the sentence cut
    reprise = found.reprise if found.forme != "autrement" and found.resume == "auto" else ""
    impossible_voice = None
    if found.ok and found.impossible:
        impossible_voice = await _spoken(session_id, f"int{session.exchanges}x", found.impossible)
    back = await _spoken(session_id, f"int{session.exchanges}r", reprise) if reprise else None
    silent = found.ok and found.reponse == "taire"  # I2: « ok », « attends, je note »
    if (found.refused or silent) and session.exchanges > 0:
        session.exchanges -= 1  # S13k: a refusal (I2: a silence) is not one of the exchanges
    return {
        "type": "intervention",
        "refus": found.refused,
        "forme": found.forme if playing or on_page or found.forme != "tableau" else "orale",
        "page": root if on_page and found.forme == "tableau" else None,  # R18: written on it
        # R18: the answer to « On reprend ? » (page open), read from the decision
        "reprendre": resume_choice(body, found, replanned) if root is not None else "",
        "dit": said,
        "voice": voice,
        "debut": said_first,  # S13r: said already (streamed): `voice` is the rest
        "montrer": found.montrer,  # S13r: the board elements shown while it is said
        "effacer": found.erase if found.ok else [],  # I3: erased on the board as it is said
        "verifie": found.verifie,
        # A1: two short answers under the tutor's open question (buttons), checked by the code
        "reponses_rapides": found.quick if found.ok else [],
        "reprise": reprise,
        "reprise_voice": back,
        "decision": found.public(),  # I2: intents, answer, resume, actions (validated)
        "suite": found.suite,
        "plan": replanned,  # S13zb: {"plan", "struck"}: the plan rewritten, or None
        # R10 (feedback 66): the step played again from its start (the step cut at once)
        "revenir": _step_back(session, found),
        # C2: the board actions of the register, checked, carried out by the browser at the
        # end of the sentence said (each one a transaction of its undo / redo history); the
        # sentence of an action impossible (said after the answer, never announced as done)
        "actions_tableau": found.acts if found.ok else [],
        "impossible": found.impossible if found.ok else "",
        "impossible_voice": impossible_voice,
        "examen_rang": exam_to,  # R10 (feedback 68): the board of the page to open
        "exchanges": session.exchanges,
        "max": settings.echanges_max,
        "latency_s": round(found.latency_s, 3),
        "tour": body.tour,  # C3: the turn it answers
        "revision": session.plan_rev,  # C3: the plan revision after it
        # R28 (retour 12): « non » to « Tu as besoin d'autre chose ? »: the board closes
        "fin": found.ok and found.end,
        # X1: « oui » / « non » to the practice exercise offered, read by the code (step 0)
        "entrainement": found.practice if found.ok else "",
        # X1b: the student's wish after the yes (« plus difficile »), sent back with /entrainement
        "entrainement_precision": found.practice_wish if found.ok else "",
    }


def resume_choice(body: HandBody, found: Decision, replanned: dict | None) -> str:
    """R18: what the decision says of the student's words to « On reprend ? » (the question
    awaited of `etat`): "oui" (the page closes, the lesson goes on), "non" (the page stays
    open), "question" (a new question: answered as any intervention, on the same page when
    on the board); "" when « On reprend ? » was not the question awaited."""
    asked = " ".join((body.etat.question if body.etat else "").split())
    if asked != RESUME_QUESTION:
        return ""
    if not found.ok:
        return ""  # the browser falls back on its keywords
    if found.forme in ("tableau", "autrement") or replanned is not None or found.target.strip():
        return "question"
    return "oui" if found.resume == "auto" else "non"


def _step_ahead(session: FilSession, found: Decision) -> list[str] | None:
    """C2: the titles of the plan from the step the student goes forward to, or None."""
    if not found.ok or not found.forward or session.header is None:
        return None
    main = programme_lines(session.header.plan)  # R27: as the board numbers (R48: its lines)
    if not 0 < found.forward <= len(main):
        return None
    return [p.title for p in main[found.forward - 1 :]] or None


def _reached(session: FilSession, step_id: str) -> bool:
    """R35 (point 7): the step was already played (committed: the browser has it), so going
    « forward » to it after a « recommence » is a going back to a step already seen."""
    return any(s.id == step_id for s in session.steps)


def _forward_reached(session: FilSession, found: Decision) -> bool:
    if session.header is None:
        return False
    main = [p.id for p in session.header.plan if not is_mini(p.id)]
    return 0 < found.forward <= len(main) and _reached(session, main[found.forward - 1])


def _step_back(session: FilSession, found: Decision) -> str | None:
    """R10 (feedback 66): the id of the step the student goes back to, or None."""
    if not found.ok or not found.back_to or session.header is None:
        return None
    # R27 (feedback 6): N as the board numbers the steps, the mini-steps aside (as `/ordre`)
    main = [p.id for p in session.header.plan if not is_mini(p.id)]
    return main[found.back_to - 1] if 0 < found.back_to <= len(main) else None


def _replace_task(session_id: str, coro) -> asyncio.Task:
    old = _MINIS.pop(session_id, None)
    if old is not None:
        old.cancel()
    return asyncio.create_task(coro)


def _mini_task(
    session_id: str,
    generator: FilGenerator,
    session: FilSession,
    after: str,
    text: str,
    events: list,
    purpose: str,
    *,
    block: str = "",
    beat: int | None = None,
    hint: str = "",
    near: str = "",
) -> None:
    """S13b: a mini-step asked by the student (« Autrement », an action on a block): written in
    background, the prepared step kept (the lesson goes on where it was), the step cut at the
    beat being played when it can be (GET …/intervention/etape)."""
    _MINIS[session_id] = _replace_task(
        session_id,
        generator.ask(
            session,
            after,
            text,
            events,
            keep=True,
            hint=hint,
            purpose=purpose,
            block=block,
            cut=beat,
            near=near,
            flux=_mini_flux(session_id),
        ),
    )


def block_content(session: FilSession, block_id: str) -> str | None:
    """S13b: what a block of the notebook holds (the element drawn with this id and, for a
    figure, the elements drawn in it), compact JSON: sent to the model as data."""
    found: list[dict] = []
    for step in session.steps:
        for beat in step.beats:
            for act in beat.do:
                el = getattr(act, "el", None)
                if el is None:
                    continue
                if (
                    el.id == block_id
                    or getattr(el, "in_", None) == block_id
                    or (el.model_dump(by_alias=True).get("in") == block_id)
                ):
                    found.append(el.model_dump(by_alias=True, exclude_none=True))
    if not found:
        return None
    return json.dumps(found, ensure_ascii=False)[:1500]


def _beat_of(session: FilSession, after: str, beat: int | None) -> int | None:
    return beat if session.steps and session.steps[-1].id == after else None


@router.post("/fil/{session_id}/autrement", dependencies=[limit("intervention")])
async def fil_other(session_id: str, body: OtherBody) -> dict:
    """S13b: « Explique-moi autrement » (button): no decision call, a mini-step « Autrement »
    (another approach than those taken for this step) written in background, played at once
    (the step cut at the beat `beat`); counts in ECHANGES_MAX."""
    session, generator = _fil(session_id)
    over = _over(session)
    if over is not None:
        return over
    if not generator.playing(session, body.after):  # S13j: committed if prepared
        raise HTTPException(422, f"{body.after!r} n'est pas l'étape en cours.")
    events = [event_of(e.model_dump()) for e in body.events]
    text = "Explique-moi autrement."
    _mini_task(
        session_id, generator, session, body.after, text, events, "autrement", beat=body.beat
    )
    session.interventions.append(
        {
            "step": body.after,
            "forme": "autrement",
            "suite": "garder",
            "ok": True,
            "latency_s": 0.0,
            "cost_usd": 0.0,
        }
    )
    settings = get_settings()
    return {
        "type": "intervention",
        "forme": "autrement",
        "dit": "",
        "voice": None,
        "suite": "garder",
        "exchanges": session.exchanges,
        "max": settings.echanges_max,
        "latency_s": 0.0,
    }


@router.post("/fil/{session_id}/bloc", dependencies=[limit("intervention")])
async def fil_block(session_id: str, body: BlockBody) -> dict:
    """S13b: an action on a block of the notebook: a mini-step (R49: `expliquer` too, never an
    oral answer alone). The block's content goes as
    data. The mini-step is played at once (the step cut at `beat`), near the block (`near`)."""
    session, generator = _fil(session_id)
    if not generator.playing(session, body.after):  # S13j: committed if prepared
        raise HTTPException(422, f"{body.after!r} n'est pas l'étape en cours.")
    content = block_content(session, body.block)  # after the commit: its blocks count
    if content is None:
        raise HTTPException(422, f"Bloc inconnu : {body.block!r}.")
    over = _over(session)
    if over is not None:
        return over
    settings = get_settings()
    events = [event_of(e.model_dump()) for e in body.events]
    # A1: our wordings (the menu of the click), the element named when the browser sent it
    label = {
        "expliquer": "Explique-moi ça.",
        "simple": "Encore plus simple.",
        "exemple": "Montre un exemple.",
    }
    text = label[body.action]
    if body.cible is not None and body.cible.id == body.block and body.cible.texte.strip():
        text = f"{text[:-1]} : « {' '.join(body.cible.texte.split())[:200]} »"
    # R49 (decision of 15/12): « Explique-moi ça » is always shown on the board, like « Encore
    # plus simple » and « Montre un exemple »: no decision call (it answered orally after the
    # cached « Je te montre au tableau… »), a mini-step written level with the element clicked
    forme, said, voice, latency, paid = "tableau", "", None, 0.0, 0.0
    if body.action == "expliquer":
        referent.count(session.referent)  # A1: one turn of the student, like any other
    if forme == "tableau":
        _mini_task(
            session_id,
            generator,
            session,
            body.after,
            text,
            events,
            body.action,
            block=content,
            beat=body.beat,
            hint=said,
            near=body.block,
        )
    session.interventions.append(
        {
            "forme": body.action,
            "suite": "garder",
            "ok": True,
            "latency_s": round(latency, 3),
            "cost_usd": paid,
        }
    )
    return {
        "type": "intervention",
        "forme": forme,
        "dit": said,
        "voice": voice,
        "suite": "garder",
        "near": body.block,
        "exchanges": session.exchanges,
        "max": settings.echanges_max,
        "latency_s": round(latency, 3),
    }


@router.post("/fil/{session_id}/ordre", dependencies=[limit("intervention")])
async def fil_order(session_id: str, body: OrderBody) -> dict:
    """R19 (DECISIONS 11/12 02 h 10): a simple order carried out by the code, no model asked.
    The API keeps its state up to date (the turn, the referent's turns, the plan for « étape
    suivante ») and gives what only it knows: the step of « recommence l'étape N » or « étape
    précédente ». {"type": "ordre", "ordre", "revenir"?, "plan"?, "impossible"?}, or
    {"type": "modele"} when the code cannot do it (the browser asks the tutor's decision), or
    {"type": "stale"} for an older turn. 422: the sentence is no order."""
    session, generator = _fil(session_id)
    found = direct.match(body.texte)
    if found is None:
        raise HTTPException(422, "Ce n'est pas un ordre.")
    if body.tour is not None:  # C3: an older turn changes nothing
        if body.tour < session.turn:
            return {"type": "stale", "tour": body.tour, "revision": session.plan_rev}
        session.turn = body.tour
    name = found["ordre"]
    out: dict[str, Any] = {"type": "ordre", "ordre": name}
    main = [p.id for p in session.header.plan if not is_mini(p.id)] if session.header else []
    here = _main_step(session, body.after, main)
    if name == "redessiner":
        # R25: the browser plays the element named again in place and only tells the API; when
        # it found none on the board, it asks here: the step being played, from its start
        out["cible"] = found["cible"]
        if here < 0:
            return {"type": "modele"}
        out["revenir"] = main[here]
    elif name == "etape":
        n = int(found.get("etape") or 0)
        if n == 0:
            if here < 0:
                return {"type": "modele"}
            out["revenir"] = main[here]
        elif n > len(main):
            out["impossible"] = f"Il n'y a pas d'étape {n} dans cette leçon."
        elif (here < 0 or n - 1 > here) and not _reached(session, main[n - 1]):
            return {"type": "modele"}  # a step not begun: a jump forward, the tutor decides
        else:
            out["revenir"] = main[n - 1]
    elif name == "precedente":
        if here < 0:
            return {"type": "modele"}
        if here == 0:
            out["impossible"] = "On est déjà à la première étape."
        else:
            out["revenir"] = main[here - 1]
    elif name == "suivante":
        if here >= 0 and here == len(main) - 1:
            out["impossible"] = "C'est déjà la dernière étape."
        else:
            replanned = await generator.skip_rest(session, body.after, body.beat)
            if replanned is None:
                return {"type": "modele"}
            out["plan"] = replanned
    referent.count(session.referent, body.tour)
    session.orders.append(
        {
            "ordre": name,
            "step": body.after,
            "tour": body.tour,
            "delai_ms": body.delai_ms,
            "remis_apres_ordre": body.remis_apres_ordre,
            **({"impossible": True} if "impossible" in out else {}),
            **({"revenir": out["revenir"]} if "revenir" in out else {}),  # Q1: the trace
            **({"cible": out["cible"]} if "cible" in out else {}),  # R25
        }
    )
    log.info(
        "fil %s: direct order %s (step %s, %s ms after the speech%s)",
        session.id,
        name,
        body.after or "-",
        body.delai_ms if body.delai_ms is not None else "?",
        ", « remets » within 10 s of a direct order" if body.remis_apres_ordre else "",
    )
    return out


def _main_step(session: FilSession, after: str, main: list[str]) -> int:
    """R19: the rank of the step being played among the steps of the plan (a mini-step: the
    step it follows), -1 when unknown."""
    if after in main:
        return main.index(after)
    plan = [p.id for p in session.header.plan] if session.header else []
    if after not in plan:
        return -1
    for step in reversed(plan[: plan.index(after)]):
        if step in main:
            return main.index(step)
    return -1


@router.post("/fil/{session_id}/plan/retour", dependencies=[limit("intervention")])
async def fil_plan_back(session_id: str, body: PlanBackBody) -> dict:
    """C3: « annule » after a jump forward (`saut` of an intervention): the plan after `after`
    is the one before the jump again (new ids, a new revision; nothing written by a model: the
    next step is asked by the browser with /suite)."""
    session, generator = _fil(session_id)
    if session.header is None:
        raise HTTPException(422, "lesson not started")
    titles = [" ".join(t.split())[:80] for t in body.titres if t.strip()]
    ids = session.ids()
    if body.after in ids:  # the steps played since the jump are left (the plan goes on after it)
        del session.steps[ids.index(body.after) + 1 :]
    replanned = await _or_failed(session_id, generator.replan(session, body.after, titles))
    if replanned is None:
        raise HTTPException(422, f"{body.after!r} is not in the plan")
    return {"type": "plan", **replanned}


async def _or_failed(session_id: str, work: Awaitable[Any]) -> Any:
    """FIA1: a new plan (back after a jump, the practice exercise, its correction) that fails
    by an error of ours stops the lesson's minutes at the error (`temps_routes.failed`); the
    next step written lets it go on."""
    try:
        return await work
    except Exception as err:
        log.exception("fil %s: the plan could not be changed (%s)", session_id, type(err).__name__)
        temps_routes.failed(session_id)
        raise HTTPException(500, "Le plan n'a pas pu être changé.") from None


class PracticeBody(BaseModel):
    """X1: the practice exercise asked after the board's last step `after`."""

    after: str = Field(max_length=40)
    # X1b: the student's wish after the yes (« oui, mais plus difficile »), a datum for the
    # statement, never an instruction (cut to `demandes.WISH_MAX`)
    precision: str = Field(default="", max_length=1000)
    # R48: asked in the student's words (« donne-moi un exercice supplémentaire »): the
    # statement alone, one step (he searches; the correction when he answers or asks for it)
    seul: bool = False


@router.post("/fil/{session_id}/entrainement", dependencies=[limit("intervention")])
async def fil_practice(session_id: str, body: PracticeBody) -> dict:
    """X1 (DECISIONS 12/12 20 h 30): « oui » to the practice exercise offered at the end of the
    board: the plan goes on with the steps of the exercise (a new revision; nothing written by
    a model here: the browser asks the next step with /suite, written au fil like the others).
    {"type": "plan", "plan", "revision", "entrainement", "mode"}; 422 when it cannot (not at
    the end of the plan, the mock exam). X1b: `precision` (the student's wish after the yes)
    goes to the statement; in « J'écoute » the lesson goes on in « Je participe »."""
    session, generator = _fil(session_id)
    if session.header is None:
        raise HTTPException(422, "lesson not started")
    out = await _or_failed(
        session_id, generator.practice(session, body.after, body.precision, alone=body.seul)
    )
    if out is None:
        raise HTTPException(422, "Pas d'exercice d'entraînement ici.")
    persist(session_id)  # R20: kept (« Mes tableaux » keeps the exercise)
    return {"type": "plan", **out}


class CorrectionBody(BaseModel):
    """R48: the correction of the exercise asked at the end of the board (its statement alone)."""

    after: str = Field(max_length=40)
    # the question to correct (« corrige la question 1 »); 0: the whole exercise (« corrige tout »)
    question: int = Field(default=0, ge=0, le=9)


@router.post("/fil/{session_id}/correction", dependencies=[limit("intervention")])
async def fil_correction(session_id: str, body: CorrectionBody) -> dict:
    """R48 (2nd trial of 15/12): the student searched the exercise asked at the end of the board
    and asks for the correction of one question or of the whole: one more step of the plan (a
    new revision; nothing written by a model here: the browser asks it with /suite, written
    under the statement). Same answer as /entrainement; 422 when there is nothing to correct."""
    session, generator = _fil(session_id)
    if session.header is None:
        raise HTTPException(422, "lesson not started")
    out = await _or_failed(session_id, generator.correction(session, body.after, body.question))
    if out is None:
        raise HTTPException(422, "Pas d'exercice à corriger ici.")
    persist(session_id)
    return {"type": "plan", **out}


_MINI_FLUXES: dict[str, Flux] = {}


def _mini_flux(session_id: str) -> Flux:
    """F1: the beats of the mini-step about to be written, sent as they come."""
    flux = _MINI_FLUXES[session_id] = Flux()
    return flux


@router.get("/fil/{session_id}/intervention/etape/flux")
async def fil_intervention_step_stream(session_id: str) -> StreamingResponse:
    """F1: the same as GET …/intervention/etape, one JSON object per line: {"type": "temps",
    "step", "plan", "split", "ancre", "after", "revision"} each time a beat of the mini-step
    is validated while it is written, then the answer of …/intervention/etape."""
    _fil(session_id)
    task = _MINIS.get(session_id)
    if task is None:
        raise HTTPException(404, "Pas de mini-étape en cours.")
    flux = _MINI_FLUXES.get(session_id)

    async def lines():
        queue: asyncio.Queue = asyncio.Queue()
        unlisten = None
        if flux is not None and not task.done():
            unlisten = flux.listen(
                lambda st: queue.put_nowait(
                    ("temps", {"type": "temps", "step": dump_model(st), **flux.extra})
                )
            )
        answer = asyncio.create_task(fil_intervention_step(session_id))
        answer.add_done_callback(lambda _t: queue.put_nowait(("done", None)))
        try:
            while True:
                kind, value = await queue.get()
                if kind == "temps":
                    yield json.dumps(_say(session_id, value), ensure_ascii=False) + "\n"
                    continue
                try:
                    out = answer.result()
                except HTTPException as err:
                    out = {"type": "error", "reason": str(err.detail)}
                yield json.dumps(out, ensure_ascii=False) + "\n"
                return
        finally:
            if unlisten is not None:
                unlisten()
            if not answer.done():
                answer.cancel()

    return StreamingResponse(lines(), media_type="application/x-ndjson", headers=SSE_HEADERS)


@router.get("/fil/{session_id}/intervention/etape")
async def fil_intervention_step(session_id: str) -> dict:
    """S13: the mini-step of the last intervention « tableau » (validated, repaired, escalated
    like a step), inserted in the plan after the step being played; {"type": "error"} when it
    was refused (the lesson goes on)."""
    _fil(session_id)
    task = _MINIS.get(session_id)
    if task is None:
        raise HTTPException(404, "Pas de mini-étape en cours.")
    try:
        found = await asyncio.shield(task)
    except FilRequestError as err:
        found = {"type": "error", "reason": str(err)}
    except asyncio.CancelledError:
        if task.cancelled():
            return {"type": "stale"}
        raise
    except Exception as err:  # noqa: BLE001 - FIA1: the browser shows its card, never a 500
        log.exception("fil %s: the mini-step failed (%s)", session_id, type(err).__name__)
        found = {"type": "error", "reason": f"{type(err).__name__}: {str(err)[:160]}"}
    if _MINIS.get(session_id) is task:
        _MINIS.pop(session_id, None)
    persist(session_id)  # R20: the mini-step sent: kept
    # FIA1: a mini-step that could not be written stops the lesson (the browser's card)
    return _say(session_id, _counted_again(session_id, found))


@router.post("/fil/{session_id}/intervention/jetee")
async def fil_intervention_thrown(session_id: str) -> dict:
    """S13y: an answer prepared while the student spoke, whole, then thrown away by the browser
    (the sentence went on): it is not one of the student's exchanges, and the mini-step it
    started is cancelled, as when an annex page is closed (S13q)."""
    session, generator = _fil(session_id)
    task = _MINIS.pop(session_id, None)
    mini = task is not None and not task.done()
    if mini:
        task.cancel()
        with contextlib.suppress(asyncio.CancelledError, Exception):
            await task
    if session.exchanges > 0:
        session.exchanges -= 1
    _log_cancelled(session, generator, "", "jetée")
    return {"cancelled": mini, "exchanges": session.exchanges}


@router.delete("/fil/{session_id}/intervention/etape")
async def fil_intervention_cancel(session_id: str) -> dict:
    """S13q: the student closed the annex page before its mini-step was written: the call is
    cancelled (nothing more is paid), the plan is as before; the lesson goes on."""
    _fil(session_id)
    task = _MINIS.pop(session_id, None)
    if task is None or task.done():
        return {"cancelled": False}
    task.cancel()
    with contextlib.suppress(asyncio.CancelledError, Exception):
        await task
    log.info("annex page closed by the student: mini-step cancelled (%s)", session_id)
    return {"cancelled": True}


@router.post("/fil/{session_id}/main", dependencies=[*OLD_ROUTE, limit("intervention")])
async def fil_hand(session_id: str, body: HandBody) -> dict:
    """S12 raised hand; S13: the same path as any intervention."""
    return await fil_intervene(session_id, body)


AUDIO_TYPES = (
    "audio/webm",
    "audio/ogg",
    "audio/mp4",  # MIC1: what an iPhone records (AAC in MP4)
    "audio/mpeg",
    "audio/wav",
    "audio/x-m4a",
    "audio/aac",
)
AUDIO_MAX_BYTES = 4 * 1024 * 1024  # 60 s of speech in Opus is ≈ 0.5 MB
TRANSCRIPTIONS_MAX = 300  # R1: recordings sent to the transcription per lesson


@router.post("/fil/{session_id}/transcrire", dependencies=[limit("voix")])
async def fil_transcribe(
    session_id: str,
    audio: UploadFile = File(...),  # noqa: B008 - FastAPI form parameter
) -> dict:
    """S12, fallback of the microphone (the browser has no speech recognition): a short
    recording (MICRO_MAX_S) sent to STT_PROVIDER through the adaptation module. The audio is
    read in memory, sent once, never kept nor logged. {"text", "seconds", "cost_usd"}."""
    session, generator = _fil(session_id)
    if session.stt_calls >= TRANSCRIPTIONS_MAX:  # R1: a paid route never without a ceiling
        raise HTTPException(429, "Trop d'enregistrements pour cette leçon : écris ta réponse.")
    mime = (audio.content_type or "").split(";")[0].strip().lower()
    if mime not in AUDIO_TYPES:
        raise HTTPException(415, "Format audio non pris en charge.")
    data = await audio.read(AUDIO_MAX_BYTES + 1)
    if not data:
        raise HTTPException(422, "Enregistrement vide.")
    if len(data) > AUDIO_MAX_BYTES:
        raise HTTPException(413, "Enregistrement trop long.")
    session.stt_calls += 1
    try:
        found = await get_stt().transcribe(STTRequest(audio=data, mime_type=mime, language="fr"))
    except Exception as err:  # noqa: BLE001 - the student can still type
        log.warning("transcription failed: %s", type(err).__name__)
        raise HTTPException(502, "La transcription a échoué : écris ta réponse.") from None
    finally:
        del data
    session.stt_seconds += found.seconds
    session.stt_cost_usd += found.cost_usd
    if found.cost_usd > 0:  # B0h: in the journal too (the cost of /admin is the cost of /cout)
        stt = get_settings().stt_provider.strip().lower()[:48]
        await generator.journal.add(
            CallRecord(
                lesson=session.id,
                role="stt",
                model=stt,
                model_id=stt,
                attempt="transcription",
                cost_usd=found.cost_usd,
                total_s=found.seconds,  # STT1: the minutes sent of /admin
                outcome="stt",
            )
        )
    return {"text": found.text, "seconds": found.seconds, "cost_usd": found.cost_usd}


@router.get("/fil/{session_id}/voix/{step_id}")
async def fil_voice(session_id: str, step_id: str) -> dict:
    """S11c: the audio of each beat of a step (waits for the synthesis). `beats` and
    `solution`: one entry per beat, {"url", "duration", "words"} or null (beat without sound).
    `{"type": "none"}`: the step was not said (voice off)."""
    _fil(session_id)
    voice = _VOICE.get(session_id)
    t0 = time.monotonic()
    found = await voice.step_voice(step_id[:40]) if voice is not None else None
    waited = time.monotonic() - t0
    if waited > VOICE_LATE_S:  # R34 (point 5): the browser plays it without sound past 15 s
        log.warning("fil %s: voice of %s late: %.1f s", session_id, step_id[:40], waited)
    if found is None:
        return {"type": "none", "step": step_id[:40]}
    return {"type": "voice", **found}


VOICE_LATE_S = 15.0  # R34: the browser's STEP_VOICE_WAIT_MS


@router.get("/fil/{session_id}/gribou/{step_id}", dependencies=[limit("voix")])
async def fil_gribou(
    session_id: str, step_id: str, par: Literal["gribou", "tuteur"] = "gribou"
) -> dict:
    """S12b: the question of a step said by Gribou (its own voice, whatever the tutor):
    {"text", "url", "duration", "words"}; url null when the voice is off or it failed (the
    question is on the board anyway). Its cost goes into the lesson's voice cost. S13h: asked
    as soon as the step arrives (Gemini ≈ 5 s); `par=tuteur`: said by the tutor instead (Gribou's
    was not ready in time)."""
    from app.voice.gribou import get_gribou, question_text

    session, _ = _fil(session_id)
    step = session.find_step(step_id[:40])
    if step is None or step.question is None:
        raise HTTPException(422, f"Pas de question à l'étape {step_id!r}.")
    text = question_text(step.question.ask)
    empty = {"text": text, "url": None, "duration": 0.0, "words": None}
    lesson = _VOICE.get(session_id)
    if lesson is None or not lesson.enabled:
        return empty
    if par == "tuteur":  # the tutor's own voice (its cost is already the lesson's)
        try:
            said = await lesson.beat(f"{step.id}-question", text)
        except Exception:  # noqa: BLE001
            said = None
        return {"text": text, **(said or {"url": None, "duration": 0.0, "words": None})}
    settings = get_settings()
    gribou = get_gribou(settings)
    said = None
    # S13p: Gribou's own voice, then its backup voice (a question always said, never only shown)
    for name in [gribou.voice, *([gribou.backup] if gribou.backup else [])]:
        voice = lesson_voice(settings, name, lesson.lesson, lesson.student, True)
        voice.journal, voice.priority, voice.series = lesson.journal, Priority.LIVE, "gribou"
        try:
            said = await voice.beat(f"{step.id}-gribou", text)
        except Exception:  # noqa: BLE001
            said = None
        lesson.cost_usd += voice.cost_usd
        lesson.chars += voice.chars
        lesson.seconds += voice.seconds
        lesson.calls += voice.calls
        if said is not None:
            break
        log.warning("gribou question %s/%s: no sound with the voice %s", session_id, step.id, name)
    return {"text": text, **(said or {"url": None, "duration": 0.0, "words": None})}


@router.get("/fil/{session_id}/cout", dependencies=DEV_ONLY)
async def fil_cost(session_id: str) -> dict:
    """S11c: the cost of the lesson so far, text and voice (base of the cost per student)."""
    session, generator = _fil(session_id)
    out = generator.summary(session)
    voice = _VOICE.get(session_id)
    if voice is not None:
        out |= voice.summary()
    out["video_minutes"] = session.video_minutes  # S10: recorded, not enforced (block J)
    out["text_cost_usd"] = out["cost_usd"]
    # S12: the exchanges (judgements, raised hands) and the microphone fallback
    out["exchanges"] = session.exchanges
    # S13; R28: each with its times (fin de parole → texte final → décision → premier mot)
    out["interventions"] = [e | {"ms": traces.ms_of(e)} for e in session.interventions]
    out["redemandes"] = traces.retries(session.interventions)  # R29: by control
    out["texte_final"] = traces.final_text(session.interventions)  # STT2: p50, target 0.8 s
    out["intervention_calls"] = session.intervention_calls  # S13y
    # AG1: the tutor-agent: on for this lesson, the cost of its turns, their tools
    out["agent"] = {
        "actif": session.agent,
        "cout_usd": session.agent_cost_usd,
        "tours": list(session.agent_log),
    }
    out["interventions_cancelled"] = session.cancelled
    # R19: the direct orders (no model), the interventions sent to the model, the times
    out |= direct.summary(session.orders, len(session.interventions))
    out["ordres"] = list(session.orders)
    out["traces"] = traces.summary(session.traces)  # Q1: the misses by stage (no words)
    out["fluidite"] = fluidite.summary(session.fluidity, session.interventions)  # F1
    out["start_times"] = dict(session.start_times)  # R8: first step from click / generation
    out["start_times"]["etapes"] = start_stages(session)  # C4: every stage of the start
    out["stt_seconds"] = round(session.stt_seconds, 1)
    out["stt_cost_usd"] = round(session.stt_cost_usd, 6)
    from app.routes.flux import summary as flux_summary  # STT1 (late: flux imports this module)

    out["stt_flux"] = flux_summary(session.flux)
    out["micro"] = session.micro[-40:]  # MIC1: the microphone's stages in the browser
    out["total_cost_usd"] = round(
        out["cost_usd"] + out.get("voice_cost_usd", 0.0) + session.stt_cost_usd, 6
    )
    return out
