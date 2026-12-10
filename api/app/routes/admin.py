"""B0h (DECISIONS 10/12 01 h, « page /admin complète »): GET /admin/tableau, read only, for the
e-mails of ADMIN_EMAILS only. No data of a student is served anywhere else.

- the students: e-mail, first name, sign-up, last visit, offer and end of its period,
  cancellation planned, minutes used (month, total) and left, cost (day, month, total), revenue
  and margin;
- the revenue (day, month, total, per offer; the refunds), the active subscribers;
- the total cost (models and voices, outside lessons included) and the cost per minute counted
  (the minutes taken from the balances, `lesson_usage.debited`).
Days and months are those of Europe/Paris. The margin (euros) = revenue net of the refunds −
Stripe fees − social contributions − cost (ADMIN_* settings, app/config.py).
"""

from collections import defaultdict
from datetime import UTC, date, datetime
from typing import Any

from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse
from sqlalchemy import case, func, select

from app import grille
from app.accounts import temps
from app.accounts.models import (
    AuthSession,
    Device,
    LessonUsage,
    Payment,
    Student,
    aware,
    now,
)
from app.config import Settings, get_settings
from app.db import flush_ledgers
from app.routes.comptes import Db, Who, need
from app.routes.temps import admins

router = APIRouter(tags=["admin"])

WINDOWS = ("jour", "mois", "total")


def paris_month_start(moment: datetime) -> datetime:
    """The first day of the Paris month of `moment`, 0 h Paris, in UTC."""
    day = temps.paris_day(moment)
    first = datetime.combine(date(day.year, day.month, 1), datetime.min.time(), UTC)
    return first - temps.paris_offset(first)


def _windows(at: datetime | None, starts: dict[str, datetime]) -> list[str]:
    """The windows (jour, mois, total) a moment falls in."""
    if at is None:
        return ["total"]
    at = aware(at)
    return [w for w in WINDOWS if w == "total" or at >= starts[w]]


def _zero() -> dict[str, float]:
    return dict.fromkeys(WINDOWS, 0.0)


def _round(values: dict[str, float], digits: int = 2) -> dict[str, float]:
    return {k: round(v, digits) for k, v in values.items()}


def fees_eur(cents: int, settings: Settings) -> float:
    """The Stripe fee of one payment (an estimate: a European card)."""
    if cents <= 0:
        return 0.0
    share = cents / 100 * settings.admin_stripe_pourcent / 100
    return share + settings.admin_stripe_fixe_cents / 100


def margin_eur(revenue: float, fees: float, cost_usd: float, settings: Settings) -> float:
    contributions = max(0.0, revenue) * settings.admin_cotisations
    return revenue - fees - contributions - cost_usd * settings.admin_eur_par_usd


async def _costs(db: Db, starts: dict[str, datetime]) -> tuple[dict[str, dict], dict]:
    """The cost (US dollars) of each lesson per window, and of everything per window."""
    from app.generation.journal import LlmCall
    from app.voice.journal import TtsCall

    per: dict[str, dict[str, float]] = defaultdict(_zero)
    total = _zero()
    for table in (LlmCall, TtsCall):
        rows = await db.execute(
            select(
                table.lesson,
                func.sum(table.cost_usd),
                func.sum(case((table.created_at >= starts["mois"], table.cost_usd), else_=0.0)),
                func.sum(case((table.created_at >= starts["jour"], table.cost_usd), else_=0.0)),
            ).group_by(table.lesson)
        )
        for lesson, all_, month, day in rows.all():
            values = {"total": float(all_ or 0), "mois": float(month or 0), "jour": float(day or 0)}
            for w, v in values.items():
                per[lesson or ""][w] += v
                total[w] += v
    return per, total


async def _last_visits(db: Db) -> dict[str, datetime]:
    seen: dict[str, datetime] = {}
    for column, owner in (
        (AuthSession.last_seen_at, AuthSession.student_id),
        (Device.last_seen_at, Device.student_id),
    ):
        rows = await db.execute(
            select(owner, func.max(column)).where(owner.is_not(None)).group_by(owner)
        )
        for sid, at in rows.all():
            if at is not None and (sid not in seen or aware(at) > seen[sid]):
                seen[sid] = aware(at)
    return seen


def _iso(value: datetime | None) -> str | None:
    return aware(value).isoformat() if value is not None else None


@router.get("/admin/tableau")
async def admin_board(db: Db, who: Who) -> JSONResponse:
    student = need(who)
    settings = get_settings()
    if student.email.lower() not in admins(settings):
        raise HTTPException(403, "Accès réservé.")
    await flush_ledgers()  # the cost records that wait (the database was away) first
    moment = now()
    starts = {"jour": temps.paris_midnight(moment), "mois": paris_month_start(moment)}
    cost_of, cost_all = await _costs(db, starts)
    names = {k: grille.full_name(k, settings.grille) for k in grille.ORDER}

    # the lessons: their minutes counted and their cost, per student
    minutes_all = _zero()
    lessons_of: dict[str | None, list[LessonUsage]] = defaultdict(list)
    known_cost = _zero()
    for lesson in (await db.scalars(select(LessonUsage))).all():
        lessons_of[lesson.student_id].append(lesson)
        for w in _windows(lesson.started_at, starts):
            minutes_all[w] += lesson.debited or 0.0
        for w in WINDOWS:
            known_cost[w] += cost_of.get(lesson.id, _zero())[w]

    # the money
    revenue = {"recettes": _zero(), "remboursements": _zero(), "net": _zero()}
    per_plan: dict[str, dict[str, float]] = defaultdict(_zero)
    paid_of: dict[str | None, float] = defaultdict(float)
    fees_of: dict[str | None, float] = defaultdict(float)
    fees_all = 0.0
    payments_count = 0
    for pay in (await db.scalars(select(Payment))).all():
        euros = pay.amount_cents / 100
        kind = "recettes" if pay.amount_cents > 0 else "remboursements"
        for w in _windows(pay.created_at, starts):
            revenue[kind][w] += abs(euros)
            revenue["net"][w] += euros
            per_plan[pay.plan][w] += euros
        paid_of[pay.student_id] += euros
        fee = fees_eur(pay.amount_cents, settings)
        fees_of[pay.student_id] += fee
        fees_all += fee
        payments_count += pay.amount_cents > 0

    # the students
    visits = await _last_visits(db)
    rows: list[dict[str, Any]] = []
    subscribers: dict[str, int] = defaultdict(int)
    for s in (await db.scalars(select(Student).order_by(Student.created_at))).all():
        active = temps.plan_active(s, moment)
        if active and s.plan:
            subscribers[s.plan] += 1
        cost = _zero()
        used = _zero()
        lessons = lessons_of.get(s.id, [])
        for lesson in lessons:
            for w in WINDOWS:
                cost[w] += cost_of.get(lesson.id, _zero())[w]
            for w in _windows(lesson.started_at, starts):
                used[w] += lesson.debited or 0.0
        paid = paid_of.get(s.id, 0.0)
        visit = max(
            [aware(s.last_login_at)] + ([visits[s.id]] if s.id in visits else []),
            default=None,
        )
        planned = bool(
            active
            and s.plan in grille.SUBSCRIPTIONS
            and (s.cancel_at_period_end or not s.stripe_subscription_id)
        )
        rows.append(
            {
                "id": s.id,
                "email": s.email,
                "prenom": s.display_name or "",
                "inscrit": _iso(s.created_at),
                "visite": _iso(visit),
                "offre": s.plan if active else "gratuit",
                "offre_nom": names.get(s.plan or "", "Gratuit") if active else "Gratuit",
                "fin": _iso(s.plan_ends_at) if active else None,
                "resiliation": planned,
                "lecons": len(lessons),
                "minutes_mois": round(used["mois"], 1),
                "minutes_total": round(used["total"], 1),
                "minutes_restantes": round(temps.balance(s, settings, moment).minutes, 1),
                "cout_usd": _round(cost, 4),
                "ca_eur": round(paid, 2),
                "marge_eur": round(
                    margin_eur(paid, fees_of.get(s.id, 0.0), cost["total"], settings), 2
                ),
            }
        )

    per_minute = {
        w: round(cost_all[w] / minutes_all[w], 4) if minutes_all[w] > 0 else None for w in WINDOWS
    }
    return JSONResponse(
        {
            "jour": temps.paris_day(moment).isoformat(),
            "eleves": rows,
            "abonnes": {"total": sum(subscribers.values()), "par_offre": dict(subscribers)},
            "chiffre_affaires": {
                "recettes": _round(revenue["recettes"]),
                "remboursements": _round(revenue["remboursements"]),
                "net": _round(revenue["net"]),
                "par_offre": {
                    plan: {"nom": names.get(plan, plan), **_round(v)}
                    for plan, v in sorted(per_plan.items())
                },
                "paiements": payments_count,
                "frais_stripe_eur": round(fees_all, 2),
            },
            "cout": {
                "usd": _round(cost_all, 4),
                "hors_lecons_usd": _round({w: cost_all[w] - known_cost[w] for w in WINDOWS}, 4),
                "minutes": _round(minutes_all, 1),
                "par_minute_usd": per_minute,
                "plafond_jour_usd": settings.plafond_jour_usd,
            },
            "marge_eur": round(
                margin_eur(revenue["net"]["total"], fees_all, cost_all["total"], settings), 2
            ),
            "reglages": {
                "eur_par_usd": settings.admin_eur_par_usd,
                "cotisations": settings.admin_cotisations,
                "stripe_pourcent": settings.admin_stripe_pourcent,
                "stripe_fixe_cents": settings.admin_stripe_fixe_cents,
            },
        },
        headers={"Cache-Control": "no-store"},
    )
