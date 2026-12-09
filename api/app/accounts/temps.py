"""B0b: the minutes of lesson, counted by the server.

The browser sends what it saw, in pieces (`{"ms", "vitesse", "etat"}`): `actif` (the lesson
plays, waits for an answer, an exchange), `pause` (« Petite pause », a window open) or `cache`
(the tab hidden). The server turns them into minutes **brought back to the speed 1x** (1 real
minute at 2x = 2 minutes, at 0.75x = 0.75), never more than the real time elapsed since the
last report times the highest speed: a pause is not counted, a hidden tab only for its first
2 minutes in a row.

Balances (DECISIONS « Gratuit, version finale », « Grille de la bêta, en minutes »):
- without an account: TEMPS_SANS_COMPTE_MIN per browser (then the account is asked);
- free: TEMPS_OFFERT_MIN offered once (the trial: one per verified e-mail and per device,
  minus what the browser used without an account), then TEMPS_SEMAINE_MIN per week (Monday
  0 h, Europe/Paris) once the offered minutes are used up;
- subscribers (`plan`, written by the Stripe webhooks, app/accounts/paiement.py; minutes of the
  Stripe product in `plan_minutes`): 420 min per month (mensuel, trimestriel, annuel, from
  the day of the subscription), Pass 360 min over 7 days, Étudiant 240 min per month.
A lesson started always ends: a balance only stops the next start.
"""

import calendar
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.accounts.models import Device, LessonUsage, Student, Trial, aware, now
from app.config import Settings

PLANS: dict[str, float] = {
    "mensuel": 420.0,
    "trimestriel": 420.0,
    "annuel": 420.0,
    "etudiant": 240.0,
    "pass": 360.0,
}
PASS_DAYS = 7
MIN_SPEED, MAX_SPEED = 0.5, 2.0  # web/src/lib/board/speeds.ts
HIDDEN_KEPT_MS = 120_000  # a hidden tab counts for its first 2 minutes in a row
SLACK_MS = 5_000  # the network between two reports
FIRST_REPORT_MS = 30_000  # a lesson the server did not see start (its first report)
MAX_PIECES = 400
STATES = ("actif", "pause", "cache")


# --- Europe/Paris, without a time-zone database (none on Windows without tzdata) ------------


def _last_sunday(year: int, month: int) -> date:
    last = date(year, month, calendar.monthrange(year, month)[1])
    return last - timedelta(days=(last.weekday() + 1) % 7)


def paris_offset(moment: datetime) -> timedelta:
    """CET (+1) or CEST (+2): summer time from the last Sunday of March, 1 h UTC, to the last
    Sunday of October, 1 h UTC (the rule of the European Union)."""
    moment = aware(moment).astimezone(UTC)
    start = datetime.combine(_last_sunday(moment.year, 3), datetime.min.time(), UTC)
    end = datetime.combine(_last_sunday(moment.year, 10), datetime.min.time(), UTC)
    summer = start + timedelta(hours=1) <= moment < end + timedelta(hours=1)
    return timedelta(hours=2 if summer else 1)


def paris_day(moment: datetime) -> date:
    moment = aware(moment).astimezone(UTC)
    return (moment + paris_offset(moment)).date()


def paris_midnight(moment: datetime) -> datetime:
    """The start of the Paris day of `moment`, in UTC."""
    day = paris_day(moment)
    guess = datetime.combine(day, datetime.min.time(), UTC)
    return guess - paris_offset(guess)


def week_key(moment: datetime) -> str:
    """The Monday (Europe/Paris) of the week of `moment`: « 2026-12-07 »."""
    day = paris_day(moment)
    return (day - timedelta(days=day.weekday())).isoformat()


# --- subscriptions -----------------------------------------------------------------------------


def _add_months(start: datetime, months: int) -> datetime:
    month = start.month - 1 + months
    year, month = start.year + month // 12, month % 12 + 1
    day = min(start.day, calendar.monthrange(year, month)[1])
    return start.replace(year=year, month=month, day=day)


def plan_active(student: Student, moment: datetime) -> bool:
    if student.plan not in PLANS or student.plan_started_at is None:
        return False
    started = aware(student.plan_started_at)
    if moment < started:
        return False
    if student.plan_ends_at is not None and moment >= aware(student.plan_ends_at):
        return False
    # the pass: its end (written from the `days` of its product, B0c), else PASS_DAYS
    pass_over = student.plan_ends_at is None and moment >= started + timedelta(days=PASS_DAYS)
    return not (student.plan == "pass" and pass_over)


def plan_minutes(student: Student) -> float:
    """The minutes of a period of the plan: those of its Stripe product (B0c), else the grid."""
    if student.plan_minutes is not None and student.plan_minutes > 0:
        return float(student.plan_minutes)
    return PLANS.get(student.plan or "", 0.0)


def period_start(student: Student, moment: datetime) -> datetime:
    """The start of the current period of an active plan (the pass: its start; else the last
    monthly anniversary of the subscription)."""
    started = aware(student.plan_started_at or moment)
    if student.plan == "pass":
        return started
    months = (moment.year - started.year) * 12 + moment.month - started.month
    begin = _add_months(started, max(0, months))
    if begin > moment:
        begin = _add_months(started, max(0, months - 1))
    return begin


# --- balances ----------------------------------------------------------------------------------


@dataclass
class Balance:
    offer: str  # "sans_compte", "gratuit" or the plan
    subscriber: bool
    minutes: float  # left (>= 0)
    period: str  # "sans_compte", "offertes", "semaine", "mois", "pass"

    def out(self, per_lesson: float) -> dict[str, Any]:
        return {
            "offre": self.offer,
            "abonne": self.subscriber,
            "minutes": round(self.minutes, 1),
            "lecons": round(self.minutes / per_lesson) if per_lesson > 0 else 0,
            "periode": self.period,
        }


def anonymous_balance(device: Device, settings: Settings) -> Balance:
    left = max(0.0, settings.temps_sans_compte_min - (device.anon_min or 0.0))
    return Balance("sans_compte", False, left, "sans_compte")


def balance(student: Student, settings: Settings, moment: datetime | None = None) -> Balance:
    moment = moment or now()
    if plan_active(student, moment):
        key = period_start(student, moment).isoformat()
        used = student.period_used if student.period_key == key else 0.0
        plan = student.plan or ""
        period = "pass" if plan == "pass" else "mois"
        return Balance(plan, True, max(0.0, plan_minutes(student) - used), period)
    if (student.offered_min or 0.0) > 0:
        return Balance("gratuit", False, student.offered_min, "offertes")
    used = student.week_used if student.week_key == week_key(moment) else 0.0
    return Balance("gratuit", False, max(0.0, settings.temps_semaine_min - used), "semaine")


def debit(student: Student, minutes: float, moment: datetime | None = None) -> None:
    """Takes `minutes` from the balance; a lesson that goes beyond it is never stopped (the
    week or the period simply ends used)."""
    moment = moment or now()
    if minutes <= 0:
        return
    if plan_active(student, moment):
        key = period_start(student, moment).isoformat()
        if student.period_key != key:
            student.period_key, student.period_used = key, 0.0
        student.period_used = (student.period_used or 0.0) + minutes
        return
    offered = student.offered_min or 0.0
    taken = min(offered, minutes)
    student.offered_min = offered - taken
    rest = minutes - taken
    if rest > 0:
        key = week_key(moment)
        if student.week_key != key:
            student.week_key, student.week_used = key, 0.0
        student.week_used = (student.week_used or 0.0) + rest


async def grant_trial(
    db: AsyncSession, student: Student, device_id: str | None, settings: Settings
) -> bool:
    """A new account: the offered minutes, once per verified e-mail and per device (the trial
    of B0a), minus the minutes this browser used without an account."""
    from app.accounts.service import claim_trial

    if not await claim_trial(db, student, device_id):
        return False
    device = await db.get(Device, device_id) if device_id else None
    used = device.anon_min if device is not None else 0.0
    student.offered_min = max(0.0, settings.temps_offert_min - (used or 0.0))
    await db.flush()
    return True


# --- the social bonus --------------------------------------------------------------------------


async def bonus_offered(
    db: AsyncSession, student: Student, settings: Settings, moment: datetime | None = None
) -> bool:
    """Once per account, after the offered minutes of the trial are used up, when the setting
    is on and both addresses are known."""
    moment = moment or now()
    if not settings.bonus_reseaux or not settings.bonus_instagram_url:
        return False
    if not settings.bonus_tiktok_url or student.bonus_at is not None:
        return False
    if plan_active(student, moment) or (student.offered_min or 0.0) > 0:
        return False
    had_trial = await db.scalar(select(Trial.key).where(Trial.student_id == student.id).limit(1))
    return had_trial is not None


async def take_bonus(db: AsyncSession, student: Student, settings: Settings) -> bool:
    if not await bonus_offered(db, student, settings):
        return False
    student.offered_min = (student.offered_min or 0.0) + settings.bonus_reseaux_min
    student.bonus_at = now()
    await db.flush()
    return True


# --- the reports of the browser ----------------------------------------------------------------


def counted_ms(
    pieces: list[dict[str, Any]], elapsed_ms: float, hidden_ms: int
) -> tuple[float, int]:
    """(lesson milliseconds at the speed 1x, the hidden streak after them). The real time of the
    pieces never goes beyond `elapsed_ms` (+ a little for the network): the rest is dropped."""
    budget = max(0.0, elapsed_ms) + SLACK_MS
    total = 0.0
    for piece in pieces[:MAX_PIECES]:
        if not isinstance(piece, dict):
            continue
        try:
            ms = float(piece.get("ms", 0))
            speed = float(piece.get("vitesse", 1))
        except (TypeError, ValueError):
            continue
        if not ms > 0 or budget <= 0:  # NaN, negative, nothing left
            continue
        ms = min(ms, budget)
        budget -= ms
        speed = min(MAX_SPEED, max(MIN_SPEED, speed)) if speed == speed else 1.0
        state = piece.get("etat")
        if state == "actif":
            total += ms * speed
            hidden_ms = 0
        elif state == "cache":
            kept = min(ms, max(0, HIDDEN_KEPT_MS - hidden_ms))
            total += kept * speed
            hidden_ms = min(hidden_ms + int(ms), 10 * HIDDEN_KEPT_MS)
        else:  # "pause" or unknown: not counted
            hidden_ms = 0
    return total, hidden_ms


class NotYours(ValueError):
    """A lesson of another student or browser."""


async def lesson_of(
    db: AsyncSession,
    lesson_id: str,
    student: Student | None,
    device_id: str | None,
    moment: datetime | None = None,
) -> tuple[LessonUsage, bool]:
    """(the lesson's row, made now): a lesson belongs to the browser that started it and to the
    account it signs in."""
    moment = moment or now()
    row = await db.get(LessonUsage, lesson_id)
    if row is None:
        row = LessonUsage(
            id=lesson_id,
            student_id=student.id if student else None,
            device_id=device_id,
            started_at=moment,
            last_event_at=moment,
            minutes=0.0,
            hidden_ms=0,
        )
        db.add(row)
        await db.flush()
        return row, True
    if row.student_id is None and row.device_id is None:  # started where no cookie was read
        row.student_id, row.device_id = (student.id if student else None), device_id
        return row, False
    same_student = student is not None and row.student_id == student.id
    same_device = device_id is not None and row.device_id == device_id
    if not same_student and not same_device:
        raise NotYours(lesson_id)
    if row.student_id is not None and student is not None and row.student_id != student.id:
        raise NotYours(lesson_id)
    if student is not None and row.student_id is None:
        row.student_id = student.id  # signed in during the lesson
    return row, False


async def report(
    db: AsyncSession,
    lesson_id: str,
    pieces: list[dict[str, Any]],
    student: Student | None,
    device: Device,
    moment: datetime | None = None,
) -> float:
    """Counts a report of the browser; the minutes counted (already debited)."""
    moment = moment or now()
    row, made = await lesson_of(db, lesson_id, student, device.id, moment)
    if made:
        elapsed = FIRST_REPORT_MS
    else:
        elapsed = (moment - aware(row.last_event_at)).total_seconds() * 1000
    lesson_ms, row.hidden_ms = counted_ms(pieces, elapsed, row.hidden_ms or 0)
    row.last_event_at = moment
    minutes = lesson_ms / 60_000
    row.minutes = (row.minutes or 0.0) + minutes
    if student is not None:
        debit(student, minutes, moment)
    else:
        device.anon_min = (device.anon_min or 0.0) + minutes
    await db.flush()
    return minutes
