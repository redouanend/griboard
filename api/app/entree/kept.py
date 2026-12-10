"""V1 (DECISIONS 10/12 17 h 50): the text of a course kept 30 days in the database.

A document lives one hour in memory (`store.TTL_S`). The text the code extracted from a course
(never the file: no PDF, no page image) is kept COURSE_DAYS days on the account that sent it,
so that « Mon examen » and « Une autre notion du cours » still work after that hour: the
reading is rebuilt from it (`restore`, text pages only) under its first id. Only for an
account (`s:<id>`), erased with it (cascade and `service.erase`), purged after its days by the
daily task (`purge`). Logs carry the reading id, never the text.
"""

import asyncio
import json
import logging
from datetime import datetime, timedelta

from sqlalchemy import delete, select

from app.accounts.models import CourseText, aware, now
from app.config import get_settings
from app.entree import store
from app.entree.exam import has_text
from app.entree.files import Document, Page

log = logging.getLogger(__name__)

COURSE_DAYS = 30
TEXT_MAX = 2_000_000  # characters kept at most (a very long course: its first pages)
_SAVING: set[asyncio.Task] = set()


def _student(owner: str | None) -> str | None:
    return owner[2:] if owner and owner.startswith("s:") else None


def pages_json(doc: Document) -> str:
    out: list[list] = []
    total = 0
    for page in doc.pages:
        text = page.text or ""
        if total + len(text) > TEXT_MAX:
            break
        total += len(text)
        out.append([page.number, text])
    return json.dumps(out, ensure_ascii=False)


async def keep(up: store.Upload, moment: datetime | None = None) -> bool:
    """The text of `up` kept on its account (once; its days count from the first time)."""
    student = _student(up.owner)
    if not get_settings().database_url or student is None or not has_text(up.doc):
        return False
    assert up.doc is not None
    from app.db import get_sessionmaker

    moment = moment or now()
    try:
        async with get_sessionmaker()() as db:
            if await db.get(CourseText, up.id) is not None:
                return True
            db.add(
                CourseText(
                    id=up.id,
                    student_id=student,
                    kind=up.doc.kind[:16],
                    name=(up.doc.name or "")[:200],
                    title=(up.doc.title or "")[:200],
                    total_pages=up.doc.total_pages,
                    pages=pages_json(up.doc),
                    exam=up.exam,
                    created_at=moment,
                    expires_at=moment + timedelta(days=COURSE_DAYS),
                )
            )
            await db.commit()
    except Exception:  # noqa: BLE001 - never stops a lesson: the course stays one hour
        log.warning("course %s: its text could not be kept", up.id, exc_info=True)
        return False
    log.info("course %s: text kept %d days", up.id, COURSE_DAYS)
    return True


def keep_later(up: store.Upload) -> None:
    """`keep` in the background (the lesson never waits for it)."""
    if not get_settings().database_url or _student(up.owner) is None:
        return
    task = asyncio.get_running_loop().create_task(keep(up))
    _SAVING.add(task)
    task.add_done_callback(_SAVING.discard)


async def restore(key: str, owner: str | None, moment: datetime | None = None):
    """The reading `key` rebuilt from its kept text, for its own account only (else None)."""
    student = _student(owner)
    if not get_settings().database_url or student is None or not key:
        return None
    from app.db import get_sessionmaker

    moment = moment or now()
    try:
        async with get_sessionmaker()() as db:
            row = await db.get(CourseText, key)
    except Exception:  # noqa: BLE001 - no database: the course is gone
        log.warning("course %s: its kept text could not be read", key, exc_info=True)
        return None
    if row is None or row.student_id != student or aware(row.expires_at) <= moment:
        return None
    pages = [Page(number=int(n), text=str(t)) for n, t in json.loads(row.pages)]
    doc = Document(
        kind=row.kind, pages=pages, total_pages=row.total_pages, name=row.name, title=row.title
    )
    text = "\n".join(p.text for p in pages)
    up = store.Upload(
        doc=doc,
        fingerprint=store.fingerprint(text),
        id=row.id,
        owner=f"s:{student}",
        partial=True,  # the whole course is there: any notion may be read
        exam=row.exam,
    )
    up.billed = True  # nothing was read again: no reading to bill
    store.add(up)
    log.info("course %s: taken again from its kept text", key)
    return up


async def find(key: str, request) -> store.Upload | None:
    """The reading `key`: in memory, else rebuilt from its kept text for the account asking."""
    up = store.get(key)
    if up is not None:
        return up
    from app.routes.comptes import owner_of  # the routes import this module

    return await restore(key, await owner_of(request))


async def forget(db, student_id: str) -> None:
    """The kept courses of an account (erased with it)."""
    await db.execute(delete(CourseText).where(CourseText.student_id == student_id))


async def listed(db, student_id: str) -> list[CourseText]:
    return list(
        (
            await db.scalars(
                select(CourseText)
                .where(CourseText.student_id == student_id)
                .order_by(CourseText.created_at)
            )
        ).all()
    )


async def purge(db, moment: datetime | None = None) -> int:
    """The kept courses past their days, deleted; how many."""
    moment = moment or now()
    gone = (
        await db.execute(delete(CourseText).where(CourseText.expires_at <= moment))
    ).rowcount or 0
    await db.commit()
    if gone:
        log.info("kept courses: %d purged (over %d days)", gone, COURSE_DAYS)
    return gone
