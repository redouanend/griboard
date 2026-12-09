"""B0c: payment with Stripe, all simulated (the fake provider; the real one with a stub client).
No call to Stripe here."""

import json
import secrets
import time
from datetime import timedelta
from types import SimpleNamespace
from urllib.parse import urlsplit

import pytest
import stripe
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.accounts.models import StripeEvent, Student, aware, now
from app.providers import payments as payments_module
from app.providers.errors import ProviderConfigError, ProviderHTTPError
from app.providers.payments import (
    FakePayments,
    PaymentRefused,
    StripePayments,
    event,
    fake_invoice,
    sign,
)
from app.routes import paiement as paiement_route
from tests.test_b0b_temps import (
    _clear,
    csrf,
    edit_student,
    env,  # noqa: F401 (the fixture)
    google,
    me,
    run,
)

SECRET = "whsec_" + secrets.token_hex(16)  # made up for the run, never a real one
KEY = "sk_test_" + secrets.token_hex(8)  # idem: the stub client never sends it


@pytest.fixture
def client(env):  # noqa: F811
    env.setenv("STRIPE_PROVIDER", "fake")
    env.setenv("STRIPE_WEBHOOK_SECRET", SECRET)
    _clear()
    paiement_route.payments.cache_clear()
    with TestClient(paiement_route_app(), base_url="https://testserver") as c:
        c.get("/auth/moi")
        yield c
        from app.db import get_engine

        c.portal.call(get_engine().dispose)
    _clear()
    paiement_route.payments.cache_clear()


def paiement_route_app():
    from app.main import app

    return app


def fake() -> FakePayments:
    return paiement_route.payments().inner


def balance(c: TestClient) -> dict:
    return c.get("/temps").json()


def buy(c: TestClient, offer: str, **extra) -> str:
    """Checkout then the simulated payment; the address of the return."""
    answer = c.post(
        "/paiement/checkout", json={"offre": offer, "cgv": True, **extra}, headers=csrf(c)
    )
    assert answer.status_code == 200, answer.text
    url = answer.json()["url"]
    assert url.startswith("https://griboard.test/api/paiement/simule/cs_fake")
    session_id = url.rsplit("/", 1)[1]
    back = c.get(f"/paiement/simule/{session_id}", follow_redirects=False)
    assert back.status_code == 303
    return back.headers["location"]


def post_event(c: TestClient, evt: dict, secret: str = SECRET, at: int | None = None):
    payload = json.dumps(evt).encode()
    return c.post(
        "/stripe/webhook",
        content=payload,
        headers={"Stripe-Signature": sign(payload, secret, at), "Content-Type": "application/json"},
    )


def count_events(c: TestClient) -> int:
    async def go(db):
        return await db.scalar(select(func.count()).select_from(StripeEvent))

    return run(c, go)


def subscribed(c: TestClient, offer: str = "mensuel") -> Student:
    google(c)
    buy(c, offer)
    return me(c)


# --- signature -----------------------------------------------------------------------------------


def test_signature_valid_invalid_missing_or_too_old(client) -> None:
    evt = event("customer.created", {"id": "cus_x"}, int(time.time()))
    assert post_event(client, evt).status_code == 200
    other = "whsec_" + secrets.token_hex(16)
    assert post_event(client, event("x", {}, 0), secret=other).status_code == 400
    answer = client.post("/stripe/webhook", content=b"{}", headers={"Content-Type": "x"})
    assert answer.status_code == 400
    old = int(time.time()) - 3600
    assert post_event(client, event("x", {}, old), at=old).status_code == 400
    assert count_events(client) == 1  # refused events are not kept


def test_replayed_event_does_nothing(client) -> None:
    student = subscribed(client)
    used = {"amount": 1499, "amount_refunded": 750, "customer": student.stripe_customer_id}
    refund = event("charge.refunded", used, int(time.time()), {"amount_refunded": 0})
    first = post_event(client, refund)
    assert first.json()["resultat"] == "rembourse"
    left = balance(client)["minutes"]
    again = post_event(client, refund)
    assert again.status_code == 200 and again.json()["resultat"] == "rejoue"
    assert balance(client)["minutes"] == left


# --- each plan -----------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("offer", "minutes", "period"),
    [
        ("mensuel", 420, "mois"),
        ("trimestriel", 420, "mois"),
        ("annuel", 420, "mois"),
        ("etudiant", 240, "mois"),
        ("pass", 360, "pass"),
    ],
)
def test_each_plan_credits_its_minutes(client, offer, minutes, period) -> None:
    google(client)
    assert balance(client)["abonne"] is False
    back = buy(client, offer, etudiant=True, suite="/tableaux")
    assert urlsplit(back).path == "/tableaux" and "paiement=ok" in back
    held = balance(client)
    assert (held["offre"], held["abonne"], held["minutes"], held["periode"]) == (
        offer,
        True,
        minutes,
        period,
    )
    student = me(client)
    assert student.stripe_customer_id.startswith("cus_fake")
    assert student.plan_minutes == minutes
    if offer == "pass":
        assert aware(student.plan_ends_at) - aware(student.plan_started_at) == timedelta(days=7)
        assert student.stripe_subscription_id is None
    else:
        assert student.stripe_subscription_id.startswith("sub_fake")
    moi = client.get("/auth/moi").json()["paiement"]
    assert moi["offre"] == offer and moi["gerer"] is True


def test_student_offer_needs_the_certification_kept_with_its_date(client) -> None:
    google(client)
    refused = client.post("/paiement/checkout", json={"offre": "etudiant"}, headers=csrf(client))
    assert refused.status_code == 400
    assert me(client).student_declared_at is None
    buy(client, "etudiant", etudiant=True)
    assert me(client).student_declared_at is not None


def test_checkout_needs_an_account_csrf_and_a_known_offer(client) -> None:
    body = {"offre": "mensuel"}
    assert client.post("/paiement/checkout", json=body, headers=csrf(client)).status_code == 401
    google(client)
    assert client.post("/paiement/checkout", json=body).status_code == 403
    unknown = client.post("/paiement/checkout", json={"offre": "or"}, headers=csrf(client))
    assert unknown.status_code == 422


def test_second_subscription_refused_pass_then_subscription_allowed(client) -> None:
    google(client)
    buy(client, "pass")
    again = client.post("/paiement/checkout", json={"offre": "pass"}, headers=csrf(client))
    assert again.status_code == 409 and again.json()["code"] == "pass"
    buy(client, "mensuel")  # a subscription can follow a pass
    assert balance(client)["offre"] == "mensuel"
    second = client.post("/paiement/checkout", json={"offre": "annuel"}, headers=csrf(client))
    assert second.status_code == 409 and second.json()["code"] == "abonne"


def test_the_return_stays_on_this_site(client) -> None:
    google(client)
    answer = client.post(
        "/paiement/checkout",
        json={"offre": "mensuel", "suite": "//evil.example/x", "cgv": True},
        headers=csrf(client),
    )
    session = fake().sessions[answer.json()["url"].rsplit("/", 1)[1]]
    assert session.success_url == "https://griboard.test/?paiement=ok"
    assert session.cancel_url == "https://griboard.test/?paiement=annule"


# --- renewal, failure, cancellation, refund ------------------------------------------------------


def test_renewal_starts_a_new_month(client) -> None:
    student = subscribed(client)
    sub_id = student.stripe_subscription_id
    edit_student(client, period_used=400.0)
    assert balance(client)["minutes"] == 20
    start = int(aware(student.plan_ends_at).timestamp())
    end = start + 30 * 86400
    plans = client.portal.call(fake().prices)
    invoice = fake_invoice(
        sub_id, student.stripe_customer_id, plans["mensuel"], start, end, "subscription_cycle"
    )
    answer = post_event(client, event("invoice.paid", invoice, int(time.time())))
    assert answer.json()["resultat"] == "renouvele"
    assert balance(client)["minutes"] == 420
    assert int(aware(me(client).plan_ends_at).timestamp()) == end


def test_failed_payment_back_to_free_at_the_end_of_the_period_paid(client) -> None:
    student = subscribed(client)
    failed = {"id": "in_x", "customer": student.stripe_customer_id}
    answer = post_event(client, event("invoice.payment_failed", failed, int(time.time())))
    assert answer.json()["resultat"] == "echec"
    assert balance(client)["abonne"] is True  # the period paid goes on
    edit_student(client, plan_ends_at=now() - timedelta(seconds=1))
    assert balance(client)["offre"] == "gratuit"


def test_cancellation_keeps_the_period_paid(client) -> None:
    student = subscribed(client)
    sub = {"id": student.stripe_subscription_id, "customer": student.stripe_customer_id}
    answer = post_event(client, event("customer.subscription.deleted", sub, int(time.time())))
    assert answer.json()["resultat"] == "resilie"
    assert balance(client)["abonne"] is True
    assert me(client).stripe_subscription_id is None
    edit_student(client, plan_ends_at=now() - timedelta(seconds=1))
    assert balance(client)["abonne"] is False


def test_refund_takes_minutes_back_in_proportion(client) -> None:
    student = subscribed(client)
    charge = {"amount": 1499, "amount_refunded": 0, "customer": student.stripe_customer_id}
    half = {**charge, "amount_refunded": 750}
    post_event(client, event("charge.refunded", half, int(time.time()), {"amount_refunded": 0}))
    assert balance(client)["minutes"] == pytest.approx(420 - 420 * 750 / 1499, abs=0.1)
    full = {**charge, "amount_refunded": 1499}
    post_event(client, event("charge.refunded", full, int(time.time()), {"amount_refunded": 750}))
    assert balance(client)["abonne"] is False  # all refunded: the plan ends now


def test_events_of_another_application_are_ignored(client) -> None:
    google(client)
    fake().subscriptions["sub_other"] = {
        "id": "sub_other",
        "customer": "cus_other",
        "items": {"data": [{"price": {"lookup_key": "carrieretudes_pro"}}]},
    }
    other = fake_invoice(
        "sub_other", "cus_other", client.portal.call(fake().prices)["mensuel"], 0, 1
    )
    assert post_event(client, event("invoice.paid", other, 1)).json()["resultat"] == "ignore"
    charge = {"amount": 100, "amount_refunded": 100, "customer": "cus_other"}
    assert post_event(client, event("charge.refunded", charge, 1)).json()["resultat"] == "ignore"
    assert balance(client)["abonne"] is False


# --- portal, erase, health -----------------------------------------------------------------------


def test_portal_needs_a_stripe_customer(client) -> None:
    google(client)
    assert client.post("/paiement/portail", json={}, headers=csrf(client)).status_code == 404
    buy(client, "mensuel")
    answer = client.post("/paiement/portail", json={"suite": "/"}, headers=csrf(client))
    assert answer.json()["url"] == "https://griboard.test/"


def test_erasing_the_account_cancels_its_subscription(client) -> None:
    student = subscribed(client)
    erased = client.post("/compte/effacer", json={"confirmer": True}, headers=csrf(client))
    assert erased.status_code == 200
    assert fake().subscriptions[student.stripe_subscription_id]["status"] == "canceled"


def test_simulated_checkout_only_with_the_fake(client) -> None:
    assert client.get("/paiement/simule/cs_none", follow_redirects=False).status_code == 404
    health = client.get("/health").json()
    assert health["providers"]["paiement"] == "fake" and health["simulated"] is True


# --- the real adapter, with a stub client (no network) -------------------------------------------


class _Stub:
    def __init__(self, prices=None, error=None):
        self.calls: list[tuple] = []
        self._prices = prices or []
        self._error = error

        def listed(params=None, options=None):
            self.calls.append(("prices", params))
            if self._error:
                raise self._error
            return SimpleNamespace(to_dict=lambda: {"data": self._prices})

        self.v1 = SimpleNamespace(prices=SimpleNamespace(list=listed))


def _stripe_price(key: str, minutes: str, days: str = "") -> dict:
    meta = {"app": "griboard", "minutes": minutes} | ({"days": days} if days else {})
    return {
        "id": f"price_{key}",
        "lookup_key": key,
        "unit_amount": 999,
        "currency": "eur",
        "recurring": None if days else {"interval": "month"},
        "product": {"id": f"prod_{key}", "metadata": meta},
    }


def test_real_adapter_finds_prices_by_lookup_key_and_minutes_in_metadata() -> None:
    real = StripePayments(KEY, SECRET, 10)
    stub = _Stub(
        [
            _stripe_price("griboard_mensuel", "420"),
            _stripe_price("griboard_pass_revision", "360", "7"),
            _stripe_price("autre_chose", "1"),
        ]
    )
    real.client = stub
    import asyncio

    found = asyncio.run(real.prices())
    assert set(found) == {"mensuel", "pass"}
    assert found["mensuel"].minutes == 420 and found["mensuel"].recurring
    assert found["pass"].days == 7 and not found["pass"].recurring
    assert stub.calls[0][1]["lookup_keys"] == list(payments_module.LOOKUP_KEYS)


def test_real_adapter_errors_and_configuration() -> None:
    import asyncio

    with pytest.raises(ProviderConfigError):
        StripePayments("", SECRET, 10)
    with pytest.raises(ProviderConfigError):
        StripePayments(KEY, "", 10)
    real = StripePayments(KEY, SECRET, 10)
    real.client = _Stub(error=stripe.RateLimitError("slow", http_status=429))
    with pytest.raises(ProviderHTTPError) as caught:
        asyncio.run(real.prices())
    assert caught.value.retryable
    real.client = _Stub(error=stripe.InvalidRequestError("bad", "x", http_status=400))
    with pytest.raises(PaymentRefused):
        asyncio.run(real.prices())
