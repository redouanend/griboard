"""R20 (feedback 91): a lesson « au fil » survives a restart of the API.

The lesson lives in the memory of the API (`routes/generation.py`, `_FIL`); a restart (a
deployment, the loop merging branches) lost it and the student read « elle a expiré ». Its
useful state is now written in the database (`lesson_states`, migration 0018) after each step
sent and each intervention decided, in background (the caller never waits, as the writes of
R14): header and plan with its revision, the steps committed and those sent (written after the
step being played, with their revision), the conversation, answers and verdicts, recent
exchanges, referent (R16), answer zones (A2), mode, tutor's tone, and the text of the source
already read (never the document: images are dropped from the conversation).

Nothing is loaded at startup: a request about a lesson unknown in memory reloads it from here
(`restored`), then goes on. A step not sent yet was never kept: it is written again.

Without a database (development, some tests) the state is kept in this process (`_MEMORY`), so
that a « restart » (the memory of the routes emptied) can still be simulated.

Erased with the account (`accounts/service.erase`); purged LESSON_STATE_TTL after the last
activity (a load of an older one finds nothing, and the writes purge the old rows at most once
an hour). A2: the lesson of a signed-in student who gets the reminders is kept
RAPPEL_REPRENDRE_JOURS + 2 days (`kept_for`): the button « Reprendre » of the reminder sent
after RAPPEL_REPRENDRE_JOURS days opens it again exactly where it was left.
"""

from __future__ import annotations

import asyncio
import json
import logging
import time
from dataclasses import asdict, fields
from datetime import datetime, timedelta
from typing import Any

from sqlalchemy import delete

from app.config import get_settings
from app.generation.fil import Event, FilSession, Written
from app.generation.prompts import LessonRequest
from app.providers.llm import LLMMessage
from app.scenario.models import Header, Step

log = logging.getLogger(__name__)

VERSION = 1
LESSON_STATE_TTL = timedelta(hours=24)
RESUME_MARGIN = timedelta(days=2)  # A2: the time left to click « Reprendre » in the reminder
PURGE_EVERY_S = 3600.0

# fields never kept: times of this process, asyncio objects, the steps being written
_SKIP = {"last_used", "rest_ready", "first_done", "clock", "written", "ahead"}
# fields of their own shape (the others are plain JSON values)
_OWN = {"request", "header", "steps", "turns", "events", "domains", "programme", "skipped"}
_OWN |= {"openers"}

# without a database: lesson id -> (owner, student id, JSON, moment)
_MEMORY: dict[str, tuple[str, str | None, str, datetime]] = {}
_PENDING: dict[str, tuple[str, str | None, str, datetime]] = {}
_WRITING: set[str] = set()
_last_purge = 0.0


def kept_for(student_id: str | None) -> timedelta:
    """A2: how long the state of a lesson is kept after its last activity: LESSON_STATE_TTL,
    or RAPPEL_REPRENDRE_JOURS + 2 days for a signed-in student while the reminders are on."""
    settings = get_settings()
    if not student_id or not settings.rappels or settings.rappel_reprendre_jours <= 0:
        return LESSON_STATE_TTL
    return max(LESSON_STATE_TTL, timedelta(days=settings.rappel_reprendre_jours) + RESUME_MARGIN)


def _now() -> datetime:
    from app.accounts.models import now

    return now()


def _dump(model: Any) -> dict[str, Any]:
    return model.model_dump(mode="json", exclude_unset=True, by_alias=True)


def _message(m: LLMMessage) -> dict[str, str]:
    return {"role": m.role, "content": m.content}  # images and videos never kept


def snapshot(session: FilSession, meta: dict | None = None) -> dict[str, Any]:
    """The useful state of `session`, as JSON values. `meta`: what the routes need to revive it
    (hello event, tone, voice, student…)."""
    state: dict[str, Any] = {}
    for f in fields(FilSession):
        if f.name in _SKIP or f.name in _OWN:
            continue
        state[f.name] = getattr(session, f.name)
    request = asdict(session.request)
    request["missing_figures"] = list(session.request.missing_figures)
    state |= {
        "request": request,
        "header": _dump(session.header) if session.header is not None else None,
        "steps": [_dump(s) for s in session.steps],
        "turns": [_message(m) for m in session.turns],
        "events": [asdict(e) for e in session.events],
        "domains": list(session.domains) if session.domains is not None else None,
        "programme": [[title, list(ids)] for title, ids in session.programme],
        "skipped": list(session.skipped) if session.skipped is not None else None,
        "openers": sorted(session.openers),
    }
    sent = []
    for after, w in session.written.items():
        task = w.task
        if not task.done() or task.cancelled() or task.exception() is not None:
            continue  # being written (or failed): written again after a restart
        step, header, user, text = task.result()
        sent.append(
            {
                "after": after,
                "signature": list(w.signature),
                "rev": w.rev,
                "step": _dump(step),
                "header": _dump(header),
                "user": _message(user),
                "text": text,
            }
        )
    return {"version": VERSION, "session": state, "written": sent, "meta": meta or {}}


def restored(data: dict[str, Any]) -> FilSession:
    """The session kept in `data` (`snapshot`); its steps sent come back as done tasks (never
    written again). Must run in the event loop."""
    state = dict(data["session"])
    raw = dict(state.pop("request"))
    raw["missing_figures"] = tuple(raw.get("missing_figures") or ())
    session = FilSession(LessonRequest(**raw))
    for name in ("header", "steps", "turns", "events", "domains", "programme", "skipped"):
        state.pop(name, None)
    openers = state.pop("openers", [])
    known = {f.name for f in fields(FilSession)}
    for name, value in state.items():
        if name in known and name not in _SKIP:
            setattr(session, name, value)
    s = data["session"]
    session.header = Header.model_validate(s["header"]) if s.get("header") else None
    session.steps = [Step.model_validate(x) for x in s.get("steps") or []]
    session.turns = [LLMMessage(m["role"], m["content"]) for m in s.get("turns") or []]
    session.events = [Event(**e) for e in s.get("events") or []]
    session.domains = tuple(s["domains"]) if s.get("domains") is not None else None
    session.programme = [(t, list(ids)) for t, ids in s.get("programme") or []]
    session.skipped = tuple(s["skipped"]) if s.get("skipped") else None  # type: ignore[assignment]
    session.openers = set(openers)
    session.last_used = time.monotonic()
    loop = asyncio.get_running_loop()
    for w in data.get("written") or []:
        done = loop.create_future()
        done.set_result(
            (
                Step.model_validate(w["step"]),
                Header.model_validate(w["header"]),
                LLMMessage(w["user"]["role"], w["user"]["content"]),
                w["text"],
            )
        )
        session.written[w["after"]] = Written(tuple(w["signature"]), done, int(w["rev"]))  # type: ignore[arg-type]
    return session


# --- the database ----------------------------------------------------------------------------


def _db() -> bool:
    return bool(get_settings().database_url)


def save(lesson: str, owner: str | None, student_id: str | None, data: dict) -> None:
    """Keeps the state of `lesson` (the latest one wins); never waits for the database."""
    content = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    row = (owner or "", student_id, content, _now())
    if not _db():
        _MEMORY[lesson] = row
        return
    from app.db import in_background

    _PENDING[lesson] = row
    in_background(lambda: _write(lesson))


async def _write(lesson: str) -> None:
    """One writer per lesson at a time: it writes the latest state waiting, until none."""
    if lesson in _WRITING:
        return  # the writer running takes the latest state
    _WRITING.add(lesson)
    try:
        from app.accounts.models import LessonState
        from app.db import get_sessionmaker

        while lesson in _PENDING:
            owner, student_id, content, moment = _PENDING.pop(lesson)
            async with get_sessionmaker()() as db:
                found = await db.get(LessonState, lesson)
                if found is None:
                    db.add(
                        LessonState(
                            id=lesson,
                            student_id=student_id,
                            owner=owner,
                            content=content,
                            updated_at=moment,
                        )
                    )
                else:
                    found.content, found.updated_at = content, moment
                await db.commit()
                await _purge_now_and_then(db)
    finally:
        _WRITING.discard(lesson)


async def _purge_now_and_then(db) -> None:
    global _last_purge
    if time.monotonic() - _last_purge < PURGE_EVERY_S:
        return
    _last_purge = time.monotonic()
    await purge(db)


async def purge(db, moment: datetime | None = None) -> int:
    """The states of lessons idle for LESSON_STATE_TTL, deleted; how many."""
    from sqlalchemy import or_, select

    from app.accounts.models import LessonState, Student

    moment = moment or _now()
    limit = moment - LESSON_STATE_TTL
    longer = moment - kept_for("student")  # A2: a signed-in student's lesson, reminders on
    off = select(Student.id).where(Student.reminders.is_(False))
    gone = (
        await db.execute(
            delete(LessonState).where(
                LessonState.updated_at < limit,
                or_(
                    LessonState.student_id.is_(None),
                    LessonState.updated_at < longer,
                    LessonState.student_id.in_(off),
                ),
            )
        )
    ).rowcount or 0
    await db.commit()
    if gone:
        log.info("lesson states: %d purged (idle)", gone)
    return gone


def _fresh(moment: datetime, student_id: str | None = None, at: datetime | None = None) -> bool:
    from app.accounts.models import aware

    return aware(moment) >= (at or _now()) - kept_for(student_id)


async def load(lesson: str) -> tuple[str, dict] | None:
    """(owner, state) of `lesson`, or None: unknown, or idle for more than LESSON_STATE_TTL."""
    pending = _PENDING.get(lesson)
    found = pending or _MEMORY.get(lesson)
    if found is None and _db():
        from app.accounts.models import LessonState
        from app.db import get_sessionmaker

        async with get_sessionmaker()() as db:
            row = await db.get(LessonState, lesson)
        if row is not None:
            found = (row.owner, row.student_id, row.content, row.updated_at)
    if found is None or not _fresh(found[3], found[1]):
        return None
    try:
        data = json.loads(found[2])
    except ValueError:
        log.warning("lesson state %s unreadable", lesson)
        return None
    if not isinstance(data, dict) or data.get("version") != VERSION:
        return None
    return found[0], data


def forget(lesson: str | None = None) -> None:
    """Tests: the states kept without a database (all of them when `lesson` is None)."""
    if lesson is None:
        _MEMORY.clear()
        _PENDING.clear()
    else:
        _MEMORY.pop(lesson, None)
        _PENDING.pop(lesson, None)


def drop(lesson: str) -> None:
    """A lesson stopped for good (its start refused after a slow check): never reloaded."""
    _MEMORY.pop(lesson, None)
    _PENDING.pop(lesson, None)
    if not _db():
        return
    from app.db import in_background

    async def write() -> None:
        from app.accounts.models import LessonState
        from app.db import get_sessionmaker

        async with get_sessionmaker()() as db:
            await db.execute(delete(LessonState).where(LessonState.id == lesson))
            await db.commit()

    in_background(write)
