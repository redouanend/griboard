"""B0b: the minutes of lesson (balance, reports of the browser, social bonus) and /admin.

- GET /temps: the balance of who is there (an account, else this browser);
- POST /temps/lecon/{id}: a report of the browser (pieces of time), counted and bounded here;
- POST /temps/bonus: the social bonus, on declaration (BONUS_RESEAUX, off by default);
- GET /admin/resume: the cost of the day, per student, and the minutes (ADMIN_EMAILS only).
Without a database (DATABASE_URL empty) nothing is counted: `{"comptes": false}`.
"""

import asyncio
import logging
from collections import defaultdict
from typing import Annotated, Any

from fastapi import APIRouter, HTTPException, Request, Response
from fastapi import Path as PathParam
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from sqlalchemy import func, select

from app import db as db_module
from app.accounts import garde, temps
from app.accounts import service as accounts
from app.accounts.models import Device, LessonUsage, Student, now
from app.config import Settings, get_settings
from app.db import get_sessionmaker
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
    body["bonus"] = None
    if student is not None and await temps.bonus_offered(db, student, settings):
        body["bonus"] = {
            "minutes": settings.bonus_reseaux_min,
            "instagram": settings.bonus_instagram_url,
            "tiktok": settings.bonus_tiktok_url,
        }
    body["repos"] = not held.subscriber and await garde.resting(db, settings)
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
        counted = await temps.report(db, lesson_id, body.morceaux, student, device)
    except temps.NotYours:
        raise HTTPException(404, "Leçon inconnue.") from None
    settings = get_settings()
    out = await _balance(db, student, device, settings)
    await db.commit()
    return JSONResponse(out | {"compte": round(counted, 3)})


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


async def start_check(request: Request) -> tuple[str | None, str | None]:
    """Before a lesson starts: (student id, device id) of who starts it, or `garde.Refused`.
    The limits of starts always apply; the balance and the daily cap need the database (out
    of reach or slower than START_DB_WAIT_S: the lesson starts, one log line)."""
    garde.check(request, "demarrage")
    settings = get_settings()
    guard = db_module.GUARD
    if not settings.database_url or not guard.available():
        return None, None

    async def read() -> tuple[str | None, str | None]:
        async with db_module.get_sessionmaker()() as db:
            who = await accounts.current(db, request.cookies.get(SESSION))
            cookie = request.cookies.get(DEVICE)
            device = await db.get(Device, accounts.digest(cookie)) if cookie else None
            student = who[0] if who else None
            await garde.may_start(db, student, device or Device(id="", anon_min=0.0), settings)
            await db.commit()
            return (student.id if student else None), (device.id if device else None)

    try:
        return await asyncio.wait_for(read(), START_DB_WAIT_S)
    except garde.Refused:
        raise
    except Exception as exc:  # noqa: BLE001 - the database never stops (nor slows) a lesson
        guard.failed(exc)
        return None, None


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
                await db.commit()

    in_background(write)


def refused_response(_request: Request, exc: Exception) -> Response:
    assert isinstance(exc, garde.Refused)
    return JSONResponse({"detail": exc.message, "code": exc.code}, status_code=exc.status)


# --- /admin ----------------------------------------------------------------------------------


def admins(settings: Settings) -> set[str]:
    return {x.strip().lower() for x in settings.admin_emails.split(",") if x.strip()}


@router.get("/admin/resume")
async def admin_summary(db: Db, who: Who) -> JSONResponse:
    student = need(who)
    settings = get_settings()
    if student.email.lower() not in admins(settings):
        raise HTTPException(403, "Accès réservé.")
    from app.generation.journal import LlmCall
    from app.voice.journal import TtsCall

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
    for x in lessons:
        name = emails.get(x.student_id or "", "sans compte")
        row = per.setdefault(name, {"eleve": name, "lecons": 0, "minutes": 0.0, "cout_usd": 0.0})
        row["lecons"] += 1
        row["minutes"] += x.minutes or 0.0
        row["cout_usd"] += cost.get(x.id, 0.0)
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
            "plafond_jour_usd": settings.plafond_jour_usd,
            "minutes_jour": round(sum(x.minutes or 0.0 for x in lessons), 1),
            "lecons_jour": len(lessons),
            "eleves": students,
        }
    )
