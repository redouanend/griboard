"""A2 (Redouane, 15/12 22 h 45): two reminders by e-mail, on by default, stopped in one click.

1. « Tes minutes sont revenues » (`minutes`): on Monday (Europe/Paris, from MONDAY_HOUR), at
   most once a week (its key: the Monday), only to a student away for RAPPEL_ABSENCE_JOURS days
   at least; never to a running offer (its minutes are not the week's), never to an admin.
2. « Reprends où tu t'étais arrêté » (`reprendre`): RAPPEL_REPRENDRE_JOURS days after a lesson
   (or the lesson of a notion of a course) left in the middle: at least one step played, not
   the last one, neither finished nor opened again since. Once per lesson (its key). The
   button opens exactly this lesson again (`durable.kept_for` keeps it long enough).

Never to a student who unsubscribed (`students.reminders`), never more than one reminder every
GAP (3 days), both kinds together, and never more than WEEK_MAX in 7 days. The service e-mails
(sign-in, payment, cancellation, inactive account, welcome) never read any of this.

Each reminder is first written in `reminders_sent` (unique per student, kind and key) and
committed, then sent: a restart never sends it twice (a send that failed frees its row: the
next run tries again; Resend's idempotency key stops a double). An hourly task of the API
(`start`, from the lifespan of main.py) and the same function for a test (`sweep`).

The unsubscribe link is signed (HMAC-SHA256 of the account id with RAPPELS_CLE): no sign-in,
nothing stored. Without RAPPELS_CLE no reminder is sent (except with the fake e-mail provider of
the tests and the e2e, which signs with a fixed development key).
"""

import asyncio
import hashlib
import hmac
import json
import logging
from dataclasses import dataclass
from datetime import datetime, timedelta
from urllib.parse import quote

from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.accounts import temps
from app.accounts.models import (
    AuthSession,
    Board,
    CourseSpace,
    LessonState,
    ReminderSent,
    Student,
    aware,
    now,
)
from app.config import Settings
from app.emails import eleves
from app.emails.eleves import Unsubscribe
from app.providers.email import EmailMessage, LimitedEmail

log = logging.getLogger(__name__)

MINUTES = "minutes"
RESUME = "reprendre"
GAP = timedelta(days=3)  # at most one reminder in 3 days, both kinds together
WEEK = timedelta(days=7)
WEEK_MAX = 2  # and at most 2 in 7 days
MONDAY_HOUR = 9  # « Tes minutes sont revenues » never in the night (Paris time)
FIRST_RUN_S = 180.0  # after a start (never during the tests, which stop sooner)
EVERY_S = 3600.0
DEV_KEY = "griboard-rappels-dev"  # only with EMAIL_PROVIDER=fake (tests, e2e)
_SCOPE = b"griboard-rappels-v1:"
EXAM_QUERY = "examen=1"  # a page « Mon cours » in « Mes tableaux », not a lesson


# --- the signed unsubscribe link --------------------------------------------------------------


def signing_key(settings: Settings) -> bytes | None:
    if settings.rappels_cle.strip():
        return settings.rappels_cle.strip().encode()
    if settings.email_provider.strip().lower() == "fake":
        return DEV_KEY.encode()
    return None


def _signature(student_id: str, key: bytes) -> str:
    return hmac.new(key, _SCOPE + student_id.encode(), hashlib.sha256).hexdigest()[:32]


def token(student_id: str, settings: Settings) -> str:
    key = signing_key(settings)
    if key is None:
        raise ValueError("RAPPELS_CLE is empty")
    return f"{student_id}.{_signature(student_id, key)}"


def student_of(raw: str, settings: Settings) -> str | None:
    """The account a token was signed for, or None (malformed, forged, no key)."""
    key = signing_key(settings)
    if key is None or not raw or len(raw) > 120 or raw.count(".") != 1:
        return None
    student_id, sent = raw.split(".")
    if not student_id or not hmac.compare_digest(sent, _signature(student_id, key)):
        return None
    return student_id


def links(student_id: str, settings: Settings) -> Unsubscribe:
    site = settings.public_url.rstrip("/")
    signed = quote(token(student_id, settings), safe="")
    return Unsubscribe(
        page=f"{site}/rappels?jeton={signed}",
        one_click=f"{site}/api/rappels/desinscription?jeton={signed}",
    )


# --- once, and not too often ------------------------------------------------------------------


async def may_send(db: AsyncSession, student_id: str, moment: datetime) -> bool:
    """No reminder in the last GAP, fewer than WEEK_MAX in the last 7 days."""
    sent = (
        await db.scalars(
            select(ReminderSent.sent_at).where(
                ReminderSent.student_id == student_id, ReminderSent.sent_at > moment - WEEK
            )
        )
    ).all()
    if any(aware(at) > moment - GAP for at in sent):
        return False
    return len(sent) < WEEK_MAX


async def _claim(db: AsyncSession, student_id: str, kind: str, key: str, moment: datetime) -> bool:
    """Writes the reminder before its send (committed): False when it was already there."""
    db.add(ReminderSent(student_id=student_id, kind=kind, key=key[:64], sent_at=moment))
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        return False
    return True


async def _release(db: AsyncSession, student_id: str, kind: str, key: str) -> None:
    await db.execute(
        delete(ReminderSent).where(
            ReminderSent.student_id == student_id,
            ReminderSent.kind == kind,
            ReminderSent.key == key[:64],
        )
    )
    await db.commit()


async def _already(db: AsyncSession, student_id: str, kind: str, key: str) -> bool:
    found = await db.scalar(
        select(func.count())
        .select_from(ReminderSent)
        .where(
            ReminderSent.student_id == student_id,
            ReminderSent.kind == kind,
            ReminderSent.key == key[:64],
        )
    )
    return bool(found)


async def _send(
    db: AsyncSession,
    sender: LimitedEmail,
    student: Student,
    kind: str,
    key: str,
    message: EmailMessage,
    moment: datetime,
) -> bool:
    if not await _claim(db, student.id, kind, key, moment):
        return False
    try:
        await sender.send(message)
    except Exception as exc:  # noqa: BLE001 - a failed send is tried again next hour
        log.warning("reminder « %s » not sent: %s (next run)", kind, type(exc).__name__)
        await _release(db, student.id, kind, key)
        return False
    log.info("reminder « %s » sent", kind)
    return True


# --- « Reprends où tu t'étais arrêté » ---------------------------------------------------------


@dataclass(frozen=True)
class Left:
    """A lesson left in the middle: what the reminder says, and where its button goes."""

    lesson: str
    title: str
    step: str
    number: int
    path: str  # on the site


def _where(content: str) -> tuple[str, str, int] | None:
    """(title of the lesson, title of the step reached, its number) of a lesson state left in
    the middle, or None (unreadable, refused, not begun, on its last step)."""
    from app.scenario.titres import unprefixed

    try:
        data = json.loads(content)
        session = data["session"]
        header = session.get("header") or {}
        plan = [p for p in header.get("plan") or [] if isinstance(p, dict)]
        steps = [s.get("id") for s in session.get("steps") or [] if isinstance(s, dict)]
    except (ValueError, KeyError, TypeError, AttributeError):
        return None
    if session.get("refused") or not plan or not steps:
        return None
    ids = [p.get("id") for p in plan]
    reached = steps[-1]
    if reached not in ids:
        return None
    number = ids.index(reached) + 1
    if number >= len(ids):
        return None  # on its last step: as good as finished
    step = unprefixed(str(plan[number - 1].get("title") or "")).strip()
    return str(header.get("title") or "").strip(), step, number


def _course_item(raw: str, lesson: str) -> tuple[str, str, bool] | None:
    """(rank, title, seen) of the notion (or the mock exam) of a course whose lesson this is."""
    from app.entree import espace

    try:
        plan = espace.Plan.model_validate_json(raw)
    except ValueError:
        return None
    for notion in plan.notions():
        if notion.session == lesson:
            return notion.id, notion.titre, notion.etat == "v"
    if plan.blanc.session == lesson:
        return espace.MOCK, "Examen blanc", plan.blanc.etat == "v"
    return None


async def left_in_the_middle(
    db: AsyncSession, student: Student, state: LessonState, since: datetime
) -> Left | None:
    """The lesson `state` of `student` if it is a reminder's: left in the middle, not finished,
    not opened again after `since` (its board written later says it was)."""
    where = _where(state.content)
    if where is None:
        return None
    title, step, number = where
    board = await db.get(Board, (student.id, state.id))
    if board is not None:
        if board.state != "en_cours" or aware(board.updated_at) > since:
            return None
        if board.query == EXAM_QUERY or board.query.startswith(f"{EXAM_QUERY}&"):
            return None
        query = f"{board.query}&" if board.query else ""
        path = f"/lecon/nouvelle?{query}session={quote(state.id, safe='')}"
        return Left(state.id, board.title or title, step, number, path)
    spaces = (
        await db.scalars(select(CourseSpace).where(CourseSpace.student_id == student.id))
    ).all()
    for space in spaces:
        item = _course_item(space.plan, state.id)
        if item is None:
            continue
        rank, notion, seen = item
        if seen:
            return None
        path = f"/examen?id={quote(space.id, safe='')}&reprendre={quote(rank, safe='')}"
        return Left(state.id, notion or title, step, number, path)
    return None  # neither a board nor a course: nothing to open it again from


async def _resume(
    db: AsyncSession, sender: LimitedEmail, settings: Settings, moment: datetime
) -> int:
    from app.generation import durable

    days = settings.rappel_reprendre_jours
    if days <= 0:
        return 0
    since = moment - timedelta(days=days)
    oldest = moment - durable.kept_for("student")
    rows = (
        await db.execute(
            select(LessonState, Student)
            .join(Student, Student.id == LessonState.student_id)
            .where(
                Student.reminders.is_(True),
                LessonState.updated_at <= since,
                LessonState.updated_at >= oldest,
            )
            .order_by(LessonState.updated_at)
        )
    ).all()
    sent = 0
    for state, student in rows:
        if not student.email or temps.is_admin(student, settings):
            continue
        if await _already(db, student.id, RESUME, state.id):
            continue
        found = await left_in_the_middle(db, student, state, since)
        if found is None or not await may_send(db, student.id, moment):
            continue
        message = eleves.resume_lesson(
            student.email,
            student.display_name,
            found.title,
            found.step,
            found.number,
            settings.public_url.rstrip("/") + found.path,
            settings.public_url,
            student.id,
            state.id,
            links(student.id, settings),
            days,
        )
        sent += await _send(db, sender, student, RESUME, state.id, message, moment)
    return sent


# --- « Tes minutes sont revenues » ------------------------------------------------------------


def monday_time(moment: datetime, settings: Settings) -> bool:
    """Monday in Paris, from MONDAY_HOUR."""
    local = aware(moment) + temps.paris_offset(aware(moment))
    return local.weekday() == 0 and local.hour >= MONDAY_HOUR


async def _minutes_back(
    db: AsyncSession, sender: LimitedEmail, settings: Settings, moment: datetime
) -> int:
    from app.accounts.inactifs import _last_seen

    if settings.temps_semaine_min <= 0 or not monday_time(moment, settings):
        return 0
    week = temps.week_key(moment)
    away = moment - timedelta(days=max(0, settings.rappel_absence_jours))
    recent = select(AuthSession.student_id).where(AuthSession.last_seen_at > away)
    done = select(ReminderSent.student_id).where(
        ReminderSent.kind == MINUTES, ReminderSent.key == week
    )
    found = (
        await db.scalars(
            select(Student).where(
                Student.reminders.is_(True),
                Student.last_login_at <= away,
                Student.id.not_in(recent),
                Student.id.not_in(done),
            )
        )
    ).all()
    sent = 0
    for student in found:
        if not student.email or temps.is_admin(student, settings):
            continue
        if temps.plan_active(student, moment):
            continue  # a running offer: its minutes are not the week's
        if await _last_seen(db, student) > away:
            continue
        if not await may_send(db, student.id, moment):
            continue
        message = eleves.minutes_back(
            student.email,
            student.display_name,
            settings.temps_semaine_min,
            settings.public_url,
            student.id,
            week,
            links(student.id, settings),
        )
        sent += await _send(db, sender, student, MINUTES, week, message, moment)
    return sent


# --- the hourly task --------------------------------------------------------------------------


async def sweep(
    db: AsyncSession, sender: LimitedEmail, settings: Settings, moment: datetime | None = None
) -> dict[str, int]:
    """Sends the reminders due at `moment` (the lessons left first: the more precise one)."""
    moment = moment or now()
    out = {RESUME: 0, MINUTES: 0}
    if not settings.rappels:
        return out
    if signing_key(settings) is None:
        log.warning("reminders: RAPPELS_CLE is empty, none sent")
        return out
    out[RESUME] = await _resume(db, sender, settings, moment)
    out[MINUTES] = await _minutes_back(db, sender, settings, moment)
    if out[RESUME] or out[MINUTES]:
        log.info("reminders: %(reprendre)s « reprendre », %(minutes)s « minutes »", out)
    return out


async def _loop(settings: Settings) -> None:
    from app.db import get_sessionmaker
    from app.routes.comptes import email_sender

    await asyncio.sleep(FIRST_RUN_S)
    while True:
        try:
            async with get_sessionmaker()() as db:
                await sweep(db, email_sender(), settings)
        except Exception:  # noqa: BLE001 - a failed run never stops the API; next hour again
            log.exception("reminders: the hourly run failed")
        await asyncio.sleep(EVERY_S)


def start(settings: Settings) -> asyncio.Task | None:
    """The hourly task (None without a database or with RAPPELS=0)."""
    if not settings.database_url or not settings.rappels:
        return None
    return asyncio.create_task(_loop(settings))
