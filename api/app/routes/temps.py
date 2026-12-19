"""B0b: the minutes of lesson (balance, reports of the browser, social bonus) and /admin.

- GET /temps: the balance of who is there (an account, else this browser);
- POST /temps/lecon/{id}: a report of the browser (pieces of time), counted and bounded here;
- POST /temps/bonus: the social bonus, on declaration (BONUS_RESEAUX, off by default);
- GET /admin/resume: the cost of the day, per student, and the minutes (ADMIN_EMAILS only).
Without a database (DATABASE_URL empty) nothing is counted: `{"comptes": false}`.
"""

import asyncio
import contextlib
import logging
import time
import weakref
from collections import defaultdict
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Annotated, Any

from fastapi import APIRouter, HTTPException, Request, Response
from fastapi import Path as PathParam
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from sqlalchemy import exc as sa_exc
from sqlalchemy import func, select

from app import db as db_module
from app.accounts import garde, temps
from app.accounts import service as accounts
from app.accounts.models import Device, LessonUsage, Student, now
from app.config import Settings, get_settings
from app.db import get_sessionmaker
from app.legal import TERMS_TO_ACCEPT, terms_accepted
from app.routes.comptes import DEVICE, DEVICE_DAYS, SESSION, Db, Who, _cookie, check_csrf, need

router = APIRouter(tags=["temps"])
log = logging.getLogger(__name__)
LESSON_ID = r"^[A-Za-z0-9_-]{1,40}$"
START_DB_WAIT_S = 0.8  # the start of a lesson never waits longer on the database


async def _balance(db, student: Student | None, device: Device, settings: Settings) -> dict:
    held = (
        temps.balance(student, settings)
        if student is not None
        else temps.anonymous_balance(device, settings)
    )
    body: dict[str, Any] = {"comptes": True, "connecte": student is not None}
    body |= held.out(settings.minutes_par_lecon)
    # P2: the window of the time pill (the weekly rule, the renewal)
    body["semaine"] = settings.temps_semaine_min
    if student is not None:
        body |= temps.refill(student, settings)
    body["bonus"] = None
    if student is not None and await temps.bonus_offered(db, student, settings):
        body["bonus"] = {
            "minutes": settings.bonus_reseaux_min,
            "instagram": settings.bonus_instagram_url,
            "tiktok": settings.bonus_tiktok_url,
        }
    body["repos"] = await garde.resting(db, settings)  # B0f: subscribers rest too
    if student is None:  # B0e: what a new account gets (the pill without an account)
        body["offertes"] = settings.temps_offert_min
    return body


@router.get("/temps")
async def balance(request: Request) -> JSONResponse:
    settings = get_settings()
    if not settings.database_url:
        return JSONResponse({"comptes": False})
    async with get_sessionmaker()() as db:
        who = await accounts.current(db, request.cookies.get(SESSION))
        fresh, device = await accounts.device_of(db, request.cookies.get(DEVICE))
        body = await _balance(db, who[0] if who else None, device, settings)
        await db.commit()
    response = JSONResponse(body)
    if fresh:
        _cookie(response, DEVICE, fresh, DEVICE_DAYS * 86400)
    return response


class Report(BaseModel):
    morceaux: list[dict[str, Any]] = Field(default_factory=list, max_length=temps.MAX_PIECES)


@router.post("/temps/lecon/{lesson_id}")
async def lesson_report(
    request: Request,
    db: Db,
    who: Who,
    lesson_id: Annotated[str, PathParam(pattern=LESSON_ID)],
    body: Report,
) -> JSONResponse:
    check_csrf(request, who)
    cookie = request.cookies.get(DEVICE)
    if not cookie:
        raise HTTPException(400, "Appareil inconnu.")
    _, device = await accounts.device_of(db, cookie)
    student = who[0] if who else None
    try:
        # FIA1: a lesson stopped by an error of ours: nothing counted after the error
        until = _FAILED.get(lesson_id)
        counted = await temps.report(db, lesson_id, body.morceaux, student, device, until=until)
    except temps.NotYours:
        raise HTTPException(404, "Leçon inconnue.") from None
    settings = get_settings()
    out = await _balance(db, student, device, settings)
    await db.commit()
    # B0e: a lesson refused by the check made after its start
    return JSONResponse(out | {"compte": round(counted, 3), "arret": late_refusal(lesson_id)})


@router.post("/temps/bonus")
async def bonus(request: Request, db: Db, who: Who) -> JSONResponse:
    check_csrf(request, who)
    student = need(who)
    settings = get_settings()
    if not settings.bonus_reseaux:
        raise HTTPException(404, "Pas de bonus pour l'instant.")
    granted = await temps.take_bonus(db, student, settings)
    _, device = await accounts.device_of(db, request.cookies.get(DEVICE))
    out = await _balance(db, student, device, settings)
    await db.commit()
    return JSONResponse(out | {"accorde": granted})


# --- the start of a lesson (app/routes/generation.py) ----------------------------------------


@dataclass
class Start:
    """Who starts a lesson; `deferred`: the database was slower than START_DB_WAIT_S, the
    balance and the daily cap are checked just after the start (`check_late`)."""

    student_id: str | None = None
    device_id: str | None = None
    deferred: bool = False
    admin: bool = False  # A1: an account of ADMIN_EMAILS (its minutes never stop it)


async def _who_may_start(
    cookies: dict[str, str], settings: Settings, lesson_id: str | None = None
) -> Start:
    async with db_module.get_sessionmaker()() as db:
        who = await accounts.current(db, cookies.get(SESSION))
        cookie = cookies.get(DEVICE)
        device = await db.get(Device, accounts.digest(cookie)) if cookie else None
        student = who[0] if who else None
        if student is not None:  # B0f: two starts at once see each other's minutes (Postgres)
            student = await db.get(
                Student, student.id, with_for_update=True, populate_existing=True
            )
        if student is not None and not terms_accepted(student.terms_version):
            raise garde.Refused(409, "cgu", TERMS_TO_ACCEPT)  # D3: before any minute taken
        await garde.may_start(db, student, device or Device(id="", anon_min=0.0), settings)
        if lesson_id is not None:  # B0f: the start's minutes, taken with the check
            await temps.start(db, lesson_id, student, device, settings.temps_depart_min)
        await db.commit()
        admin = temps.is_admin(student, settings)
        if admin and lesson_id is not None:  # A1: its cost is counted, marked in the journal
            log.info("lesson %s: admin account, minutes not limited (cost counted)", lesson_id)
        return Start(student.id if student else None, device.id if device else None, admin=admin)


# B0f (review B0, I1): the start has its own circuit breaker, apart from the journal's (a write
# of the costs that fails no longer opens the starts), and a database out of reach refuses the
# start: never a lesson without a verified account, a balance and the daily cap.
START_GUARD = db_module.DbGuard(name="départ")
DATABASE_DOWN = "Gribou n'arrive pas à ouvrir ta fiche : réessaie dans un instant."


def _down() -> garde.Refused:
    return garde.Refused(503, "base", DATABASE_DOWN)


async def start_check(
    request: Request, lesson_id: str | None = None, *, limited: bool = False
) -> Start:
    """Before a lesson starts: who starts it, or `garde.Refused`. The limits of starts always
    apply. B0e: an account from the first click: no session cookie, refused at once (no
    database read). The balance and the daily cap need the database: slower than
    START_DB_WAIT_S, the lesson starts and is checked just after (`check_late`); out of reach,
    the start is refused (B0f). `lesson_id`: the start's minutes are taken now (B0f);
    `limited`: the limits of starts were already counted by the caller."""
    if not limited:
        garde.check(request, "demarrage")
    settings = get_settings()
    if not settings.database_url:
        return Start()
    if not request.cookies.get(SESSION) and settings.temps_sans_compte_min <= 0:
        raise garde.Refused(401, "compte", garde.ACCOUNT)
    if not START_GUARD.available():
        raise _down()
    cookies = dict(request.cookies)
    try:
        return await asyncio.wait_for(_may_start(cookies, settings, lesson_id), START_DB_WAIT_S)
    except garde.Refused:
        raise
    except TimeoutError:  # slow, not down: checked just after the start (check_late)
        log.warning("lesson start: database slower than %.1f s, checked after", START_DB_WAIT_S)
        return Start(deferred=True)
    except Exception as exc:  # noqa: BLE001 - down: refused (B0f), one log line per outage
        _start_failed(exc)
        raise _down() from None


# B0e: the checks made after a start (lesson id -> None while running, else the refusal or "")
_LATE: dict[str, garde.Refused | str | None] = {}
LATE_KEPT = 2000
LATE_TIMEOUT_S = 30.0


def late_refusal(lesson_id: str) -> dict[str, str] | None:
    found = _LATE.get(lesson_id)
    if isinstance(found, garde.Refused):
        return {"code": found.code, "detail": found.message}
    return None


def check_late(
    request: Request,
    lesson_id: str,
    on_refused: Callable[[garde.Refused], None],
    on_owner: Callable[[str | None, str | None], None] | None = None,
) -> asyncio.Task:
    """The check of a start that did not wait for a slow database: a refusal stops the lesson
    (`on_refused`) and is said to the browser (GET /temps/lecon/{id}/controle)."""
    cookies = dict(request.cookies)
    settings = get_settings()
    _LATE[lesson_id] = None
    while len(_LATE) > LATE_KEPT:
        del _LATE[next(iter(_LATE))]

    async def run() -> None:
        try:
            start = await asyncio.wait_for(_may_start(cookies, settings, lesson_id), LATE_TIMEOUT_S)
        except garde.Refused as refused:
            _stop_late(lesson_id, refused, on_refused)
            return
        except Exception as exc:  # noqa: BLE001 - B0f: down, the lesson stops (never unchecked)
            _start_failed(exc)
            _stop_late(lesson_id, _down(), on_refused)
            return
        _LATE[lesson_id] = ""
        if on_owner is not None:  # SEC1: the lesson's real owner, once known
            on_owner(start.student_id, start.device_id)
        if start.student_id or start.device_id:  # the lesson is known with its owner
            await _own(lesson_id, start)

    return asyncio.create_task(run())


async def _may_start(
    cookies: dict[str, str], settings: Settings, lesson_id: str | None = None
) -> Start:
    """R14: `_who_may_start`, tried again while the pool is full (its caller bounds the time)
    and once after a row of the lesson written meanwhile (`started`, in the background, and the
    check inserted the same lesson at once: a duplicate key on Postgres, which set the starts'
    database aside and stopped the lesson)."""
    collided = False
    while True:
        try:
            return await _who_may_start(cookies, settings, lesson_id)
        except sa_exc.TimeoutError:
            log.warning("lesson %s: database pool full, check tried again", lesson_id)
            await asyncio.sleep(0.2)
        except sa_exc.IntegrityError:
            if collided:
                raise
            collided = True
            log.info("lesson %s: written meanwhile, check tried again", lesson_id)


def _start_failed(exc: Exception) -> None:
    """R14: only a database out of reach (or too slow) sets the starts aside; another error
    (a bug, a refused write) is logged with its type and refuses this start only."""
    if db_module.unreachable(exc) or db_module.slow(exc):
        START_GUARD.failed(exc)
    else:
        log.error("lesson start: check failed (%s)", db_module.described(exc))


def _stop_late(
    lesson_id: str, refused: garde.Refused, on_refused: Callable[[garde.Refused], None]
) -> None:
    _LATE[lesson_id] = refused
    log.info("lesson %s stopped after its start: %s", lesson_id, refused.code)
    on_refused(refused)


async def _own(lesson_id: str, start: Start) -> None:
    with contextlib.suppress(Exception):
        async with get_sessionmaker()() as db:
            row = await db.get(LessonUsage, lesson_id)
            if row is not None and row.student_id is None:
                row.student_id, row.device_id = start.student_id, start.device_id
                await db.commit()


@router.get("/temps/lecon/{lesson_id}/controle")
async def late_check_state(lesson_id: Annotated[str, PathParam(pattern=LESSON_ID)]) -> JSONResponse:
    """B0e: the check after a start: `pret` once done, `arret` when the lesson must stop."""
    return JSONResponse(
        {"pret": _LATE.get(lesson_id, "") is not None, "arret": late_refusal(lesson_id)}
    )


def started(lesson_id: str, student_id: str | None, device_id: str | None) -> None:
    """The lesson is known from its start (its reports are bounded from here); in background."""
    if not get_settings().database_url:
        return
    from app.db import in_background

    async def write() -> None:
        async with get_sessionmaker()() as db:
            if await db.get(LessonUsage, lesson_id) is None:
                moment = now()
                db.add(
                    LessonUsage(
                        id=lesson_id,
                        student_id=student_id,
                        device_id=device_id,
                        started_at=moment,
                        last_event_at=moment,
                        minutes=0.0,
                        hidden_ms=0,
                    )
                )
                try:
                    await db.commit()
                except sa_exc.IntegrityError:  # R14: the check of the start wrote it meanwhile
                    await db.rollback()

    in_background(write)


# B0f: the time the server served each lesson (lesson id -> last request (monotonic), seconds
# served, minutes written), from the requests of the lesson (app/routes/generation.py `_fil`)
_SERVED: dict[str, tuple[float, float, float]] = {}
# lessons stopped by an error of ours (`failed`) -> the moment of the error (FIA1: no minute
# taken after it, until the lesson goes on: `recovered`)
_FAILED: dict[str, datetime] = {}
SERVED_KEPT = 2000
SERVED_WRITE_MIN = 0.25  # written (and debited) by steps of this many minutes at least


def serving(lesson_id: str) -> None:
    """A lesson starts being served (its clock starts now)."""
    _SERVED[lesson_id] = (time.monotonic(), 0.0, 0.0)
    while len(_SERVED) > SERVED_KEPT:
        del _SERVED[next(iter(_SERVED))]


def served(lesson_id: str, clock: Callable[[], float] = time.monotonic) -> float | None:
    """A request of the lesson: the gap since the previous one counts (SERVED_GAP_S at most: a
    long pause is not counted). Debits in the background what the lesson owes beyond what was
    taken; the minutes served to write, or None."""
    found = _SERVED.get(lesson_id)
    if found is None:
        return None
    last, seconds, written = found
    moment = clock()
    seconds += min(max(0.0, moment - last), temps.SERVED_GAP_S)
    minutes = seconds / 60
    due = minutes - written >= SERVED_WRITE_MIN
    _SERVED[lesson_id] = (moment, seconds, minutes if due else written)
    if not due or not get_settings().database_url:
        return None
    from app.db import in_background

    async def write() -> None:
        async with _serve_lock(), get_sessionmaker()() as db:
            if lesson_id in _FAILED:  # stopped by an error meanwhile: nothing more owed
                return
            await temps.serve(db, lesson_id, minutes)
            await db.commit()

    in_background(write)
    return minutes


def failed(lesson_id: str) -> None:
    """A lesson stopped by an error of ours (its start, its reading, FIA1: a step, a mini-step,
    a plan that could not be written, a stop seen by the browser): the server stops counting
    its time, the browser's reports count only the time before the error, and what was taken
    beyond what was shown is given back (`refund_failure`). Called again: the first error's
    moment is kept."""
    _SERVED.pop(lesson_id, None)
    if lesson_id not in _FAILED:
        log.info("lesson %s stopped by an error: no minute counted from now", lesson_id)
    _FAILED.setdefault(lesson_id, now())
    while len(_FAILED) > SERVED_KEPT:
        del _FAILED[next(iter(_FAILED))]
    if not get_settings().database_url:
        return
    from app.db import in_background

    async def write() -> None:
        async with _serve_lock(), get_sessionmaker()() as db:
            back = await temps.refund_failure(db, lesson_id)
            await db.commit()
        if back > 0:
            log.info("lesson %s failed: %.2f min given back", lesson_id, back)

    in_background(write)


def recovered(lesson_id: str) -> None:
    """FIA1: a lesson stopped by an error goes on (« Réessayer la suite », a step written
    again): its time counts again from now, never the time it was stopped."""
    if _FAILED.pop(lesson_id, None) is None:
        return
    log.info("lesson %s goes on after an error: counted again from now", lesson_id)
    serving(lesson_id)
    if not get_settings().database_url:
        return
    from app.db import in_background

    async def write() -> None:
        async with _serve_lock(), get_sessionmaker()() as db:
            await temps.resume(db, lesson_id)
            await db.commit()

    in_background(write)


def stopped_by_error(lesson_id: str) -> bool:
    return lesson_id in _FAILED


# B0g (DECISIONS 10/12): the steps shown of each lesson (lesson id -> step ids, their normal
# seconds at 1x), from the browser's requests of the step after the one it plays (`/suite`)
_SHOWN: dict[str, tuple[frozenset[str], float]] = {}


def step_shown(lesson_id: str, step_id: str, normal_s: float) -> float | None:
    """A step of the lesson is shown (played, or skipped): it counts at least its normal
    duration (skipping steps does not save minutes). Debits in the background what the lesson
    owes beyond what was taken; the normal minutes of the steps shown so far, or None."""
    ids, seconds = _SHOWN.get(lesson_id, (frozenset(), 0.0))
    if not step_id or step_id in ids or not normal_s > 0:
        return None
    seconds += min(float(normal_s), 600.0)  # PlanItem.dur: 600 s at most
    _SHOWN[lesson_id] = (ids | {step_id}, seconds)
    while len(_SHOWN) > SERVED_KEPT:
        del _SHOWN[next(iter(_SHOWN))]
    minutes = seconds / 60
    if not get_settings().database_url:
        return minutes
    from app.db import in_background

    async def write() -> None:
        async with _serve_lock(), get_sessionmaker()() as db:
            if lesson_id in _FAILED:
                return
            await temps.shown(db, lesson_id, minutes)
            await db.commit()

    in_background(write)
    return minutes


_LOCKS: "weakref.WeakKeyDictionary[asyncio.AbstractEventLoop, asyncio.Lock]" = (
    weakref.WeakKeyDictionary()
)


def _serve_lock() -> asyncio.Lock:
    """One write of the served time at a time in this process (two of the same lesson would
    both take what it owes; Postgres also locks its row). One lock per event loop (tests)."""
    loop = asyncio.get_running_loop()
    if loop not in _LOCKS:
        _LOCKS[loop] = asyncio.Lock()
    return _LOCKS[loop]


def refused_response(_request: Request, exc: Exception) -> Response:
    assert isinstance(exc, garde.Refused)
    return JSONResponse({"detail": exc.message, "code": exc.code}, status_code=exc.status)


# --- /admin ----------------------------------------------------------------------------------


def admins(settings: Settings) -> set[str]:
    return temps.admin_emails(settings)


@router.get("/admin/resume")
async def admin_summary(db: Db, who: Who) -> JSONResponse:
    student = need(who)
    settings = get_settings()
    if student.email.lower() not in admins(settings):
        raise HTTPException(403, "Accès réservé.")
    from app.generation.journal import LlmCall
    from app.voice.journal import TtsCall

    await db_module.flush_ledgers()  # B0h: the cost records that wait first
    moment = now()
    since = temps.paris_midnight(moment)
    lessons = (await db.scalars(select(LessonUsage).where(LessonUsage.started_at >= since))).all()
    ids = [x.id for x in lessons]
    cost: dict[str, float] = defaultdict(float)
    total = 0.0
    for table in (LlmCall, TtsCall):
        rows = await db.execute(
            select(table.lesson, func.sum(table.cost_usd))
            .where(table.created_at >= since)
            .group_by(table.lesson)
        )
        for lesson, value in rows.all():
            cost[lesson] += float(value or 0.0)
            total += float(value or 0.0)
    emails = dict(
        (
            await db.execute(
                select(Student.id, Student.email).where(
                    Student.id.in_({x.student_id for x in lessons if x.student_id})
                )
            )
        ).all()
    )
    per: dict[str, dict[str, Any]] = {}
    chiefs = admins(settings)
    admin_cost = 0.0
    for x in lessons:
        name = emails.get(x.student_id or "", "sans compte")
        row = per.setdefault(
            name,
            {
                "eleve": name,
                "lecons": 0,
                "minutes": 0.0,
                "cout_usd": 0.0,
                "admin": name.strip().lower() in chiefs,  # A1: minutes not limited
            },
        )
        row["lecons"] += 1
        row["minutes"] += x.minutes or 0.0
        row["cout_usd"] += cost.get(x.id, 0.0)
        if row["admin"]:
            admin_cost += cost.get(x.id, 0.0)
    students = sorted(per.values(), key=lambda r: -r["cout_usd"])
    for row in students:
        row["minutes"] = round(row["minutes"], 1)
        row["cout_usd"] = round(row["cout_usd"], 4)
    known = sum(cost.get(i, 0.0) for i in ids)
    return JSONResponse(
        {
            "jour": temps.paris_day(moment).isoformat(),
            "cout_jour_usd": round(total, 4),
            "cout_hors_lecons_usd": round(total - known, 4),
            "cout_admin_usd": round(admin_cost, 4),  # A1: counted in cout_jour_usd too
            "plafond_jour_usd": settings.plafond_jour_usd,
            "minutes_jour": round(sum(x.minutes or 0.0 for x in lessons), 1),
            "lecons_jour": len(lessons),
            "eleves": students,
        }
    )
