"""A1: when the students' e-mails go, and only once each.

- `welcome`: at the creation of an account (Google or a link by e-mail); `welcome_sent_at`
  marks it, so a second call never sends it again;
- `after_stripe`: after a Stripe event handled for the first time (`paiement.handle`: a
  replayed event never comes here): a subscription or a pass paid, a cancellation planned,
  the subscription really over;
- `minutes_checked`: after a debit, the balance under LOW_MINUTES for the first time
  (`low_warned_at`; None again once the balance went back over it); never to an admin.
Every send goes through `envoi` (the e-mail adapter and its limiter); a failure is logged and
never breaks the request.
"""

import logging
from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.accounts.models import Student, aware, now
from app.config import Settings, get_settings
from app.emails import eleves, envoi

log = logging.getLogger(__name__)

PAID = ("abonne", "pass", "pass_ajoute")


async def welcome(db: AsyncSession, student: Student, settings: Settings | None = None) -> bool:
    """Once per account: marked (and committed) before the send, sent in the background."""
    settings = settings or get_settings()
    if student.welcome_sent_at is not None:
        return False
    student.welcome_sent_at = now()
    await db.commit()
    offered = student.offered_min or 0.0
    envoi.later(
        eleves.welcome(
            student.email, student.display_name, offered, settings.public_url, student.id
        ),
        "bienvenue",
    )
    return True


async def after_stripe(
    student: Student | None, outcome: str, event_id: str, settings: Settings | None = None
) -> str:
    """The e-mail of a Stripe event handled now (its outcome), or "" when none goes."""
    if student is None or not student.email:
        return ""
    settings = settings or get_settings()
    url = settings.public_url
    if outcome in PAID:
        from app import grille
        from app.accounts import temps

        plan = "pass" if outcome == "pass_ajoute" else (student.plan or "")
        offer = grille.full_name(plan, settings.grille)
        if outcome == "pass_ajoute":
            minutes = grille.minutes("pass", settings.grille)
        else:
            minutes = temps.plan_minutes(student)
        ends = aware(student.plan_ends_at) if student.plan_ends_at else None
        subscription = plan != "pass" and not student.cancel_at_period_end
        message = eleves.payment_confirmed(
            student.email,
            student.display_name,
            offer,
            minutes,
            ends if subscription and outcome == "abonne" else None,
            ends if plan == "pass" and outcome == "pass" else None,
            url,
            event_id,
        )
        kind = "paiement"
    elif outcome == "resiliation_prevue":
        ends = aware(student.plan_ends_at) if student.plan_ends_at else None
        message = eleves.cancel_planned(student.email, student.display_name, ends, url, event_id)
        kind = "resiliation"
    elif outcome == "resilie":
        message = eleves.subscription_ended(student.email, student.display_name, url, event_id)
        kind = "fin d'abonnement"
    else:
        return ""
    await envoi.send(message, kind)
    return kind


def minutes_checked(
    student: Student, before: float, after: float, moment: datetime, settings: Settings
) -> bool:
    """After a debit (`temps.debit`): the balance went from `before` to `after` minutes. The
    warning goes once when it goes under LOW_MINUTES; it goes again only after the balance went
    back over it. Never to an admin. In the background (the debit cannot wait)."""
    from app.accounts import temps

    if before >= eleves.LOW_MINUTES:
        student.low_warned_at = None  # the balance went back up since the last warning
    if after >= eleves.LOW_MINUTES or student.low_warned_at is not None:
        return False
    if not student.email or temps.is_admin(student, settings):
        return False
    student.low_warned_at = moment
    envoi.later(
        eleves.minutes_low(
            student.email, student.display_name, after, settings.public_url, student.id, moment
        ),
        "minutes bientôt épuisées",
    )
    return True
