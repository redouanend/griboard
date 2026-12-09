"""B0c: payment. What a Stripe event changes on the account (the `plan` read by temps.py).

The rules (session B0c):
- a paid subscription (`invoice.paid`) gives its plan up to the end of the period paid, with the
  minutes of its product per month (420, Étudiant 240); a new period paid (creation, renewal)
  starts a new month of minutes;
- the pass (`checkout.session.completed`, single payment) gives 360 minutes for 7 days (the
  `minutes` and `days` of its product);
- a failed payment or a cancellation changes nothing at once: the account goes back to the free
  offer at the end of the period paid (`plan_ends_at` only grows when a payment is received);
- a refund (`charge.refunded`) takes back the minutes of the period, in proportion of the amount
  refunded; a full refund ends the plan now.
Each event is handled once (`stripe_events`, its id): a replayed event does nothing. The
account is found by its Stripe customer, else by the `student_id` put in the metadata of the
Checkout; an event of another application of the same Stripe account is ignored.
"""

import logging
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.accounts import temps
from app.accounts.models import StripeEvent, Student, aware, now
from app.providers.payments import LOOKUP_KEYS, LimitedPayments, PaymentRefused, Price

log = logging.getLogger(__name__)

SUBSCRIPTIONS = ("mensuel", "trimestriel", "annuel", "etudiant")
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
    days = price.days if price and price.days > 0 else temps.PASS_DAYS
    student.plan = "pass"
    student.plan_minutes = price.minutes if price else temps.PLANS["pass"]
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
    anchor = _ts(subscription.get("billing_cycle_anchor")) or _ts(subscription.get("start_date"))
    same = (
        student.plan == plan
        and student.stripe_subscription_id == sub_id
        and student.plan_started_at is not None
    )
    price = await _price(payments, plan)
    student.plan = plan
    student.plan_minutes = price.minutes if price else temps.PLANS[plan]
    student.stripe_subscription_id = sub_id
    if not same:
        student.plan_started_at = anchor or moment
    previous = aware(student.plan_ends_at) if same and student.plan_ends_at else None
    student.plan_ends_at = max(end, previous) if previous else end
    if not same or invoice.get("billing_reason") in NEW_PERIOD:
        _new_month(student, moment)
    return "renouvele" if same else "abonne"


async def _subscription_deleted(db: AsyncSession, subscription: dict[str, Any]) -> str:
    student = await _student_by(db, _id(subscription.get("customer")))
    if student is None or student.stripe_subscription_id != subscription.get("id"):
        return "ignore"
    # the period paid stays: back to the free offer at its end (plan_ends_at)
    student.stripe_subscription_id = None
    if student.plan_ends_at is None:
        student.plan_ends_at = now()
    return "resilie"


async def _payment_failed(db: AsyncSession, invoice: dict[str, Any]) -> str:
    student = await _student_by(db, _id(invoice.get("customer")))
    # nothing to do: plan_ends_at is the end of the period paid
    return "echec" if student is not None else "ignore"


async def _refunded(
    db: AsyncSession, charge: dict[str, Any], previous: dict[str, Any], moment: datetime
) -> str:
    student = await _student_by(db, _id(charge.get("customer")))
    if student is None:
        return "ignore"
    amount = int(charge.get("amount") or 0)
    refunded = int(charge.get("amount_refunded") or 0)
    before = int(previous.get("amount_refunded") or 0)
    if amount <= 0 or refunded <= before:
        return "ignore"
    if not temps.plan_active(student, moment):
        return "rembourse"
    share = min(1.0, (refunded - before) / amount)
    key = temps.period_start(student, moment).isoformat()
    if student.period_key != key:
        student.period_key, student.period_used = key, 0.0
    student.period_used = (student.period_used or 0.0) + share * temps.plan_minutes(student)
    if refunded >= amount:  # all refunded: the plan ends now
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
        return await _payment_failed(db, obj)
    if kind == "customer.subscription.deleted":
        return await _subscription_deleted(db, obj)
    if kind == "charge.refunded":
        return await _refunded(db, obj, data.get("previous_attributes") or {}, moment)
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
    return outcome
