"""BETA1: the remarks of the beta (the « Remarque » button of the lesson).

No e-mail per remark: one recap a day to ADMIN_EMAILS, sent by the daily task of the API
(`inactifs.start`), only when remarks came since the last recap, and never twice the same day
(Paris time): `beta_remarks.digested_at` marks the remarks a recap carried.

The text of a remark is a datum: escaped in the e-mail, never sent to a model.
"""

import html
import logging
from datetime import UTC, datetime, time
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.accounts.models import BetaRemark, Student, aware, now
from app.config import Settings
from app.providers.email import EmailMessage, LimitedEmail
from app.providers.errors import ProviderError

log = logging.getLogger(__name__)

PARIS = ZoneInfo("Europe/Paris")
RECAP_MAX = 200  # remarks written in one e-mail (the others: on /admin)


def moment_label(seconds: float | None) -> str:
    """« 3 min 05 s » (empty when unknown)."""
    if seconds is None or seconds < 0:
        return ""
    s = int(round(seconds))
    return f"{s // 60} min {s % 60:02d} s" if s >= 60 else f"{s} s"


def where(r: BetaRemark) -> str:
    """Where a remark was written, in words: board, lesson, step, beat, moment."""
    beat = f"temps {r.beat + 1}" if r.beat is not None and r.part in ("", "beat") else r.part
    return " · ".join(
        x
        for x in (
            f"« {r.board} »" if r.board else "",
            f"leçon {r.lesson}" if r.lesson else "",
            f"étape {r.step}" if r.step else "",
            beat,
            f"à {moment_label(r.at_s)}" if r.at_s is not None else "",
            r.tutor,
            r.mode,
        )
        if x
    )


def _day_start(moment: datetime) -> datetime:
    """Midnight (Paris) of the day of `moment`, in UTC (SQLite compares the stored text)."""
    local = aware(moment).astimezone(PARIS)
    return datetime.combine(local.date(), time(0), PARIS).astimezone(UTC)


def recap_message(
    rows: list[tuple[BetaRemark, str | None]], to: str, day: datetime, public_url: str
) -> EmailMessage:
    """The recap to one admin: every remark escaped (a datum, never markup)."""
    n = len(rows)
    day = day.astimezone(PARIS)
    label = f"{day:%d/%m/%Y}"
    link = public_url.rstrip("/") + "/admin"
    lines, items = [], []
    for r, email in rows[:RECAP_MAX]:
        written = aware(r.created_at).astimezone(PARIS).strftime("%d/%m %H:%M")
        who = email or "compte effacé"
        lines.append(f"- {written} · {who} · {where(r) or 'sans leçon'}\n  {r.text}")
        body = "<br>".join(html.escape(x) for x in r.text.splitlines())
        items.append(
            f"<li><p><b>{html.escape(written)}</b> · {html.escape(who)} · "
            f"{html.escape(where(r) or 'sans leçon')}</p><blockquote>{body}</blockquote></li>"
        )
    more = f"\n… et {n - RECAP_MAX} de plus." if n > RECAP_MAX else ""
    text = (
        f"{n} remarque(s) de la bêta depuis le dernier récapitulatif.\n\n"
        + "\n\n".join(lines)
        + more
        + f"\n\nToutes les remarques : {link}"
    )
    page = (
        f"<p>{n} remarque(s) de la bêta depuis le dernier récapitulatif.</p>"
        f"<ul>{''.join(items)}</ul>"
        + (f"<p>… et {n - RECAP_MAX} de plus.</p>" if n > RECAP_MAX else "")
        + f'<p><a href="{html.escape(link)}">Toutes les remarques</a></p>'
    )
    return EmailMessage(
        to=to,
        subject=f"[Griboard] Remarques de la bêta : {n} le {label}",
        text=text,
        html=page,
        idempotency_key=f"beta-remarques-{day:%Y%m%d}-{to}",
    )


def _admins(settings: Settings) -> list[str]:
    return sorted({x.strip().lower() for x in settings.admin_emails.split(",") if x.strip()})


async def digest(
    db: AsyncSession, sender: LimitedEmail, settings: Settings, moment: datetime | None = None
) -> int:
    """Sends the recap of the remarks not yet sent (one e-mail per admin), at most once a day;
    returns the number of remarks it carried (0: nothing sent)."""
    moment = moment or now()
    to = _admins(settings)
    if not to:
        return 0
    start = _day_start(moment)
    done_today = await db.scalar(
        select(BetaRemark.id).where(BetaRemark.digested_at >= start).limit(1)
    )
    if done_today is not None:
        return 0
    rows = [
        (r, email)
        for r, email in (
            await db.execute(
                select(BetaRemark, Student.email)
                .join(Student, Student.id == BetaRemark.student_id, isouter=True)
                .where(BetaRemark.digested_at.is_(None))
                .order_by(BetaRemark.created_at, BetaRemark.id)
            )
        ).all()
    ]
    if not rows:
        return 0
    sent = 0
    for address in to:
        try:
            await sender.send(recap_message(rows, address, start, settings.public_url))
            sent += 1
        except ProviderError as exc:  # the remarks stay on /admin; next day again
            log.warning("beta recap not sent: %s", type(exc).__name__)
    if not sent:
        return 0
    for r, _ in rows:
        r.digested_at = moment
    await db.commit()
    log.info("beta recap: %s remark(s) sent to %s admin(s)", len(rows), sent)
    return len(rows)
