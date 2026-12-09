"""B0c: payment (Stripe, test mode until the launch).

- POST /paiement/checkout: a Stripe Checkout for an offer (`offre`: mensuel, trimestriel,
  annuel, etudiant, pass), for the Stripe customer of the account; back on the site with
  `?paiement=ok` (or `annule`). Étudiant: « Je certifie être étudiant » is required and kept
  with its date.
- POST /paiement/portail: the Stripe customer portal (cancel, card, bills), back to the site.
- POST /stripe/webhook: the events of Stripe, signature checked, each handled once
  (app/accounts/paiement.py).
- GET /paiement/simule/{id}: the Checkout of the fake provider only (STRIPE_PROVIDER=fake): it
  sends the signed events a real payment would send, then goes back to the site.
"""

import logging
from functools import lru_cache
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import JSONResponse, RedirectResponse
from pydantic import BaseModel, Field

from app.accounts import paiement
from app.accounts.models import now
from app.config import get_settings
from app.db import get_sessionmaker
from app.legal import TERMS_VERSION
from app.providers.check import simulation_allowed
from app.providers.errors import ProviderError
from app.providers.payments import FakePayments, LimitedPayments, SignatureError, build_payments
from app.routes.comptes import Db, Who, _with, check_csrf, need

router = APIRouter(tags=["paiement"])
log = logging.getLogger(__name__)

OFFERS = ("mensuel", "trimestriel", "annuel", "etudiant", "pass")
UNAVAILABLE = "Le paiement ne répond pas : réessaie dans un instant."
MAX_WEBHOOK_BYTES = 256_000


@lru_cache
def payments() -> LimitedPayments:
    return build_payments(get_settings())


Payments = Annotated[LimitedPayments, Depends(payments)]


def _back(path: str, **params: str) -> str:
    """An address of the site (`path` of this site only), with `params`."""
    if not path.startswith("/") or path.startswith("//") or "\\" in path:
        path = "/"
    return get_settings().public_url.rstrip("/") + _with(path, **params)


class CheckoutIn(BaseModel):
    offre: str = Field(max_length=16)
    etudiant: bool = False  # « Je certifie être étudiant »
    # B0e: « J'ai 15 ans ou plus, j'accepte les CGV et je demande à commencer tout de suite »
    # (the waiver of the withdrawal right for a service started at once), kept with its date
    cgv: bool = False
    suite: str = Field(default="/", max_length=2000)


@router.post("/paiement/checkout")
async def checkout(
    request: Request, db: Db, who: Who, body: CheckoutIn, pay: Payments
) -> JSONResponse:
    check_csrf(request, who)
    student = need(who)
    if body.offre not in OFFERS:
        raise HTTPException(422, "Offre inconnue.")
    if body.offre == "etudiant" and not body.etudiant:
        raise HTTPException(400, "Coche « Je certifie être étudiant ».")
    try:
        paiement.check_can_buy(student, body.offre)
    except paiement.CannotBuy as exc:
        return JSONResponse({"detail": str(exc), "code": exc.code}, status_code=409)
    if not body.cgv:
        raise HTTPException(400, "Coche la case des conditions de vente (CGV) pour continuer.")
    try:
        price = (await pay.prices()).get(body.offre)
        if price is None:
            log.error("no Stripe price for the lookup key of %s", body.offre)
            raise HTTPException(503, "Cette offre n'est pas disponible pour l'instant.")
        # B0f: one subscription per account, one Checkout open at a time (Stripe's view)
        await paiement.check_stripe_can_buy(student, pay)
        customer = await paiement.customer_of(db, student, pay)
        if body.offre == "etudiant":
            student.student_declared_at = now()
        student.sales_terms_version, student.sales_terms_at = TERMS_VERSION, now()
        await db.commit()
        link = await pay.checkout(
            customer,
            price,
            student.id,
            _back(body.suite, paiement="ok"),
            _back(body.suite, paiement="annule"),
        )
    except paiement.CannotBuy as exc:
        return JSONResponse({"detail": str(exc), "code": exc.code}, status_code=409)
    except ProviderError as exc:
        log.warning("checkout failed: %s", type(exc).__name__)
        raise HTTPException(502, UNAVAILABLE) from exc
    return JSONResponse({"url": link.url})


class PortalIn(BaseModel):
    suite: str = Field(default="/", max_length=2000)


@router.post("/paiement/portail")
async def portal(request: Request, db: Db, who: Who, body: PortalIn, pay: Payments) -> JSONResponse:
    check_csrf(request, who)
    student = need(who)
    if not student.stripe_customer_id:
        raise HTTPException(404, "Pas encore d'abonnement à gérer.")
    try:
        url = await pay.portal(student.stripe_customer_id, _back(body.suite))
    except ProviderError as exc:
        log.warning("portal failed: %s", type(exc).__name__)
        raise HTTPException(502, UNAVAILABLE) from exc
    return JSONResponse({"url": url})


@router.post("/stripe/webhook")
async def webhook(request: Request, pay: Payments) -> JSONResponse:
    if not get_settings().database_url:
        raise HTTPException(503, "No database.")
    payload = await request.body()
    if len(payload) > MAX_WEBHOOK_BYTES:
        raise HTTPException(413, "Too large.")
    try:
        event = pay.verify(payload, request.headers.get("stripe-signature", ""))
    except SignatureError as exc:
        log.warning("stripe webhook refused: %s", exc)
        raise HTTPException(400, "Invalid signature.") from exc
    async with get_sessionmaker()() as db:
        try:
            outcome = await paiement.handle(db, event, pay)
        except ProviderError as exc:  # Stripe out of reach: it will send the event again
            log.warning("stripe webhook not handled: %s", type(exc).__name__)
            raise HTTPException(503, "Retry later.") from exc
    return JSONResponse({"recu": True, "resultat": outcome})


@router.get("/paiement/simule/{session_id}")
async def simulated_checkout(session_id: str, pay: Payments) -> RedirectResponse:
    """The fake provider's Checkout: pays at once, through the webhook's own path. B0f: never
    on the public site (`app.providers.check.simulation_allowed`)."""
    fake = pay.inner
    if not isinstance(fake, FakePayments) or not simulation_allowed(get_settings(), pay.name):
        raise HTTPException(404, "Not found.")
    session = fake.sessions.get(session_id)
    if session is None:
        raise HTTPException(404, "Not found.")
    async with get_sessionmaker()() as db:
        for evt in fake.pay(session_id):
            payload, signature = fake.signed(evt)
            await paiement.handle(db, pay.verify(payload, signature), pay)
    return RedirectResponse(session.success_url, status_code=303)
