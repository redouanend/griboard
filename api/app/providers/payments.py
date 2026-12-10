"""Payment (B0c): the only module that talks to Stripe. Interface, fake and real implementation.

- Prices are found by their **lookup key** (T1: `griboard_<offre>_<periode>`, e.g.
  `griboard_plus_annuel`, and `griboard_pass_revision`), never by an id written in
  the code; the minutes (and the days of the pass) are read in the metadata of their product.
- `checkout` opens a Stripe Checkout (a subscription, or a single payment for the pass) for a
  Stripe customer attached to the account; `portal` the customer portal (cancel, card, bills).
- `verify` checks the signature of a webhook (`Stripe-Signature`, HMAC-SHA256 with the secret of
  the endpoint, 5 minutes of tolerance) and gives the event as a plain dict.

`stripe` uses the SDK with STRIPE_SECRET_KEY / STRIPE_WEBHOOK_SECRET (test keys until the
launch); `fake` keeps everything in memory and never calls Stripe (tests, e2e): its Checkout is a
page of this API (`/paiement/simule/{id}`) that sends the events a real payment would send,
signed like Stripe's. Every call goes through `LimitedPayments` (concurrency, timeout, retries
of 429/5xx with the same idempotency key).
"""

import asyncio
import json
import secrets
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any, Protocol

import stripe

from app import grille as _grille
from app.config import Settings
from app.providers.errors import (
    ProviderConfigError,
    ProviderError,
    ProviderHTTPError,
    UnknownProviderError,
)
from app.providers.limits import CallLimiter

LOOKUP_PREFIX = "griboard_"
# the plan of the account (app/accounts/temps.py PLANS) of each lookup key; T1: the keys follow
# `griboard_<offre>_<periode>` (app/grille.py), the pass keeps `griboard_pass_revision`
LOOKUP_KEYS: dict[str, str] = {_grille.lookup_key(plan): plan for plan in _grille.ORDER}
PLAN_KEYS = {plan: key for key, plan in LOOKUP_KEYS.items()}
PRICES_TTL_S = 600.0
TOLERANCE_S = 300


class SignatureError(ProviderError):
    """A webhook whose signature is missing, wrong or too old."""


class PaymentRefused(ProviderError):
    """Stripe refused the request (4xx other than 429): not retried."""


@dataclass(frozen=True)
class Price:
    plan: str  # "essentiel_mensuel" … "intensif_annuel", "pass" (app/grille.py ORDER)
    lookup_key: str
    price_id: str
    product_id: str
    recurring: bool  # a subscription (else a single payment: the pass)
    minutes: float  # per month, or for the pass (metadata `minutes` of the product)
    days: int  # the pass: its days (metadata `days`); 0 for a subscription
    amount: int  # cents
    currency: str


@dataclass(frozen=True)
class CheckoutLink:
    id: str
    url: str


class PaymentsProvider(Protocol):
    name: str

    async def prices(self) -> dict[str, Price]: ...

    async def create_customer(self, email: str, student_id: str) -> str: ...

    async def checkout(
        self,
        customer: str,
        price: Price,
        student_id: str,
        success_url: str,
        cancel_url: str,
        key: str,
    ) -> CheckoutLink: ...

    async def portal(self, customer: str, return_url: str) -> str: ...

    async def subscription(self, subscription_id: str) -> dict[str, Any]: ...

    async def cancel(self, subscription_id: str) -> None: ...

    # B0f: one subscription per account, the duplicates refunded
    async def subscriptions_of(self, customer: str) -> list[dict[str, Any]]: ...

    async def open_checkouts(self, customer: str) -> list[str]: ...

    async def expire_checkout(self, session_id: str) -> bool: ...

    async def refund_invoice(self, invoice: dict[str, Any], key: str) -> str | None: ...

    def verify(self, payload: bytes, signature: str) -> dict[str, Any]: ...


# B0f: the statuses of a subscription that may still charge (or charge again)
LIVE = ("active", "trialing", "past_due", "unpaid", "incomplete", "paused")


def payment_intent_of(invoice: dict[str, Any]) -> str | None:
    """The PaymentIntent that paid an invoice: `payment_intent` (API before 2025-03), else its
    `payments` (expanded)."""
    found = invoice.get("payment_intent")
    if isinstance(found, dict):
        found = found.get("id")
    if isinstance(found, str) and found:
        return found
    for item in (invoice.get("payments") or {}).get("data") or []:
        payment = item.get("payment") if isinstance(item, dict) else None
        pi = payment.get("payment_intent") if isinstance(payment, dict) else None
        if isinstance(pi, dict):
            pi = pi.get("id")
        if isinstance(pi, str) and pi:
            return pi
    return None


# --- shared --------------------------------------------------------------------------------


def verify_signature(payload: bytes, signature: str, secret: str) -> dict[str, Any]:
    """The event of a webhook, once its signature is checked (Stripe's scheme)."""
    if not secret:
        raise SignatureError("no webhook secret")
    if not signature:
        raise SignatureError("no signature")
    try:
        stripe.WebhookSignature.verify_header(payload, signature, secret, TOLERANCE_S)
    except stripe.SignatureVerificationError as exc:
        raise SignatureError("bad signature") from exc
    try:
        event = json.loads(payload)
    except ValueError as exc:
        raise SignatureError("not JSON") from exc
    if not isinstance(event, dict) or not isinstance(event.get("id"), str):
        raise SignatureError("not an event")
    return event


def sign(payload: bytes, secret: str, at: int | None = None) -> str:
    """The `Stripe-Signature` header of `payload` (the fake Checkout, the tests)."""
    at = int(time.time()) if at is None else at
    signed = f"{at}.".encode() + payload
    digest = stripe.WebhookSignature._compute_signature(signed.decode(), secret)
    return f"t={at},v1={digest}"


def price_of(raw: dict[str, Any]) -> Price | None:
    """A Price of Stripe (product expanded) -> Price, or None when it is not one of ours."""
    key = raw.get("lookup_key") or ""
    plan = LOOKUP_KEYS.get(key)
    product = raw.get("product")
    if plan is None or not isinstance(product, dict):
        return None
    meta = product.get("metadata") or {}
    try:
        minutes = float(meta.get("minutes", ""))
    except ValueError:
        return None
    try:
        days = int(meta.get("days") or 0)
    except ValueError:
        days = 0
    return Price(
        plan=plan,
        lookup_key=key,
        price_id=str(raw.get("id", "")),
        product_id=str(product.get("id", "")),
        recurring=bool(raw.get("recurring")),
        minutes=minutes,
        days=days,
        amount=int(raw.get("unit_amount") or 0),
        currency=str(raw.get("currency") or "eur"),
    )


# --- fake ----------------------------------------------------------------------------------


def fake_catalogue(grid: str = "") -> dict[str, Price]:
    """B0h: the fake sells the grid of app/grille.py (GRILLE included), like the Stripe
    products should (ACTIONS « Après B0h »)."""
    from app.grille import grille

    out = {}
    for plan, offer in grille(grid).items():
        key = PLAN_KEYS[plan]
        recurring = offer.mois > 0
        out[plan] = Price(
            plan,
            key,
            f"price_{plan}",
            f"prod_{plan}",
            recurring,
            offer.minutes,
            0 if recurring else offer.jours,
            offer.facture_cents,
            "eur",
        )
    return out


@dataclass
class FakeSession:
    id: str
    customer: str
    price: Price
    student_id: str
    success_url: str
    cancel_url: str
    paid: bool = False
    expired: bool = False


@dataclass
class FakePortal:
    """B0h: a session of the simulated customer portal (as Stripe's: its address is its key)."""

    id: str
    customer: str
    return_url: str


@dataclass
class FakePayments:
    """No call to Stripe. Its Checkout is `{public_url}/api/paiement/simule/{id}` (served by this
    API only with STRIPE_PROVIDER=fake), which sends the signed events of a real payment."""

    public_url: str = "http://localhost:3000"
    webhook_secret: str = field(default_factory=lambda: "whsec_" + secrets.token_hex(16))
    name: str = "fake"
    customers: dict[str, dict[str, str]] = field(default_factory=dict)
    sessions: dict[str, FakeSession] = field(default_factory=dict)
    subscriptions: dict[str, dict[str, Any]] = field(default_factory=dict)
    refunds: list[str] = field(default_factory=list)  # B0f: the PaymentIntents refunded
    grid: str = ""  # B0h: GRILLE (the prices sold)
    portals: dict[str, FakePortal] = field(default_factory=dict)  # B0h
    invoices: list[dict[str, Any]] = field(default_factory=list)  # B0h: the bills shown

    async def prices(self) -> dict[str, Price]:
        return fake_catalogue(self.grid)

    async def create_customer(self, email: str, student_id: str) -> str:
        for cid, c in self.customers.items():
            if c["student_id"] == student_id:
                return cid
        cid = "cus_fake" + secrets.token_hex(6)
        self.customers[cid] = {"email": email, "student_id": student_id}
        return cid

    async def checkout(
        self,
        customer: str,
        price: Price,
        student_id: str,
        success_url: str,
        cancel_url: str,
        key: str,
    ) -> CheckoutLink:
        sid = "cs_fake" + secrets.token_hex(8)
        self.sessions[sid] = FakeSession(sid, customer, price, student_id, success_url, cancel_url)
        return CheckoutLink(sid, f"{self.public_url.rstrip('/')}/api/paiement/simule/{sid}")

    async def portal(self, customer: str, return_url: str) -> str:
        """B0h (feedback 27): the simulated portal, a page of this API (never in production)."""
        pid = "bps_fake" + secrets.token_hex(12)
        self.portals[pid] = FakePortal(pid, customer, return_url)
        return f"{self.public_url.rstrip('/')}/api/paiement/portail-simule/{pid}"

    async def subscription(self, subscription_id: str) -> dict[str, Any]:
        found = self.subscriptions.get(subscription_id)
        if found is None:
            raise PaymentRefused(f"no subscription {subscription_id}")
        return found

    async def cancel(self, subscription_id: str) -> None:
        found = self.subscriptions.get(subscription_id)
        if found is not None:
            found["status"] = "canceled"

    async def subscriptions_of(self, customer: str) -> list[dict[str, Any]]:
        return [x for x in self.subscriptions.values() if x.get("customer") == customer]

    async def open_checkouts(self, customer: str) -> list[str]:
        return [
            x.id
            for x in self.sessions.values()
            if x.customer == customer and not x.paid and not x.expired
        ]

    async def expire_checkout(self, session_id: str) -> bool:
        found = self.sessions.get(session_id)
        if found is None or found.paid:
            return False
        found.expired = True
        return True

    async def refund_invoice(self, invoice: dict[str, Any], key: str) -> str | None:
        found = payment_intent_of(invoice)
        if found is not None and found not in self.refunds:
            self.refunds.append(found)
        return found

    def verify(self, payload: bytes, signature: str) -> dict[str, Any]:
        return verify_signature(payload, signature, self.webhook_secret)

    # the simulated payment ---------------------------------------------------------------

    def pay(self, session_id: str, at: int | None = None) -> list[dict[str, Any]]:
        """The events Stripe sends for a paid Checkout (in the order of the fake)."""
        session = self.sessions.get(session_id)
        if session is None or session.paid or session.expired:
            return []
        session.paid = True
        at = int(time.time()) if at is None else at
        price = session.price
        meta = {"student_id": session.student_id, "plan": price.plan}
        completed = {
            "id": session.id,
            "object": "checkout.session",
            "mode": "subscription" if price.recurring else "payment",
            "customer": session.customer,
            "client_reference_id": session.student_id,
            "payment_status": "paid",
            "status": "complete",
            "metadata": meta,
            "subscription": None,
        }
        events = []
        if price.recurring:
            sub_id = "sub_fake" + secrets.token_hex(6)
            completed["subscription"] = sub_id
            end = at + 31 * 86400
            self.subscriptions[sub_id] = fake_subscription(
                sub_id, session.customer, price, meta, at, end
            )
            events.append(event("checkout.session.completed", completed, at))
            invoice = fake_invoice(sub_id, session.customer, price, at, end)
            self.invoices.append(invoice | {"created": at, "plan": price.plan})
            events.append(event("invoice.paid", invoice, at))
        else:
            completed["payment_intent"] = "pi_fake" + secrets.token_hex(6)
            completed["amount_total"] = price.amount
            completed["currency"] = price.currency
            self.invoices.append(
                {
                    "id": "in_fake" + secrets.token_hex(6),
                    "customer": session.customer,
                    "amount_paid": price.amount,
                    "created": at,
                    "plan": price.plan,
                    "status": "paid",
                }
            )
            events.append(event("checkout.session.completed", completed, at))
        return events

    # the simulated portal (B0h) ----------------------------------------------------------

    def bills_of(self, customer: str) -> list[dict[str, Any]]:
        return [x for x in self.invoices if x.get("customer") == customer]

    def live_subscription(self, customer: str) -> dict[str, Any] | None:
        for sub in self.subscriptions.values():
            if sub.get("customer") == customer and sub.get("status") in LIVE:
                return sub
        return None

    def set_cancel(self, customer: str, cancel: bool, at: int | None = None) -> list[dict]:
        """« Annuler l'abonnement » (at the end of the period) or « Renouveler »: the event
        Stripe sends (`customer.subscription.updated`), or nothing when nothing changes."""
        sub = self.live_subscription(customer)
        if sub is None or bool(sub.get("cancel_at_period_end")) == cancel:
            return []
        at = int(time.time()) if at is None else at
        sub["cancel_at_period_end"] = cancel
        end = sub["items"]["data"][0]["current_period_end"]
        sub["cancel_at"] = end if cancel else None
        previous = {"cancel_at_period_end": not cancel}
        return [event("customer.subscription.updated", dict(sub), at, previous)]

    def signed(self, evt: dict[str, Any]) -> tuple[bytes, str]:
        payload = json.dumps(evt).encode()
        return payload, sign(payload, self.webhook_secret)


def event(kind: str, obj: dict[str, Any], at: int, previous: dict | None = None) -> dict:
    data: dict[str, Any] = {"object": obj}
    if previous is not None:
        data["previous_attributes"] = previous
    return {
        "id": "evt_" + secrets.token_hex(10),
        "object": "event",
        "type": kind,
        "created": at,
        "data": data,
    }


def fake_subscription(
    sub_id: str, customer: str, price: Price, meta: dict, start: int, end: int
) -> dict[str, Any]:
    return {
        "id": sub_id,
        "object": "subscription",
        "customer": customer,
        "status": "active",
        "cancel_at_period_end": False,
        "cancel_at": None,
        "metadata": meta,
        "start_date": start,
        "billing_cycle_anchor": start,
        "items": {
            "data": [
                {
                    "price": {"id": price.price_id, "lookup_key": price.lookup_key},
                    "current_period_start": start,
                    "current_period_end": end,
                }
            ]
        },
    }


def fake_invoice(
    sub_id: str,
    customer: str,
    price: Price,
    start: int,
    end: int,
    reason: str = "subscription_create",
) -> dict[str, Any]:
    return {
        "id": "in_fake" + secrets.token_hex(6),
        "object": "invoice",
        "customer": customer,
        "billing_reason": reason,
        "status": "paid",
        "amount_paid": price.amount,
        "currency": price.currency,
        "payment_intent": "pi_fake" + secrets.token_hex(6),
        "parent": {
            "type": "subscription_details",
            "subscription_details": {"subscription": sub_id},
        },
        "lines": {"data": [{"period": {"start": start, "end": end}}]},
    }


# --- Stripe ------------------------------------------------------------------------------------


def _translate(exc: Exception) -> ProviderError:
    if isinstance(exc, stripe.APIConnectionError):
        return ProviderHTTPError(503, "stripe: connection")
    if isinstance(exc, stripe.StripeError):
        status = exc.http_status or 500
        if status == 429 or status >= 500:
            retry = None
            headers = exc.headers or {}
            try:
                retry = (
                    float(headers.get("retry-after", "")) if headers.get("retry-after") else None
                )
            except ValueError:
                retry = None
            return ProviderHTTPError(status, "stripe", retry)
        return PaymentRefused(f"stripe: refused ({status}, {exc.code or 'error'})")
    return ProviderError(f"stripe: {type(exc).__name__}")


def _plain(obj: Any) -> Any:
    """A StripeObject -> plain dicts and lists."""
    if hasattr(obj, "to_dict"):
        return obj.to_dict()
    return obj


class StripePayments:
    name = "stripe"

    def __init__(self, secret_key: str, webhook_secret: str, timeout_s: float) -> None:
        if not secret_key:
            raise ProviderConfigError("STRIPE_PROVIDER=stripe needs STRIPE_SECRET_KEY")
        if not webhook_secret:
            raise ProviderConfigError("STRIPE_PROVIDER=stripe needs STRIPE_WEBHOOK_SECRET")
        # retries are the limiter's (with the same idempotency key)
        self.client = stripe.StripeClient(secret_key, max_network_retries=0)
        self.webhook_secret = webhook_secret
        self.timeout_s = timeout_s
        self._prices: dict[str, Price] | None = None
        self._prices_at = 0.0

    async def _call(self, fn: Callable[[], Any]) -> Any:
        try:
            return _plain(await asyncio.to_thread(fn))
        except stripe.StripeError as exc:
            raise _translate(exc) from exc

    async def prices(self) -> dict[str, Price]:
        if self._prices is not None and time.monotonic() - self._prices_at < PRICES_TTL_S:
            return self._prices
        answer = await self._call(
            lambda: self.client.v1.prices.list(
                params={
                    "lookup_keys": list(LOOKUP_KEYS),
                    "active": True,
                    "expand": ["data.product"],
                    "limit": 20,
                }
            )
        )
        found: dict[str, Price] = {}
        for raw in answer.get("data", []):
            price = price_of(raw)
            if price is not None:
                found[price.plan] = price
        self._prices, self._prices_at = found, time.monotonic()
        return found

    async def create_customer(self, email: str, student_id: str) -> str:
        answer = await self._call(
            lambda: self.client.v1.customers.create(
                params={"email": email, "metadata": {"app": "griboard", "student_id": student_id}},
                options={"idempotency_key": f"griboard-customer-{student_id}"},
            )
        )
        return str(answer["id"])

    async def checkout(
        self,
        customer: str,
        price: Price,
        student_id: str,
        success_url: str,
        cancel_url: str,
        key: str,
    ) -> CheckoutLink:
        meta = {"app": "griboard", "student_id": student_id, "plan": price.plan}
        params: dict[str, Any] = {
            "customer": customer,
            "client_reference_id": student_id,
            "line_items": [{"price": price.price_id, "quantity": 1}],
            "mode": "subscription" if price.recurring else "payment",
            "success_url": success_url,
            "cancel_url": cancel_url,
            "metadata": meta,
            "locale": "fr",
        }
        if price.recurring:
            params["subscription_data"] = {"metadata": meta}
        else:
            params["payment_intent_data"] = {"metadata": meta}
        answer = await self._call(
            lambda: self.client.v1.checkout.sessions.create(
                params=params, options={"idempotency_key": key}
            )
        )
        return CheckoutLink(str(answer["id"]), str(answer["url"]))

    async def portal(self, customer: str, return_url: str) -> str:
        answer = await self._call(
            lambda: self.client.v1.billing_portal.sessions.create(
                params={"customer": customer, "return_url": return_url, "locale": "fr"}
            )
        )
        return str(answer["url"])

    async def subscription(self, subscription_id: str) -> dict[str, Any]:
        return await self._call(lambda: self.client.v1.subscriptions.retrieve(subscription_id))

    async def cancel(self, subscription_id: str) -> None:
        """Now (an account erased is never charged again)."""
        try:
            await self._call(lambda: self.client.v1.subscriptions.cancel(subscription_id))
        except PaymentRefused:
            pass  # already canceled

    async def subscriptions_of(self, customer: str) -> list[dict[str, Any]]:
        answer = await self._call(
            lambda: self.client.v1.subscriptions.list(
                params={"customer": customer, "status": "all", "limit": 100}
            )
        )
        return list(answer.get("data", []))

    async def open_checkouts(self, customer: str) -> list[str]:
        answer = await self._call(
            lambda: self.client.v1.checkout.sessions.list(
                params={"customer": customer, "status": "open", "limit": 100}
            )
        )
        return [str(x["id"]) for x in answer.get("data", [])]

    async def expire_checkout(self, session_id: str) -> bool:
        try:
            await self._call(lambda: self.client.v1.checkout.sessions.expire(session_id))
        except PaymentRefused:
            return False  # complete (paid) meanwhile, or already expired
        return True

    async def refund_invoice(self, invoice: dict[str, Any], key: str) -> str | None:
        found = payment_intent_of(invoice)
        if found is None and invoice.get("id"):
            full = await self._call(
                lambda: self.client.v1.invoices.retrieve(
                    str(invoice["id"]), params={"expand": ["payments"]}
                )
            )
            found = payment_intent_of(full)
        if found is None:
            return None
        await self._call(
            lambda: self.client.v1.refunds.create(
                params={"payment_intent": found, "metadata": {"app": "griboard", "doublon": "1"}},
                options={"idempotency_key": key},
            )
        )
        return found

    def verify(self, payload: bytes, signature: str) -> dict[str, Any]:
        return verify_signature(payload, signature, self.webhook_secret)


# --- limits, factory -------------------------------------------------------------------------


class LimitedPayments:
    """Wraps any PaymentsProvider with the call limits. Every call to Stripe goes through it."""

    def __init__(self, inner: PaymentsProvider, limiter: CallLimiter) -> None:
        self.inner = inner
        self.limiter = limiter
        self.name = inner.name

    async def prices(self) -> dict[str, Price]:
        return await self.limiter.call(self.inner.prices)

    async def create_customer(self, email: str, student_id: str) -> str:
        return await self.limiter.call(lambda: self.inner.create_customer(email, student_id))

    async def checkout(
        self,
        customer: str,
        price: Price,
        student_id: str,
        success_url: str,
        cancel_url: str,
    ) -> CheckoutLink:
        key = "griboard-checkout-" + secrets.token_hex(12)  # the same for every retry
        return await self.limiter.call(
            lambda: self.inner.checkout(customer, price, student_id, success_url, cancel_url, key)
        )

    async def portal(self, customer: str, return_url: str) -> str:
        return await self.limiter.call(lambda: self.inner.portal(customer, return_url))

    async def subscription(self, subscription_id: str) -> dict[str, Any]:
        return await self.limiter.call(lambda: self.inner.subscription(subscription_id))

    async def cancel(self, subscription_id: str) -> None:
        await self.limiter.call(lambda: self.inner.cancel(subscription_id))

    async def subscriptions_of(self, customer: str) -> list[dict[str, Any]]:
        return await self.limiter.call(lambda: self.inner.subscriptions_of(customer))

    async def open_checkouts(self, customer: str) -> list[str]:
        return await self.limiter.call(lambda: self.inner.open_checkouts(customer))

    async def expire_checkout(self, session_id: str) -> bool:
        return await self.limiter.call(lambda: self.inner.expire_checkout(session_id))

    async def refund_invoice(self, invoice: dict[str, Any], key: str) -> str | None:
        # the key: one refund per invoice, whatever the retries (of the limiter or of Stripe)
        return await self.limiter.call(lambda: self.inner.refund_invoice(invoice, key))

    def verify(self, payload: bytes, signature: str) -> dict[str, Any]:
        return self.inner.verify(payload, signature)  # local: no call to Stripe


_FACTORIES: dict[str, Callable[[Settings], PaymentsProvider]] = {
    "fake": lambda settings: (
        FakePayments(settings.public_url, settings.stripe_webhook_secret, grid=settings.grille)
        if settings.stripe_webhook_secret
        else FakePayments(settings.public_url, grid=settings.grille)
    ),
    "stripe": lambda settings: StripePayments(
        settings.stripe_secret_key, settings.stripe_webhook_secret, settings.provider_timeout_s
    ),
}


def build_payments(settings: Settings) -> LimitedPayments:
    name = settings.stripe_provider.strip().lower()
    factory = _FACTORIES.get(name)
    if factory is None:
        raise UnknownProviderError("stripe", settings.stripe_provider, list(_FACTORIES))
    return LimitedPayments(factory(settings), CallLimiter.from_settings("payments", settings))
