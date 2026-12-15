"""B0g (DECISIONS 09/12 23 h 35): inactive accounts are erased after 3 years, with an e-mail one
month before. A daily task of the API (`start`, from the lifespan of main.py), and the same
function for a test or a manual run (`sweep`).

Inactive: no sign-in and no visit of a session (`auth_sessions.last_seen_at`, written every
10 min of use) for INACTIFS_JOURS days. A running paid offer is never inactive. Signing in again
cancels the warning (`service.sign_in`). The erasure is the one of « Effacer mon compte ».
"""

import asyncio
import logging
from collections.abc import Awaitable, Callable
from datetime import datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.accounts import service, temps
from app.accounts.models import AuthSession, Student, aware, now
from app.config import Settings
from app.providers.email import EmailMessage, LimitedEmail
from app.providers.errors import ProviderError

log = logging.getLogger(__name__)

FIRST_RUN_S = 120.0  # after a start (never during the tests, which stop sooner)
EVERY_S = 24 * 3600.0


def warning_message(student: Student, erase_on: datetime, public_url: str) -> EmailMessage:
    day = aware(erase_on).strftime("%d/%m/%Y")
    link = public_url.rstrip("/") + "/connexion"
    hello = f"Bonjour {student.display_name}," if student.display_name else "Bonjour,"
    text = (
        f"{hello}\n\n"
        "Tu ne t'es pas connecté à Griboard depuis bientôt 3 ans. Comme le dit notre politique "
        f"de confidentialité, ton compte et ses données (tableaux, réglages) seront effacés le "
        f"{day}.\n\n"
        f"Pour les garder, il suffit de te connecter avant cette date : {link}\n\n"
        "Si tu ne veux plus de ton compte, tu n'as rien à faire.\n\n"
        "Gribou, de Griboard"
    )
    html = (
        f"<p>{hello}</p><p>Tu ne t'es pas connecté à Griboard depuis bientôt 3 ans. Comme le "
        "dit notre politique de confidentialité, ton compte et ses données (tableaux, réglages) "
        f"seront effacés le {day}.</p>"
        f'<p>Pour les garder, il suffit de <a href="{link}">te connecter</a> avant cette '
        "date.</p><p>Si tu ne veux plus de ton compte, tu n'as rien à faire.</p>"
        "<p>Gribou, de Griboard</p>"
    )
    return EmailMessage(
        to=student.email,
        subject="Ton compte Griboard sera bientôt effacé",
        text=text,
        html=html,
        idempotency_key=f"inactif-{student.id}-{aware(erase_on):%Y%m%d}",
    )


async def _last_seen(db: AsyncSession, student: Student) -> datetime:
    seen = await db.scalar(
        select(func.max(AuthSession.last_seen_at)).where(AuthSession.student_id == student.id)
    )
    last = aware(student.last_login_at)
    return max(last, aware(seen)) if seen else last


async def sweep(
    db: AsyncSession, sender: LimitedEmail, settings: Settings, moment: datetime | None = None
) -> dict[str, int]:
    """Warns the accounts inactive for (INACTIFS_JOURS - INACTIFS_PREAVIS_JOURS) days, erases
    those inactive for INACTIFS_JOURS days and warned at least INACTIFS_PREAVIS_JOURS ago."""
    moment = moment or now()
    out = {"avertis": 0, "effaces": 0}
    if settings.inactifs_jours <= 0:
        return out
    notice = timedelta(days=max(0, settings.inactifs_preavis_jours))
    erase_before = moment - timedelta(days=settings.inactifs_jours)
    warn_before = erase_before + notice
    recent = select(AuthSession.student_id).where(AuthSession.last_seen_at >= warn_before)
    found = (
        await db.scalars(
            select(Student).where(Student.last_login_at < warn_before, Student.id.not_in(recent))
        )
    ).all()
    for student in found:
        if temps.plan_active(student, moment):
            continue
        last = await _last_seen(db, student)
        if last >= warn_before:
            continue
        warned = student.inactive_warned_at
        if warned is None:
            erase_on = max(last + timedelta(days=settings.inactifs_jours), moment + notice)
            try:
                await sender.send(warning_message(student, erase_on, settings.public_url))
            except ProviderError:
                log.warning("inactive account: the warning could not be sent (next run)")
                continue
            student.inactive_warned_at = moment
            await db.commit()
            out["avertis"] += 1
        elif last < erase_before and aware(warned) <= moment - notice:
            await service.erase(db, student)
            await db.commit()
            out["effaces"] += 1
    if out["avertis"] or out["effaces"]:
        log.info("inactive accounts: %(avertis)s warned, %(effaces)s erased", out)
    return out


Runner = Callable[[], Awaitable[object]]


async def _loop(run: Runner, first: float, every: float) -> None:
    await asyncio.sleep(first)
    while True:
        try:
            await run()
        except Exception:  # noqa: BLE001 — a failed run never stops the API; next day again
            log.exception("inactive accounts: the daily run failed")
        await asyncio.sleep(every)


def start(settings: Settings) -> asyncio.Task | None:
    """The daily task (None without a database). V1: it also purges the courses kept past
    their 30 days (`entree.kept.purge`), even when the inactive accounts are off."""
    if not settings.database_url:
        return None

    async def run() -> None:
        from app.accounts import remarques
        from app.db import get_sessionmaker
        from app.entree import espace, kept
        from app.generation import durable
        from app.routes.comptes import email_sender

        async with get_sessionmaker()() as db:
            await kept.purge(db)
            await espace.purge(db)  # B3: the courses unused for 30 days
            await durable.purge(db)  # R20: lesson states idle for 24 h (also by the writes)
            await sweep(db, email_sender(), settings)
            await remarques.digest(db, email_sender(), settings)  # BETA1: once a day

    return asyncio.create_task(_loop(run, FIRST_RUN_S, EVERY_S))
