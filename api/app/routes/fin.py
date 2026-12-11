"""A3 (DECISIONS 11/12 03 h 05): the end of a lesson.

- GET  /fin/{lesson}: whether it was rated (asked once per lesson) and its recap is ready;
- POST /fin/{lesson}/note: 1 to 5 stars and an optional comment (a datum, never sent to a
  model); a second rating of the same lesson: 409;
- GET  /fin/{lesson}/recap: the recap kept with the lesson (404 when none yet);
- POST /fin/{lesson}/recap: the recap, made once by the exchange model (Haiku, through the
  adaptation module) from the lesson still in memory, then kept: a second display makes no
  call; its cost joins the lesson's (journal `llm_calls`, /generation/fil/{id}/cout);
- GET  /admin/notes: the average of the last 7 days and the last ratings (ADMIN_EMAILS only).

A lesson is its owner's only (as the lessons « au fil », C1): another account gets a 404.
Without a database (dev without accounts) both are kept in this process.
"""

import asyncio
import json
import logging
from datetime import timedelta
from typing import Any

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from sqlalchemy import func, select

from app.accounts import service
from app.accounts.models import LessonRating, LessonRecap, Student, aware, now
from app.config import get_settings
from app.db import get_sessionmaker
from app.generation.recap import Recap, lesson_lines, make_recap
from app.providers.llm import get_llm
from app.providers.registry import get_registry
from app.routes.comptes import SESSION, check_owner, need
from app.routes.temps import admins

router = APIRouter(tags=["fin"])
log = logging.getLogger(__name__)

UNKNOWN = "Leçon inconnue ou expirée."
GONE = "Cette leçon n'est plus disponible : son récap ne peut plus être préparé."
FAILED = "Le récap n'a pas pu être préparé : réessaie dans un instant."
RATED = "Tu as déjà noté cette leçon."
ADMIN_LIST = 50
WEEK = timedelta(days=7)

# without a database: kept in this process (dev); a lock per lesson: one call at a time
_RATINGS: dict[str, dict[str, Any]] = {}
_RECAPS: dict[str, dict[str, Any]] = {}
_LOCKS: dict[str, asyncio.Lock] = {}


def _db() -> bool:
    return bool(get_settings().database_url)


def _student_of(owner: str | None) -> str | None:
    return owner[2:] if owner and owner.startswith("s:") else None


async def _live(lesson: str):
    """The lesson « au fil » in memory (R20: reloaded from the database after a restart of the
    API), or None."""
    from app.routes import generation  # here: generation imports the routes

    return await generation.revive(lesson)


async def _rating(lesson: str) -> dict[str, Any] | None:
    if not _db():
        return _RATINGS.get(lesson)
    async with get_sessionmaker()() as db:
        row = await db.get(LessonRating, lesson)
    if row is None:
        return None
    return {"owner": row.owner, "etoiles": row.stars, "commentaire": row.comment}


async def _recap(lesson: str) -> dict[str, Any] | None:
    if not _db():
        return _RECAPS.get(lesson)
    async with get_sessionmaker()() as db:
        row = await db.get(LessonRecap, lesson)
    if row is None:
        return None
    return {"owner": row.owner, "titre": row.title, "recap": json.loads(row.content)}


async def _check(request: Request, lesson: str, kept: dict[str, Any] | None) -> None:
    """The owner of the lesson in memory, else of what was kept; nothing: unknown."""
    found = await _live(lesson)
    if found is not None:
        await check_owner(request, found[0].owner, UNKNOWN)
    elif kept is not None:
        await check_owner(request, kept.get("owner") or None, UNKNOWN)
    else:
        raise HTTPException(404, UNKNOWN)


@router.get("/fin/{lesson}")
async def end_state(lesson: str, request: Request) -> dict:
    rating = await _rating(lesson)
    recap = await _recap(lesson)
    await _check(request, lesson, rating or recap)
    return {
        "note": {"etoiles": rating["etoiles"], "commentaire": rating["commentaire"]}
        if rating
        else None,
        "recap": recap is not None,
    }


class RatingIn(BaseModel):
    etoiles: int = Field(ge=1, le=5)
    commentaire: str = Field(default="", max_length=500)


@router.post("/fin/{lesson}/note")
async def rate(lesson: str, body: RatingIn, request: Request) -> JSONResponse:
    found = await _live(lesson)
    if found is None:
        raise HTTPException(404, UNKNOWN)
    session = found[0]
    await check_owner(request, session.owner, UNKNOWN)
    if await _rating(lesson) is not None:
        return JSONResponse({"detail": RATED, "code": "deja"}, status_code=409)
    title = session.header.title if session.header else ""
    comment = " ".join(body.commentaire.split())[:500]
    owner = session.owner or ""
    if not _db():
        _RATINGS[lesson] = {"owner": owner, "etoiles": body.etoiles, "commentaire": comment}
    else:
        async with get_sessionmaker()() as db:
            db.add(
                LessonRating(
                    id=lesson,
                    student_id=_student_of(session.owner),
                    owner=owner,
                    title=title[:120],
                    stars=body.etoiles,
                    comment=comment,
                    created_at=now(),
                )
            )
            await db.commit()
    log.info("lesson rated %d/5 (%s)", body.etoiles, lesson)
    return JSONResponse({"note": {"etoiles": body.etoiles, "commentaire": comment}})


@router.get("/fin/{lesson}/recap")
async def get_recap(lesson: str, request: Request) -> dict:
    kept = await _recap(lesson)
    await _check(request, lesson, kept)
    if kept is None:
        raise HTTPException(404, "Pas encore de récap pour cette leçon.")
    return {"titre": kept["titre"], "recap": kept["recap"], "nouveau": False}


async def _keep(lesson: str, owner: str | None, title: str, recap: Recap, cost: float) -> None:
    content = recap.model_dump()
    if not _db():
        _RECAPS[lesson] = {"owner": owner or "", "titre": title, "recap": content}
        return
    async with get_sessionmaker()() as db:
        db.add(
            LessonRecap(
                id=lesson,
                student_id=_student_of(owner),
                owner=owner or "",
                title=title[:120],
                content=json.dumps(content, ensure_ascii=False),
                cost_usd=cost,
                created_at=now(),
            )
        )
        await db.commit()


@router.post("/fin/{lesson}/recap")
async def post_recap(lesson: str, request: Request) -> dict:
    kept = await _recap(lesson)
    await _check(request, lesson, kept)
    if kept is not None:
        return {"titre": kept["titre"], "recap": kept["recap"], "nouveau": False}
    lock = _LOCKS.setdefault(lesson, asyncio.Lock())
    try:
        return await _make(lesson, lock)
    finally:
        if not lock.locked():
            _LOCKS.pop(lesson, None)


async def _make(lesson: str, lock: asyncio.Lock) -> dict:
    async with lock:
        kept = await _recap(lesson)  # made meanwhile by another request: no second call
        if kept is not None:
            return {"titre": kept["titre"], "recap": kept["recap"], "nouveau": False}
        found = await _live(lesson)
        if found is None:
            raise HTTPException(410, GONE)
        session, generator = found
        settings = get_settings()
        spec = get_registry(settings).get(settings.role_echanges)
        override = settings.llm_provider.strip().lower()
        llm = get_llm(provider=spec.provider if override == "registre" else override)
        made = await make_recap(session.id, lesson_lines(session), spec, llm)
        # the cost joins the lesson's, whatever the outcome
        generator.records.append(made.record)
        await generator.journal.add(made.record)
        if made.recap is None:
            raise HTTPException(502, FAILED)
        title = session.header.title if session.header else ""
        await _keep(lesson, session.owner, title, made.recap, made.record.cost_usd)
    return {"titre": title, "recap": made.recap.model_dump(), "nouveau": True}


# --- /admin ---------------------------------------------------------------------------------


async def _admin(request: Request) -> None:
    if not _db():
        raise HTTPException(503, "Les comptes ne sont pas disponibles ici.")
    async with get_sessionmaker()() as db:
        who = await service.current(db, request.cookies.get(SESSION))
        await db.commit()
    student = need(who)
    if student.email.lower() not in admins(get_settings()):
        raise HTTPException(403, "Accès réservé.")


@router.get("/admin/notes")
async def admin_ratings(request: Request) -> JSONResponse:
    await _admin(request)
    since = now() - WEEK
    async with get_sessionmaker()() as db:
        avg, count = (
            await db.execute(
                select(func.avg(LessonRating.stars), func.count()).where(
                    LessonRating.created_at >= since
                )
            )
        ).one()
        rows = (
            await db.execute(
                select(LessonRating, Student.email)
                .join(Student, Student.id == LessonRating.student_id, isouter=True)
                .order_by(LessonRating.created_at.desc())
                .limit(ADMIN_LIST)
            )
        ).all()
    return JSONResponse(
        {
            "moyenne_7j": round(float(avg), 2) if avg is not None else None,
            "nombre_7j": int(count or 0),
            "dernieres": [
                {
                    "le": aware(r.created_at).isoformat(),
                    "eleve": email or "",
                    "etoiles": r.stars,
                    "commentaire": r.comment,
                    "lecon": r.id,
                    "tableau": r.title,
                }
                for r, email in rows
            ],
        }
    )
