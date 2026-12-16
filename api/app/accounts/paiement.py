"""B0c: payment. What a Stripe event changes on the account (the `plan` read by temps.py).

The rules (session B0c):
- a paid subscription (`invoice.paid`) gives its plan up to the end of the period paid, with the
  minutes of its product per month (T1: Essentiel 120, Plus 360, Intensif 800); a new period
  paid (creation, renewal) starts a new month of minutes;
- the pass (`checkout.session.completed`, single payment) gives 280 minutes for 7 days (the
  `minutes` and `days` of its product);
- a failed payment or a cancellation changes nothing at once: the account goes back to the free
  offer at the end of the period paid (`plan_ends_at` only grows when a payment is received);
- B0f (DECISIONS 09/12 22 h 40): a refund, partial or full, ends the offer (the subscription is
  canceled at Stripe at once, no more minutes); the refund of an older payment (a previous month,
  an older pass) leaves the current period alone;
- B0f (review B0, I2): one subscription per account. A Checkout is refused while a subscription
  of the customer may still charge, and the Checkouts left open are closed first; a second one
  received all the same (`invoice.paid`) is canceled and refunded at once, and logged as an
  error; a pass paid during a plan adds its minutes, never replaces it;
- B0f: a subscription keeps its plan DELAI_GRACE_H after its period while it is renewed
  (`temps.grace`), not after a failed payment (`payment_failed_at`).
- B0h: each payment and refund is written in `payments` (the revenue of /admin); the portal's
  « cancel at the end of the period » (`customer.subscription.updated`) is kept on the account
  (`cancel_at_period_end`), and so is its reactivation.
Each event is handled once (`stripe_events`, its id): a replayed event does nothing (A1: its
e-mail to the student, `emails.avis.after_stripe`, goes once too). The
account is found by its Stripe customer, else by the `student_id` put in the metadata of the
Checkout; an event of another application of the same Stripe account is ignored.
"""

import logging
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app import grille
from app.accounts import temps
from app.accounts.models import Payment, StripeEvent, Student, aware, now
from app.providers.payments import (
    LIVE,
    LOOKUP_KEYS,
    LimitedPayments,
    PaymentRefused,
    Price,
    payment_intent_of,
)

log = logging.getLogger(__name__)

SUBSCRIPTIONS = grille.SUBSCRIPTIONS  # T1: essentiel_mensuel … intensif_annuel
NEW_PERIOD = ("subscription_create", "subscription_cycle")


class CannotBuy(ValueError):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


def _ts(value: Any) -> datetime | None:
    try:
        return datetime.fromtimestamp(int(value), UTC)
    except (TypeError, ValueError, OverflowError, OSError):
        return None


def _id(value: Any) -> str | None:
    """An id, whether Stripe sent it alone or the object expanded."""
    if isinstance(value, dict):
        value = value.get("id")
    return value if isinstance(value, str) and value else None


def _meta(obj: dict[str, Any]) -> dict[str, Any]:
    meta = obj.get("metadata")
    return meta if isinstance(meta, dict) else {}


# --- before the payment ------------------------------------------------------------------------


def check_can_buy(student: Student, plan: str, moment: datetime | None = None) -> None:
    """A second subscription is refused (it is changed in the portal); the pass only without a
    plan running. A subscription can follow a pass."""
    moment = moment or now()
    if not temps.plan_active(student, moment):
        return
    if student.plan in SUBSCRIPTIONS:
        raise CannotBuy("abonne", "Tu as déjà un abonnement : gère-le depuis les réglages.")
    if plan == "pass":
        raise CannotBuy("pass", "Ton Pass révision est encore en cours.")


async def check_stripe_can_buy(student: Student, payments: LimitedPayments) -> None:
    """B0f: what Stripe knows of the customer. A subscription that may still charge (even one
    the account does not show: a payment failing, a duplicate) refuses the purchase; the
    Checkouts left open (another tab, a « back ») are closed, so that only one can be paid."""
    customer = student.stripe_customer_id
    if not customer:
        return
    for sub in await payments.subscriptions_of(customer):
        if sub.get("status") in LIVE and _plan_of(sub) is not None:
            raise CannotBuy("abonne", "Tu as déjà un abonnement : gère-le depuis les réglages.")
    for session_id in await payments.open_checkouts(customer):
        if not await payments.expire_checkout(session_id):
            raise CannotBuy("en_cours", "Un paiement est déjà en cours : réessaie dans un instant.")


async def cancel_all(student: Student, payments: LimitedPayments) -> list[str]:
    """B0f: every subscription of the account that may still charge, canceled now (the account
    is erased: it is never charged again, a duplicate included)."""
    ids = [student.stripe_subscription_id] if student.stripe_subscription_id else []
    if student.stripe_customer_id:
        for sub in await payments.subscriptions_of(student.stripe_customer_id):
            if sub.get("status") in LIVE and sub.get("id") not in ids:
                ids.append(str(sub["id"]))
    for sub_id in ids:
        await payments.cancel(sub_id)
    return ids


async def customer_of(db: AsyncSession, student: Student, payments: LimitedPayments) -> str:
    """The Stripe customer of the account, made at its first payment."""
    if student.stripe_customer_id:
        return student.stripe_customer_id
    student.stripe_customer_id = await payments.create_customer(student.email, student.id)
    await db.flush()
    return student.stripe_customer_id


# --- the events ----------------------------------------------------------------------------------


async def _student_by(
    db: AsyncSession, customer: str | None, student_id: Any = None
) -> Student | None:
    if customer:
        found = await db.scalar(select(Student).where(Student.stripe_customer_id == customer))
        if found is not None:
            return found
    if isinstance(student_id, str) and student_id:
        found = await db.get(Student, student_id)
        if found is not None and customer and not found.stripe_customer_id:
            found.stripe_customer_id = customer
        if found is not None and (not customer or found.stripe_customer_id == customer):
            return found
    return None


async def _record(
    db: AsyncSession,
    row_id: str,
    student: Student | None,
    plan: str,
    cents: int,
    currency: Any,
    intent: str | None,
    moment: datetime,
) -> None:
    """B0h: a payment (cents > 0) or a refund (cents < 0), once per id."""
    row_id = row_id[:96]
    if not cents or await db.get(Payment, row_id) is not None:
        return
    db.add(
        Payment(
            id=row_id,
            student_id=student.id if student is not None else None,
            plan=plan[:16],
            kind="paiement" if cents > 0 else "remboursement",
            amount_cents=cents,
            currency=str(currency or "eur")[:8],
            payment_intent=intent[:80] if intent else None,
            created_at=moment,
        )
    )


def _new_month(student: Student, moment: datetime) -> None:
    student.period_key = temps.period_start(student, moment).isoformat()
    student.period_used = 0.0


async def _price(payments: LimitedPayments, plan: str) -> Price | None:
    return (await payments.prices()).get(plan)


async def _pass_paid(
    db: AsyncSession, session: dict[str, Any], payments: LimitedPayments, moment: datetime
) -> str:
    meta = _meta(session)
    if session.get("payment_status") != "paid" or meta.get("plan") != "pass":
        return "ignore"
    student = await _student_by(db, _id(session.get("customer")), meta.get("student_id"))
    if student is None:
        return "inconnu"
    price = await _price(payments, "pass")
    minutes = price.minutes if price else grille.minutes("pass")
    paid = int(session.get("amount_total") or (price.amount if price else 0))
    intent = _id(session.get("payment_intent"))
    await _record(
        db,
        f"cs:{session.get('id')}",
        student,
        "pass",
        paid,
        session.get("currency"),
        intent,
        moment,
    )
    if temps.plan_active(student, moment):
        # B0f: never replaces the plan running (a Checkout opened before it): its minutes added
        # to the current period
        key = temps.period_start(student, moment).isoformat()
        if student.period_key != key:
            student.period_key, student.period_used = key, 0.0
        student.period_used = (student.period_used or 0.0) - minutes
        log.warning("pass paid during the plan %s of %s: minutes added", student.plan, student.id)
        return "pass_ajoute"
    days = price.days if price and price.days > 0 else temps.PASS_DAYS
    student.plan = "pass"
    student.cancel_at_period_end = False  # C1 (review M2): a pass is never « résiliée »
    student.plan_minutes = minutes
    student.plan_started_at = moment
    student.plan_ends_at = moment + timedelta(days=days)
    _new_month(student, moment)
    return "pass"


async def _checkout_completed(
    db: AsyncSession, session: dict[str, Any], payments: LimitedPayments, moment: datetime
) -> str:
    if session.get("mode") == "payment":
        return await _pass_paid(db, session, payments, moment)
    meta = _meta(session)
    if meta.get("plan") not in SUBSCRIPTIONS:
        return "ignore"
    student = await _student_by(db, _id(session.get("customer")), meta.get("student_id"))
    if student is None:
        return "inconnu"
    # the plan itself comes with `invoice.paid` (which may arrive before or after this one)
    return "client"


def _subscription_of(invoice: dict[str, Any]) -> str | None:
    found = _id(invoice.get("subscription"))  # API versions before 2025-03
    if found:
        return found
    parent = invoice.get("parent") or {}
    details = parent.get("subscription_details") if isinstance(parent, dict) else None
    return _id(details.get("subscription")) if isinstance(details, dict) else None


def _plan_of(subscription: dict[str, Any]) -> str | None:
    items = (subscription.get("items") or {}).get("data") or []
    for item in items:
        price = item.get("price") or {}
        plan = LOOKUP_KEYS.get(price.get("lookup_key") or "")
        if plan in SUBSCRIPTIONS:
            return plan
    return None


def _period(invoice: dict[str, Any]) -> tuple[datetime | None, datetime | None]:
    starts, ends = [], []
    for line in (invoice.get("lines") or {}).get("data") or []:
        period = line.get("period") or {}
        if (start := _ts(period.get("start"))) is not None:
            starts.append(start)
        if (end := _ts(period.get("end"))) is not None:
            ends.append(end)
    return (min(starts) if starts else None, max(ends) if ends else None)


async def _invoice_paid(
    db: AsyncSession, invoice: dict[str, Any], payments: LimitedPayments, moment: datetime
) -> str:
    sub_id = _subscription_of(invoice)
    if sub_id is None:
        return "ignore"
    subscription = await payments.subscription(sub_id)
    plan = _plan_of(subscription)
    if plan is None:
        return "ignore"  # not a price of Griboard
    customer = _id(invoice.get("customer")) or _id(subscription.get("customer"))
    student = await _student_by(db, customer, _meta(subscription).get("student_id"))
    if student is None:
        return "inconnu"
    _, end = _period(invoice)
    if end is None:
        return "ignore"
    paid = int(invoice.get("amount_paid") or 0)
    intent = payment_intent_of(invoice)
    await _record(
        db, f"in:{invoice.get('id')}", student, plan, paid, invoice.get("currency"), intent, moment
    )
    duplicate = await _duplicate(db, student, sub_id, invoice, payments, moment)
    if duplicate == "rembourse":  # C1 (review M3): written only once it really was refunded
        await _record(
            db,
            f"in:{invoice.get('id')}:remb",
            student,
            plan,
            -paid,
            invoice.get("currency"),
            intent,
            moment,
        )
    if duplicate:
        return "doublon"
    anchor = _ts(subscription.get("billing_cycle_anchor")) or _ts(subscription.get("start_date"))
    same = (
        student.plan == plan
        and student.stripe_subscription_id == sub_id
        and student.plan_started_at is not None
    )
    price = await _price(payments, plan)
    student.plan = plan
    student.plan_minutes = price.minutes if price else grille.minutes(plan)
    student.stripe_subscription_id = sub_id
    if not same:
        student.plan_started_at = anchor or moment
        student.cancel_at_period_end = False
    if _cancels(subscription):
        student.cancel_at_period_end = True
    previous = aware(student.plan_ends_at) if same and student.plan_ends_at else None
    student.plan_ends_at = max(end, previous) if previous else end
    student.payment_failed_at = None
    if not same or invoice.get("billing_reason") in NEW_PERIOD:
        _new_month(student, moment)
    return "renouvele" if same else "abonne"


REFUND_MARK = "remb:"  # B0f: a refund made here (a duplicate), in stripe_events
DUPLICATE_MARK = "doublon:"  # C1 (review M3): a duplicate left to refund by hand


async def _duplicate(
    db: AsyncSession,
    student: Student,
    sub_id: str,
    invoice: dict[str, Any],
    payments: LimitedPayments,
    moment: datetime,
) -> str:
    """B0f: a second subscription while the account's one may still charge: canceled and its
    payment refunded now (the account keeps the first), logged as an error. Returns "" (not a
    duplicate), "rembourse" or, C1 (review M3), "a_rembourser" (the refund failed: refunded by
    hand, its `charge.refunded` then writes the refund line)."""
    kept = student.stripe_subscription_id
    if not kept or kept == sub_id:
        return ""
    try:
        status = (await payments.subscription(kept)).get("status")
    except PaymentRefused:
        status = None  # Stripe no longer knows it
    if status not in LIVE:
        return ""
    await payments.cancel(sub_id)
    invoice_id = str(invoice.get("id") or sub_id)
    refunded = await payments.refund_invoice(invoice, f"griboard-doublon-{invoice_id}")
    if refunded:
        db.add(StripeEvent(id=(REFUND_MARK + refunded)[:80], type="refund", outcome="doublon"))
    elif intent := payment_intent_of(invoice):
        # C1 (review M3): its refund by hand will be written by `charge.refunded`, which must
        # then leave the plan kept alone
        db.add(
            StripeEvent(id=(DUPLICATE_MARK + intent)[:80], type="refund", outcome="a_rembourser")
        )
    log.error(
        "duplicate subscription %s of %s (keeps %s): canceled, %s",
        sub_id,
        student.id,
        kept,
        f"refunded ({refunded})" if refunded else "NOT refunded: refund it by hand",
    )
    return "rembourse" if refunded else "a_rembourser"


def _cancels(subscription: dict[str, Any]) -> bool:
    """Canceled at the end of the period (the portal sets `cancel_at_period_end`; a date in
    `cancel_at` says the same)."""
    return bool(subscription.get("cancel_at_period_end")) or bool(subscription.get("cancel_at"))


async def _subscription_updated(db: AsyncSession, subscription: dict[str, Any]) -> str:
    """B0h: the portal's « Annuler l'abonnement » (at the end of the period) or its
    « Renouveler » (reactivated): nothing changes for the minutes, the account says it."""
    student = await _student_by(db, _id(subscription.get("customer")))
    if student is None or student.stripe_subscription_id != subscription.get("id"):
        return "ignore"
    planned = _cancels(subscription)
    if planned == bool(student.cancel_at_period_end):
        return "inchange"
    student.cancel_at_period_end = planned
    return "resiliation_prevue" if planned else "reactive"


async def _subscription_deleted(db: AsyncSession, subscription: dict[str, Any]) -> str:
    student = await _student_by(db, _id(subscription.get("customer")))
    if student is None or student.stripe_subscription_id != subscription.get("id"):
        return "ignore"
    # the period paid stays: back to the free offer at its end (plan_ends_at)
    student.stripe_subscription_id = None
    student.cancel_at_period_end = False  # C1 (review M2): nothing left to cancel
    if student.plan_ends_at is None:
        student.plan_ends_at = now()
    return "resilie"


async def _payment_failed(db: AsyncSession, invoice: dict[str, Any], moment: datetime) -> str:
    student = await _student_by(db, _id(invoice.get("customer")))
    if student is None:
        return "ignore"
    # plan_ends_at stays the end of the period paid; B0f: no grace period after it
    sub_id = _subscription_of(invoice)
    if sub_id is None or sub_id == student.stripe_subscription_id:
        student.payment_failed_at = moment
    return "echec"


OLD_PAYMENT = timedelta(days=1)  # a payment made this long before the period is an older one


def _current_start(student: Student, moment: datetime) -> datetime | None:
    if student.plan_started_at is None:
        return None
    if student.plan == "pass":
        return aware(student.plan_started_at)
    return temps.period_start(student, moment)


async def _refunded(
    db: AsyncSession,
    charge: dict[str, Any],
    previous: dict[str, Any],
    payments: LimitedPayments,
    moment: datetime,
) -> str:
    """B0f (DECISIONS 09/12 22 h 40): refund = end of the offer. Any refund of the payment of
    the current period cancels the subscription at Stripe now and ends the plan (no more
    minutes); the refund of an older payment changes nothing; ours (a duplicate) neither."""
    student = await _student_by(db, _id(charge.get("customer")))
    if student is None:
        return "ignore"
    amount = int(charge.get("amount") or 0)
    refunded = int(charge.get("amount_refunded") or 0)
    before = int(previous.get("amount_refunded") or 0)
    if amount <= 0 or refunded <= before:
        return "ignore"
    intent = _id(charge.get("payment_intent"))
    if intent and await db.get(StripeEvent, (REFUND_MARK + intent)[:80]) is not None:
        return "doublon"
    # B0h: every refund is written (an older payment's too), with the plan of its payment
    paid = None
    if intent:
        paid = await db.scalar(select(Payment).where(Payment.payment_intent == intent).limit(1))
    plan = paid.plan if paid is not None else (student.plan or "inconnu")
    row = f"re:{charge.get('id') or intent}:{refunded}"
    await _record(
        db, row, student, plan, -(refunded - before), charge.get("currency"), intent, moment
    )
    if intent and await db.get(StripeEvent, (DUPLICATE_MARK + intent)[:80]) is not None:
        log.info("duplicate of %s refunded by hand: the plan kept stays", student.id)
        return "doublon"
    paid_at, start = _ts(charge.get("created")), _current_start(student, moment)
    if paid_at is not None and start is not None and paid_at < start - OLD_PAYMENT:
        log.info("refund of an older payment of %s: the current period stays", student.id)
        return "ancien"
    if student.stripe_subscription_id:
        await payments.cancel(student.stripe_subscription_id)
        student.stripe_subscription_id = None
    if temps.plan_active(student, moment):
        student.plan_ends_at = moment
    return "rembourse"


async def _apply(
    db: AsyncSession, event: dict[str, Any], payments: LimitedPayments, moment: datetime
) -> str:
    kind = event.get("type")
    data = event.get("data") or {}
    obj = data.get("object") or {}
    if not isinstance(obj, dict):
        return "ignore"
    if kind in ("checkout.session.completed", "checkout.session.async_payment_succeeded"):
        return await _checkout_completed(db, obj, payments, moment)
    if kind == "invoice.paid":
        return await _invoice_paid(db, obj, payments, moment)
    if kind == "invoice.payment_failed":
        return await _payment_failed(db, obj, moment)
    if kind == "customer.subscription.updated":
        return await _subscription_updated(db, obj)
    if kind == "customer.subscription.deleted":
        return await _subscription_deleted(db, obj)
    if kind == "charge.refunded":
        return await _refunded(db, obj, data.get("previous_attributes") or {}, payments, moment)
    return "ignore"


async def handle(
    db: AsyncSession,
    event: dict[str, Any],
    payments: LimitedPayments,
    moment: datetime | None = None,
) -> str:
    """Applies a (verified) event once and commits; its outcome, or « rejoue » when it was
    already handled. An error of Stripe while handling it raises (500: Stripe sends it again)."""
    moment = moment or now()
    event_id = str(event.get("id", ""))[:80]
    if await db.get(StripeEvent, event_id) is not None:
        return "rejoue"
    try:
        outcome = await _apply(db, event, payments, moment)
    except PaymentRefused:
        outcome = "refuse"  # e.g. a subscription Stripe does not know: retrying will not help
    db.add(StripeEvent(id=event_id, type=str(event.get("type", ""))[:80], outcome=outcome))
    try:
        await db.commit()
    except IntegrityError:  # the same event handled at the same time
        await db.rollback()
        return "rejoue"
    log.info("stripe event %s (%s): %s", event_id, event.get("type"), outcome)
    await _tell(db, event, event_id, outcome)
    return outcome


async def _tell(db: AsyncSession, event: dict[str, Any], event_id: str, outcome: str) -> None:
    """A1: the student's e-mail of an event handled now (once: a replayed event never comes
    here; the e-mail's idempotency key is the event's id). Never raises."""
    from app.emails import avis

    if outcome not in (*avis.PAID, "resiliation_prevue", "resilie"):
        return
    try:
        obj = (event.get("data") or {}).get("object") or {}
        student = await _student_by(db, _id(obj.get("customer")), _meta(obj).get("student_id"))
        await avis.after_stripe(student, outcome, event_id)
    except Exception as exc:  # noqa: BLE001 - an e-mail never breaks the webhook
        log.warning("stripe event %s: e-mail not sent (%s)", event_id, type(exc).__name__)
