"""B0h (DECISIONS 10/12 01 h, « page /admin complète »): GET /admin/tableau, read only, for the
e-mails of ADMIN_EMAILS only. No data of a student is served anywhere else.

- the students: e-mail, first name, sign-up, last visit, offer and end of its period,
  cancellation planned, minutes used (month, total) and left, cost (day, month, total), revenue
  and margin;
- the revenue (day, month, total, per offer; the refunds), the active subscribers;
- the total cost (models and voices, outside lessons included) and the cost per minute counted
  (the minutes taken from the balances, `lesson_usage.debited`);
- P1, the costs followed (`suivi`, today and the last 7 days): tokens per model role, share of
  the steps escalated to the bigger model (warning above 12 %), share of the sentences of voice
  served by the cache, average cost of a minute of lesson, fields outside the contract; all read
  from the existing journals (`llm_calls`, `tts_calls`, `lesson_usage`), no table of its own.
Days and months are those of Europe/Paris. The margin (euros) = revenue net of the refunds −
Stripe fees − social contributions − cost (ADMIN_* settings, app/config.py).
"""

import logging
from collections import defaultdict
from datetime import UTC, date, datetime, timedelta
from typing import Any

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from sqlalchemy import case, func, select

from app import grille
from app.accounts import temps
from app.accounts.models import (
    AuthSession,
    Device,
    LessonUsage,
    Payment,
    StartDelay,
    Student,
    aware,
    now,
)
from app.config import Settings, get_settings
from app.db import flush_ledgers
from app.providers.tts import credit_alerts
from app.routes.comptes import Db, Who, check_csrf, need
from app.routes.temps import admins

log = logging.getLogger(__name__)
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


def escalation_alert(settings: Settings | None = None) -> float:
    """P1/D4: the share of the steps escalated above which the admin page warns."""
    return (settings or get_settings()).alerte_escalade_pourcent / 100


FOLLOW = ("jour", "semaine")  # today (Paris) and the last 7 days, today included
STEP_ROLES = ("scenario", "escalade")


def _share(part: int, whole: int) -> float | None:
    return round(part / whole, 4) if whole else None


async def _follow(db: Db, moment: datetime) -> dict[str, dict]:
    """P1: the costs followed, per window (see the module docstring)."""
    alert = escalation_alert()
    from app.generation.journal import NOTE_PREFIX, LlmCall
    from app.voice.journal import TtsCall

    today = temps.paris_midnight(moment)
    starts = {"jour": today, "semaine": temps.paris_midnight(today - timedelta(days=6, hours=-12))}
    first = starts["semaine"]
    out: dict[str, dict] = {}
    tokens: dict[str, dict[str, dict[str, float]]] = {w: {} for w in FOLLOW}
    steps: dict[str, set[tuple[str, str]]] = {w: set() for w in FOLLOW}
    escalated: dict[str, set[tuple[str, str]]] = {w: set() for w in FOLLOW}
    notes = dict.fromkeys(FOLLOW, 0)
    stt_s = dict.fromkeys(FOLLOW, 0.0)
    rows = await db.execute(
        select(
            LlmCall.role,
            LlmCall.lesson,
            LlmCall.step,
            LlmCall.input_tokens,
            LlmCall.cache_read_tokens,
            LlmCall.cache_write_tokens,
            LlmCall.output_tokens,
            LlmCall.cost_usd,
            LlmCall.error_messages,
            LlmCall.created_at,
            LlmCall.attempt,
            LlmCall.outcome,
            LlmCall.total_s,
        )
        .where(LlmCall.created_at >= first)
        .order_by(LlmCall.created_at, LlmCall.id)
    )
    # R26: the exact time lost by each start refused (`start_delays`): when, how long
    delays = [
        (aware(at), float(lost or 0.0))
        for at, lost in (
            await db.execute(
                select(StartDelay.created_at, StartDelay.lost_s).where(
                    StartDelay.created_at >= first
                )
            )
        ).all()
    ]
    starts_of: dict[str, dict] = {}  # F2: the start of each lesson, from its calls
    for (
        role,
        lesson,
        step,
        inp,
        read,
        write,
        outp,
        usd,
        messages,
        at,
        attempt,
        outcome,
        total_s,
    ) in rows.all():
        _start_call(starts_of, lesson, step, attempt or "", outcome or "", at)
        for w in (x for x in FOLLOW if aware(at) >= starts[x]):
            row = tokens[w].setdefault(
                role or "?", {"entree": 0, "cache": 0, "sortie": 0, "total": 0, "cout_usd": 0.0}
            )
            row["entree"] += inp or 0
            row["cache"] += (read or 0) + (write or 0)
            row["sortie"] += outp or 0
            row["total"] += (inp or 0) + (read or 0) + (write or 0) + (outp or 0)
            row["cout_usd"] += usd or 0.0
            if role == "stt":  # STT1: the seconds of audio sent to the recognition
                stt_s[w] += total_s or 0.0
            if role in STEP_ROLES and step:
                steps[w].add((lesson, step))
                if role == "escalade":
                    escalated[w].add((lesson, step))
            notes[w] += sum(1 for m in messages or [] if str(m).startswith(NOTE_PREFIX))
    voice = {w: {"phrases": 0, "cache": 0} for w in FOLLOW}
    rows = await db.execute(
        select(TtsCall.outcome, TtsCall.created_at).where(
            TtsCall.created_at >= first, TtsCall.lesson != ""
        )
    )
    for outcome, at in rows.all():
        for w in (x for x in FOLLOW if aware(at) >= starts[x]):
            voice[w]["phrases"] += 1
            voice[w]["cache"] += outcome == "cache"
    # the cost of a minute of lesson: the lessons started in the window, all their calls
    lessons = (
        await db.execute(
            select(LessonUsage.id, LessonUsage.minutes, LessonUsage.started_at).where(
                LessonUsage.started_at >= first
            )
        )
    ).all()
    cost_of: dict[str, float] = defaultdict(float)
    ids = [lid for lid, _, _ in lessons]
    for table in (LlmCall, TtsCall):
        for i in range(0, len(ids), 500):
            found = await db.execute(
                select(table.lesson, func.sum(table.cost_usd))
                .where(table.lesson.in_(ids[i : i + 500]))
                .group_by(table.lesson)
            )
            for lid, usd in found.all():
                cost_of[lid] += float(usd or 0)
    for w in FOLLOW:
        mine = [(lid, m or 0.0) for lid, m, at in lessons if aware(at) >= starts[w]]
        minutes = sum(m for _, m in mine)
        spent = sum(cost_of.get(lid, 0.0) for lid, _ in mine)
        share = _share(len(escalated[w]), len(steps[w]))
        out[w] = {
            "depuis": starts[w].isoformat(),
            "jetons_par_role": {
                r: {k: round(v, 6) if k == "cout_usd" else int(v) for k, v in row.items()}
                for r, row in sorted(tokens[w].items())
            },
            "etapes": len(steps[w]),
            "etapes_escaladees": len(escalated[w]),
            "part_escalade": share,
            "alerte_escalade": share is not None and share > alert,
            "phrases_voix": voice[w]["phrases"],
            "phrases_cache": voice[w]["cache"],
            "part_cache_voix": _share(voice[w]["cache"], voice[w]["phrases"]),
            "lecons": len(mine),
            "minutes_lecon": round(minutes, 1),
            "cout_lecons_usd": round(spent, 4),
            "cout_minute_usd": round(spent / minutes, 4) if minutes > 0 else None,
            "hors_contrat": notes[w],
            "stt_minutes_envoyees": round(stt_s[w] / 60, 2),  # STT1
            **_start_counts(starts_of, starts[w], delays),  # F2, R26
        }
    return out


def _start_call(
    starts_of: dict[str, dict],
    lesson: str,
    step: str,
    attempt: str,
    outcome: str,
    at: datetime,
) -> None:
    """F2: one call of the journal added to the start of its lesson: the first call `debut`
    (its moment, step 1's id) and the answers refused by the code (R26: the time lost is no
    longer estimated from the calls: `start_delays`)."""
    from app.generation.fil import start_refused

    if attempt.split(":")[0] != "debut":
        return
    entry = starts_of.setdefault(lesson or "", {"at": aware(at), "step": "", "refus": 0})
    entry["at"] = min(entry["at"], aware(at))
    if attempt == "debut" and step:
        entry["step"] = step
    entry["refus"] += start_refused(attempt, outcome)


def _start_counts(
    starts_of: dict[str, dict], since: datetime, delays: list[tuple[datetime, float]]
) -> dict:
    """F2: the starts of a window and the starts refused (an answer of the start refused by the
    code), from the journal of the calls. R26: the time lost is the exact one kept for each
    start refused (`start_delays`, `temps_perdu_mesures` of them; the older starts refused,
    before migration 0021, have none), no longer an estimate from the calls."""
    mine = [e for e in starts_of.values() if e["at"] >= since]
    refused = [e for e in mine if e["refus"]]
    measured = [lost for at, lost in delays if at >= since]
    lost = sum(measured)
    return {
        "departs": len(mine),
        "departs_refuses": len(refused),
        "part_departs_refuses": _share(len(refused), len(mine)),
        "temps_perdu_departs_s": round(lost, 1),
        "temps_perdu_par_refus_s": round(lost / len(measured), 1) if measured else None,
        "temps_perdu_mesures": len(measured),
    }


def _iso(value: datetime | None) -> str | None:
    return aware(value).isoformat() if value is not None else None


MIGRATION_HINT = (
    "La base n'est pas à jour (une table ou une colonne manque : {what}). "
    "Applique les migrations : cd api; uv run alembic upgrade head, puis recharge /admin."
)


def missing_schema(err: Exception) -> str | None:
    """R32: what is missing when a query fails because a migration was not applied (a table or
    a column unknown to the database: SQLite and Postgres), else None."""
    text = str(getattr(err, "orig", None) or err)
    for mark in (
        "no such table",
        "no such column",
        "does not exist",
        "UndefinedTable",
        "UndefinedColumn",
    ):
        if mark.lower() in text.lower():
            return text.splitlines()[0][:160]
    return None


@router.get("/admin/tableau")
async def admin_board(db: Db, who: Who) -> JSONResponse:
    student = need(who)
    settings = get_settings()
    if student.email.lower() not in admins(settings):
        raise HTTPException(403, "Accès réservé.")
    from sqlalchemy.exc import DBAPIError

    try:
        return await _admin_board(db, settings)
    except DBAPIError as err:
        # R32 (trial of 12/12: a 500 when migration 0021 was not applied): a clear message
        what = missing_schema(err)
        if what is None:
            raise
        log.warning("admin: database not up to date: %s", what)
        return JSONResponse(
            {"detail": MIGRATION_HINT.format(what=what), "code": "migration"}, status_code=503
        )


async def _admin_board(db: Db, settings: Settings) -> JSONResponse:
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
    admin_cost = _zero()  # A1: the cost of the admins' lessons (counted in the total too)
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
        admin = temps.is_admin(s, settings)
        if admin:
            for w in WINDOWS:
                admin_cost[w] += cost[w]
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
                "admin": admin,  # A1: minutes not limited, cost counted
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
                "admin_usd": _round(admin_cost, 4),
                "minutes": _round(minutes_all, 1),
                "par_minute_usd": per_minute,
                "plafond_jour_usd": settings.plafond_jour_usd,
            },
            "marge_eur": round(
                margin_eur(revenue["net"]["total"], fees_all, cost_all["total"], settings), 2
            ),
            "suivi": {**await _follow(db, moment), "seuil_escalade": escalation_alert(settings)},
            # R22: a voice provider out of credit, while its pause runs (empty: all is well)
            "credit_epuise": credit_alerts(),
            "reglages": {
                "eur_par_usd": settings.admin_eur_par_usd,
                "cotisations": settings.admin_cotisations,
                "stripe_pourcent": settings.admin_stripe_pourcent,
                "stripe_fixe_cents": settings.admin_stripe_fixe_cents,
            },
        },
        headers={"Cache-Control": "no-store"},
    )


# --- SEC2: the accounts created twice before the normalized address --------------------------


@router.get("/admin/doublons")
async def admin_duplicates(db: Db, who: Who) -> JSONResponse:
    """SEC2: the accounts of one real address (`service.email_key`), created before SEC2; the
    oldest first. Never merged by the code: listed so that the admin decides."""
    from app.accounts import service

    student = need(who)
    if student.email.lower() not in admins(get_settings()):
        raise HTTPException(403, "Accès réservé.")
    groups = await service.duplicates(db)
    out = [
        {
            "adresse": service.email_key(group[0].email),
            "comptes": [
                {
                    "email": s.email,
                    "cree": s.created_at.isoformat() if s.created_at else None,
                    "derniere_connexion": s.last_login_at.isoformat() if s.last_login_at else None,
                    "offre": s.plan or "",
                    "cle": s.email_key is not None,
                }
                for s in group
            ],
        }
        for group in groups
    ]
    return JSONResponse({"doublons": out})


class GiveBack(BaseModel):
    email: str = Field(min_length=3, max_length=320)
    minutes: float = Field(gt=0, le=600)


@router.post("/admin/minutes")
async def admin_give_minutes(request: Request, db: Db, who: Who, body: GiveBack) -> JSONResponse:
    """Gives minutes back to an account (lessons lost to an error of ours, 16/12): added to its
    current balance (`temps._credit`). Logged; the admin only."""
    check_csrf(request, who)
    student = need(who)
    if student.email.lower() not in admins(get_settings()):
        raise HTTPException(403, "Accès réservé.")
    found = (
        await db.execute(select(Student).where(func.lower(Student.email) == body.email.lower()))
    ).scalar_one_or_none()
    if found is None:
        raise HTTPException(404, "Compte inconnu.")
    moment = now()
    temps._credit(found, body.minutes, moment)
    await db.commit()
    left = temps.balance(found, get_settings(), moment).minutes
    log.info("admin: %.1f min given back to an account", body.minutes)
    return JSONResponse({"rendu": body.minutes, "minutes": round(left, 1)})
