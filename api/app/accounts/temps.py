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
  Stripe product in `plan_minutes`, else the grid of app/grille.py): per month from the day of
  the subscription (T1: <offre>_<periode>, app/grille.py), over its days for the pass.
A lesson started always ends: a balance only stops the next start.

A1 (DECISIONS 15/12 22 h 11): an account of ADMIN_EMAILS is never stopped by its minutes (the
offered ones, the week's, a plan's); its minutes and its cost are still counted, and the other
guards (daily cap, limits per IP and per account) apply to it as to anyone. Its balance says
`admin: true` (the site shows « ∞ admin »).

B0f (review B0, C2): the server debits too. TEMPS_DEPART_MIN when a lesson starts (`start`),
then the lesson costs the most of what the browser reported and of what the server served
(`serve`: the time between two requests of the lesson, each gap counted SERVED_GAP_S at most,
so a long pause is not): a browser that never reports still pays its lessons. A subscription
keeps its plan DELAI_GRACE_H after the end of its period while the renewal is paid.

B0g (DECISIONS 10/12 00 h 50): skipping steps does not save minutes. Each step shown, played or
skipped, counts at least its normal duration at 1x (its voice; else its planned duration):
a lesson costs max(its real active time, the sum of the normal durations of its steps shown),
written by the server when the browser asks the step after it (`shown`).
"""

import calendar
import logging
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app import grille
from app.accounts.models import Device, LessonUsage, Student, Trial, aware, now
from app.config import Settings

log = logging.getLogger(__name__)

# B0h: the plans and their minutes come from the grid (app/grille.py, ONE place); the minutes
# credited are those of the Stripe product (`plan_minutes`), the grid is their fallback
PLANS: tuple[str, ...] = grille.ORDER
PASS_DAYS = 7
MIN_SPEED, MAX_SPEED = 0.5, 2.0  # web/src/lib/board/speeds.ts
HIDDEN_KEPT_MS = 120_000  # a hidden tab counts for its first 2 minutes in a row
# B0g (DECISIONS 10/12 01 h 05): a lesson left open on a step (`attente`: the step played, the
# lesson waits) counts 2 more minutes at most, then nothing until the student acts again
IDLE_KEPT_MS = 120_000
SLACK_MS = 5_000  # the network between two reports
FIRST_REPORT_MS = 30_000  # a lesson the server did not see start (its first report)
MAX_PIECES = 400
STATES = ("actif", "attente", "pause", "cache")
SERVED_GAP_S = 120.0  # B0f: a gap between two requests of a lesson counts this long at most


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


def grace(student: Student) -> timedelta:
    """B0f (DECISIONS 09/12 22 h 30): a subscription still running at Stripe keeps its plan this
    long after the end of the period paid, while its renewal is paid (about an hour at Stripe).
    None for the pass, after a failed payment, a cancellation or a refund (no subscription)."""
    if student.plan in (None, "pass") or not student.stripe_subscription_id:
        return timedelta(0)
    if student.payment_failed_at is not None:
        return timedelta(0)
    from app.config import get_settings

    return timedelta(hours=max(0.0, get_settings().delai_grace_h))


def plan_active(student: Student, moment: datetime) -> bool:
    if student.plan not in PLANS or student.plan_started_at is None:
        return False
    started = aware(student.plan_started_at)
    if moment < started:
        return False
    if student.plan_ends_at is not None and moment >= aware(student.plan_ends_at) + grace(student):
        return False
    # the pass: its end (written from the `days` of its product, B0c), else PASS_DAYS
    pass_over = student.plan_ends_at is None and moment >= started + timedelta(days=PASS_DAYS)
    return not (student.plan == "pass" and pass_over)


def plan_minutes(student: Student) -> float:
    """The minutes of a period of the plan: those of its Stripe product (B0c), else the grid."""
    if student.plan_minutes is not None and student.plan_minutes > 0:
        return float(student.plan_minutes)
    return grille.minutes(student.plan or "")


def period_start(student: Student, moment: datetime) -> datetime:
    """The start of the current period of an active plan (the pass: its start; else the last
    monthly anniversary of the subscription)."""
    started = aware(student.plan_started_at or moment)
    if student.plan == "pass":
        return started
    if student.plan_ends_at is not None and moment >= aware(student.plan_ends_at):
        # B0f: the grace period stays in the period paid (its renewal opens the next month)
        moment = aware(student.plan_ends_at) - timedelta(microseconds=1)
    months = (moment.year - started.year) * 12 + moment.month - started.month
    begin = _add_months(started, max(0, months))
    if begin > moment:
        begin = _add_months(started, max(0, months - 1))
    return begin


# --- balances ----------------------------------------------------------------------------------


def admin_emails(settings: Settings) -> set[str]:
    """A1: the addresses of ADMIN_EMAILS (comma-separated), case and spaces ignored."""
    return {x.strip().lower() for x in settings.admin_emails.split(",") if x.strip()}


def is_admin(student: Student | None, settings: Settings) -> bool:
    """A1: an account whose e-mail is in ADMIN_EMAILS (its minutes never stop it)."""
    if student is None or not student.email:
        return False
    return student.email.strip().lower() in admin_emails(settings)


@dataclass
class Balance:
    offer: str  # "sans_compte", "gratuit" or the plan
    subscriber: bool
    minutes: float  # left (>= 0)
    period: str  # "sans_compte", "offertes", "semaine", "mois", "pass"
    admin: bool = False  # A1: an account of ADMIN_EMAILS (never stopped by its minutes)

    def out(self, per_lesson: float) -> dict[str, Any]:
        body: dict[str, Any] = {
            "offre": self.offer,
            "abonne": self.subscriber,
            "minutes": round(self.minutes, 1),
            "lecons": round(self.minutes / per_lesson) if per_lesson > 0 else 0,
            "periode": self.period,
        }
        if self.admin:  # A1: said only for an admin (« ∞ admin » on the site)
            body["admin"] = True
        return body

    @property
    def stops(self) -> bool:
        """No lesson may start on this balance (A1: never for an admin)."""
        return self.minutes <= 0 and not self.admin


def anonymous_balance(device: Device, settings: Settings) -> Balance:
    left = max(0.0, settings.temps_sans_compte_min - (device.anon_min or 0.0))
    return Balance("sans_compte", False, left, "sans_compte")


def balance(student: Student, settings: Settings, moment: datetime | None = None) -> Balance:
    held = _balance(student, settings, moment or now())
    held.admin = is_admin(student, settings)
    return held


def _balance(student: Student, settings: Settings, moment: datetime) -> Balance:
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


def refill(student: Student, settings: Settings, moment: datetime | None = None) -> dict[str, Any]:
    """P2: what the window of the time pill says about the minutes coming back.

    `minutes_periode`: the minutes of a period (the plan's per month or pass, else the free
    minutes of a week); `recharge`: the Paris day they come back (a free account: next Monday;
    a subscription: the next monthly anniversary; the pass: none); `fin`: the Paris day the
    plan paid ends or renews (subscriptions and the pass), else None."""
    moment = moment or now()
    if plan_active(student, moment):
        ends = aware(student.plan_ends_at) if student.plan_ends_at is not None else None
        if student.plan == "pass":
            end = ends or aware(student.plan_started_at or moment) + timedelta(days=PASS_DAYS)
            return {
                "minutes_periode": plan_minutes(student),
                "recharge": None,
                "fin": paris_day(end).isoformat(),
            }
        nxt = _add_months(period_start(student, moment), 1)
        return {
            "minutes_periode": plan_minutes(student),
            "recharge": paris_day(nxt).isoformat(),
            "fin": paris_day(ends).isoformat() if ends is not None else None,
        }
    monday = date.fromisoformat(week_key(moment)) + timedelta(days=7)
    return {
        "minutes_periode": settings.temps_semaine_min,
        "recharge": monday.isoformat(),
        "fin": None,
    }


def left(student: Student, settings: Settings, moment: datetime) -> float:
    """A1: the minutes the student still has before a start is refused: the balance, plus the
    week's minutes behind the offered ones (they come right after)."""
    held = _balance(student, settings, moment)
    if held.period != "offertes":
        return held.minutes
    used = student.week_used if student.week_key == week_key(moment) else 0.0
    return held.minutes + max(0.0, settings.temps_semaine_min - used)


def debit(student: Student, minutes: float, moment: datetime | None = None) -> None:
    """Takes `minutes` from the balance; a lesson that goes beyond it is never stopped (the
    week or the period simply ends used). A1: the e-mail « minutes bientôt épuisées » when the
    balance goes under its threshold (`emails.avis.minutes_checked`)."""
    moment = moment or now()
    if minutes <= 0:
        return
    from app.config import get_settings
    from app.emails import avis

    settings = get_settings()
    before = left(student, settings, moment)
    _debit(student, minutes, moment)
    try:
        avis.minutes_checked(student, before, left(student, settings, moment), moment, settings)
    except Exception:  # noqa: BLE001 - an e-mail never stops a debit
        log.exception("minutes warning: check failed")


def _debit(student: Student, minutes: float, moment: datetime) -> None:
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
    db: AsyncSession, student: Student, device_id: str | None, settings: Settings, ip: str = ""
) -> bool:
    """A new account: the offered minutes, once per verified e-mail and per device (the trial
    of B0a), minus the minutes this browser used without an account."""
    from app.accounts.service import claim_trial

    if not await claim_trial(db, student, device_id, ip=ip):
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
    total, hidden_ms, _ = counted(pieces, elapsed_ms, hidden_ms, 0)
    return total, hidden_ms


def counted(
    pieces: list[dict[str, Any]],
    elapsed_ms: float,
    hidden_ms: int,
    idle_ms: int,
    slack_ms: float = SLACK_MS,
) -> tuple[float, int, int]:
    """`counted_ms` and (B0g) the streak without any action of the student: an `attente` piece
    (the step played, the lesson waits) counts IDLE_KEPT_MS in a row at most; the streak starts
    again with an `actif` piece (the lesson plays) or a piece marked `action` (a click, a word,
    a key, the tab shown again). (ms at 1x, hidden streak, idle streak)."""
    budget = max(0.0, elapsed_ms) + slack_ms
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
        if piece.get("action") is True or state == "actif":
            idle_ms = 0
        if state == "actif":
            total += ms * speed
            hidden_ms = 0
        elif state == "attente":
            kept = min(ms, max(0, IDLE_KEPT_MS - idle_ms))
            total += kept * speed
            idle_ms = min(idle_ms + int(ms), 10 * IDLE_KEPT_MS)
            hidden_ms = 0
        elif state == "cache":
            kept = min(ms, max(0, HIDDEN_KEPT_MS - hidden_ms))
            total += kept * speed
            hidden_ms = min(hidden_ms + int(ms), 10 * HIDDEN_KEPT_MS)
        else:  # "pause" or unknown: not counted
            hidden_ms = 0
    return total, hidden_ms, idle_ms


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
    until: datetime | None = None,
) -> float:
    """Counts a report of the browser; the minutes counted (already debited). FIA1: `until`,
    the moment an error of ours stopped the lesson: only the time before it is counted (the
    time of the pieces bounded by it), nothing after."""
    moment = moment or now()
    row, made = await lesson_of(db, lesson_id, student, device.id, moment)
    if made:
        elapsed = FIRST_REPORT_MS
    else:
        elapsed = (moment - aware(row.last_event_at)).total_seconds() * 1000
    slack = SLACK_MS
    if until is not None:
        stop = aware(until)
        if made or stop <= aware(row.last_event_at):  # already counted up to the error
            await db.flush()
            return 0.0
        elapsed = min(elapsed, (stop - aware(row.last_event_at)).total_seconds() * 1000)
        slack = 0.0  # not a millisecond beyond the error
        moment = min(moment, stop)  # the next report starts from the error: nothing more
    lesson_ms, row.hidden_ms, row.idle_ms = counted(
        pieces, elapsed, row.hidden_ms or 0, row.idle_ms or 0, slack
    )
    row.last_event_at = moment
    minutes = lesson_ms / 60_000
    row.minutes = (row.minutes or 0.0) + minutes
    settle(row, student, device, moment)
    await db.flush()
    return minutes


# --- B0f: what the server debits by itself -------------------------------------------------------


def _take(student: Student | None, device: Device | None, minutes: float, moment: datetime) -> None:
    if student is not None:
        debit(student, minutes, moment)
    elif device is not None:
        device.anon_min = (device.anon_min or 0.0) + minutes


def settle(
    row: LessonUsage, student: Student | None, device: Device | None, moment: datetime
) -> float:
    """Debits what the lesson owes beyond what was already taken: its cost is the most of the
    start's minimum, of the minutes reported by the browser, of the time the server served and
    (B0g) of the normal durations of the steps shown."""
    owed = max(row.minutes or 0.0, row.served_min or 0.0, row.normal_min or 0.0) - (
        row.debited or 0.0
    )
    if owed <= 0:
        return 0.0
    _take(student, device, owed, moment)
    row.debited = (row.debited or 0.0) + owed
    return owed


def _credit(student: Student, minutes: float, moment: datetime) -> None:
    """Gives `minutes` back (a lesson that failed): undoes `_debit`, the week's minutes first,
    then the offered ones; a subscription gets them back in its period."""
    if minutes <= 0:
        return
    if plan_active(student, moment):
        if student.period_key == period_start(student, moment).isoformat():
            student.period_used = max(0.0, (student.period_used or 0.0) - minutes)
        return
    if student.week_key == week_key(moment):
        back = min(student.week_used or 0.0, minutes)
        student.week_used = (student.week_used or 0.0) - back
        minutes -= back
    if minutes > 0:
        student.offered_min = (student.offered_min or 0.0) + minutes


async def refund_failure(db: AsyncSession, lesson_id: str, moment: datetime | None = None) -> float:
    """A lesson stopped by an error of ours: the student pays only what was shown before it
    (the minutes reported as played, the steps shown), never the start's minimum nor the time
    the server spent writing. The minutes given back."""
    moment = moment or now()
    row = await db.get(LessonUsage, lesson_id, with_for_update=True)
    if row is None:
        return 0.0
    kept = max(row.minutes or 0.0, row.normal_min or 0.0)
    back = (row.debited or 0.0) - kept
    # whatever the server counts after the error is not owed either
    row.served_min = min(row.served_min or 0.0, kept)
    if back <= 0:
        await db.flush()
        return 0.0
    student = await db.get(Student, row.student_id) if row.student_id else None
    if student is not None:
        _credit(student, back, moment)
    elif row.device_id:
        device = await db.get(Device, row.device_id)
        if device is not None:
            device.anon_min = max(0.0, (device.anon_min or 0.0) - back)
    row.debited = kept
    await db.flush()
    return back


async def resume(db: AsyncSession, lesson_id: str, moment: datetime | None = None) -> None:
    """FIA1: a lesson stopped by an error of ours goes on (a step written again): the reports
    of the browser count from now (never the time the lesson was stopped)."""
    moment = moment or now()
    row = await db.get(LessonUsage, lesson_id, with_for_update=True)
    if row is not None and aware(row.last_event_at) < moment:
        row.last_event_at = moment
        await db.flush()


async def start(
    db: AsyncSession,
    lesson_id: str,
    student: Student | None,
    device: Device | None,
    minutes: float,
    moment: datetime | None = None,
) -> None:
    """A lesson starts: known from here with its owner, and its first minutes taken now (in the
    transaction of the check of the balance)."""
    moment = moment or now()
    owner = device if device is not None and device.id else None
    row = await db.get(LessonUsage, lesson_id, with_for_update=True)
    if row is None:
        row = LessonUsage(
            id=lesson_id,
            student_id=student.id if student else None,
            device_id=owner.id if owner is not None else None,
            started_at=moment,
            last_event_at=moment,
            minutes=0.0,
            hidden_ms=0,
            served_min=0.0,
            debited=0.0,
        )
        db.add(row)
    elif row.student_id is None and row.device_id is None:  # written first by `started`
        row.student_id = student.id if student else None
        row.device_id = owner.id if owner is not None else None
    owed = max(0.0, minutes) - (row.debited or 0.0)
    if owed > 0:
        _take(student, owner, owed, moment)
        row.debited = (row.debited or 0.0) + owed
    await db.flush()


async def serve(
    db: AsyncSession, lesson_id: str, served_min: float, moment: datetime | None = None
) -> float:
    """The server served the lesson `served_min` minutes so far: what it owes beyond is taken
    from its owner (an account, else its browser). The minutes taken now."""
    moment = moment or now()
    row = await db.get(LessonUsage, lesson_id, with_for_update=True)
    if row is None or served_min <= (row.served_min or 0.0):
        return 0.0
    row.served_min = served_min
    student = await db.get(Student, row.student_id) if row.student_id else None
    device = await db.get(Device, row.device_id) if row.device_id and student is None else None
    taken = settle(row, student, device, moment)
    await db.flush()
    return taken


async def shown(
    db: AsyncSession, lesson_id: str, normal_min: float, moment: datetime | None = None
) -> float:
    """B0g: the steps shown of the lesson last `normal_min` minutes at 1x (their voice): what it
    owes beyond is taken from its owner (skipping steps does not save minutes). Taken now."""
    moment = moment or now()
    row = await db.get(LessonUsage, lesson_id, with_for_update=True)
    if row is None or normal_min <= (row.normal_min or 0.0):
        return 0.0
    row.normal_min = normal_min
    student = await db.get(Student, row.student_id) if row.student_id else None
    device = await db.get(Device, row.device_id) if row.device_id and student is None else None
    taken = settle(row, student, device, moment)
    await db.flush()
    return taken
