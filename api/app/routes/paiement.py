"""B0c: payment (Stripe, test mode until the launch).

- POST /paiement/checkout: a Stripe Checkout for an offer (`offre`, T1: `<offre>_<periode>`,
  e.g. `plus_annuel`, or `pass`), for the Stripe customer of the account; back on the site with
  `?paiement=ok` (or `annule`). The Étudiant offer is gone (T1).
- POST /paiement/portail: the Stripe customer portal (cancel, card, bills), back to the site.
- POST /stripe/webhook: the events of Stripe, signature checked, each handled once
  (app/accounts/paiement.py).
- GET /paiement/simule/{id}: the Checkout of the fake provider only (STRIPE_PROVIDER=fake): it
  sends the signed events a real payment would send, then goes back to the site.
- B0h (feedback 27): GET /paiement/portail-simule/{id}, the customer portal of the fake provider
  only: cancel at the end of the period, reactivate (the signed events of the real portal,
  through the webhook's own path), the simulated bills, back to the site. Never in production.
- B0h: GET /offres, the grid of the offers (app/grille.py), read by the site.
"""

import html
import logging
from datetime import UTC, datetime
from functools import lru_cache
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from pydantic import BaseModel, Field
from sqlalchemy import select

from app import grille
from app.accounts import paiement, temps
from app.accounts.models import Student, aware, now
from app.config import get_settings
from app.db import get_sessionmaker
from app.legal import TERMS_VERSION
from app.providers.check import simulation_allowed
from app.providers.errors import ProviderError
from app.providers.payments import (
    FakePayments,
    FakePortal,
    LimitedPayments,
    SignatureError,
    build_payments,
)
from app.routes.comptes import Db, Who, _with, check_csrf, need

router = APIRouter(tags=["paiement"])
log = logging.getLogger(__name__)

OFFERS = grille.ORDER  # T1: <offre>_<periode> (app/grille.py) and the pass
UNAVAILABLE = "Le paiement ne répond pas : réessaie dans un instant."
NOT_FOR_SALE = "Cette offre n'est pas disponible pour l'instant."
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


async def check_catalogue(pay: LimitedPayments | None = None) -> dict[str, str]:
    """C1 (review I1): at startup (STRIPE_PROVIDER=stripe), each Stripe price compared with the
    grid: one error line per offer that differs or has no price (its purchase is refused at
    the checkout). Returns {plan: what differs}; never raises (Stripe out of reach: logged,
    the checkout checks again)."""
    settings = get_settings()
    try:
        prices = await (pay or payments()).prices()
    except Exception as exc:  # noqa: BLE001 - checked again at each checkout
        log.warning("Stripe prices not checked at startup: %s", type(exc).__name__)
        return {}
    out: dict[str, str] = {}
    for plan in OFFERS:
        price = prices.get(plan)
        wrong = (
            "aucun prix Stripe" if price is None else grille.mismatch(plan, price, settings.grille)
        )
        if wrong:
            out[plan] = wrong
            log.error("Stripe price of %s differs from the grid: %s (not sold)", plan, wrong)
    if not out:
        log.info("Stripe prices agree with the grid (%d offers)", len(OFFERS))
    return out


class CheckoutIn(BaseModel):
    offre: str = Field(max_length=24)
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
            raise HTTPException(503, NOT_FOR_SALE)
        # C1 (review I1): never a price or minutes other than those shown (the grid)
        if wrong := grille.mismatch(body.offre, price, get_settings().grille):
            log.error("Stripe price of %s differs from the grid: %s", body.offre, wrong)
            raise HTTPException(503, NOT_FOR_SALE)
        # B0f: one subscription per account, one Checkout open at a time (Stripe's view)
        await paiement.check_stripe_can_buy(student, pay)
        customer = await paiement.customer_of(db, student, pay)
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


# --- B0h: the grid ----------------------------------------------------------------------------


@router.get("/offres")
async def offers() -> JSONResponse:
    """The prices and minutes of the offers (one source, app/grille.py), and the free offer."""
    settings = get_settings()
    extra = {
        "gratuit": {"offertes": settings.temps_offert_min, "semaine": settings.temps_semaine_min},
        "minutes_par_lecon": settings.minutes_par_lecon,
    }
    return JSONResponse(grille.public(settings.grille, extra))


# --- B0h: the simulated customer portal (STRIPE_PROVIDER=fake, never in production) -----------

PORTAL_ACTIONS = {"resilier": True, "reactiver": False}


def _fake_portal(pay: LimitedPayments, portal_id: str) -> tuple[FakePayments, FakePortal]:
    fake = pay.inner
    if not isinstance(fake, FakePayments) or not simulation_allowed(get_settings(), pay.name):
        raise HTTPException(404, "Not found.")
    found = fake.portals.get(portal_id)
    if found is None:
        raise HTTPException(404, "Not found.")
    return fake, found


def _day(value: datetime | int | None) -> str:
    if value is None:
        return "?"
    moment = datetime.fromtimestamp(value, UTC) if isinstance(value, int) else aware(value)
    return temps.paris_day(moment).strftime("%d/%m/%Y")


def _euros(cents: int) -> str:
    return f"{cents / 100:.2f}".replace(".", ",") + " €"


def _portal_page(fake: FakePayments, portal: FakePortal, student: Student | None) -> str:
    e = html.escape
    names = {k: grille.full_name(k) for k in grille.ORDER}
    sub = fake.live_subscription(portal.customer)
    if sub is not None:
        plan = names.get(paiement._plan_of(sub) or "", "Abonnement")
        end = sub["items"]["data"][0]["current_period_end"]
        if sub.get("cancel_at_period_end"):
            state = f"Résilié : ton offre {e(plan)} prend fin le {_day(end)}."
            button = ("reactiver", "Renouveler mon abonnement")
        else:
            state = f"Ton offre {e(plan)} se renouvelle le {_day(end)}."
            button = ("resilier", "Annuler mon abonnement")
        action = (
            f'<form method="post" action="{e(portal.id)}/{button[0]}">'
            f'<button type="submit" data-action="portail-{button[0]}">{button[1]}</button></form>'
        )
    else:
        plan_now = student.plan if student is not None else None
        ends = student.plan_ends_at if student is not None else None
        state = (
            f"Pas d'abonnement en cours ({e(names.get(plan_now or '', 'offre gratuite'))}"
            + (f", jusqu'au {_day(ends)}" if plan_now and ends else "")
            + ")."
        )
        action = ""
    rows = "".join(
        f"<tr><td>{_day(int(x.get('created') or 0))}</td>"
        f"<td>{e(names.get(str(x.get('plan')), str(x.get('plan'))))}</td>"
        f"<td>{_euros(int(x.get('amount_paid') or 0))}</td><td>Payée</td></tr>"
        for x in reversed(fake.bills_of(portal.customer))
    )
    bills = (
        f"<table data-testid='portail-factures'><tr><th>Date</th><th>Offre</th><th>Montant</th>"
        f"<th>État</th></tr>{rows}</table>"
        if rows
        else "<p>Aucune facture.</p>"
    )
    return f"""<!DOCTYPE html>
<html lang="fr"><head><meta charset="utf-8"><title>Portail simulé · Griboard</title>
<meta name="robots" content="noindex">
<style>body{{font-family:system-ui,sans-serif;max-width:640px;margin:40px auto;padding:0 16px;
color:#1d2a33}}.simu{{background:#fff4d6;padding:8px 12px;border-radius:8px}}
table{{border-collapse:collapse;width:100%}}td,th{{text-align:left;padding:6px;
border-top:1px solid #e5ddd0}}button{{font:inherit;padding:8px 14px;border-radius:8px;
border:1px solid #0E8C96;background:#fff;color:#0E8C96;cursor:pointer}}</style></head>
<body data-testid="portail-simule">
<p class="simu">Portail de paiement <b>simulé</b> (STRIPE_PROVIDER=fake) : rien n'est débité.</p>
<h1>Gérer mon abonnement</h1>
<p data-testid="portail-etat">{state}</p>
{action}
<h2>Factures</h2>
{bills}
<p><a href="{e(portal.return_url)}" data-action="portail-retour">Retour à Griboard</a></p>
</body></html>"""


@router.get("/paiement/portail-simule/{portal_id}")
async def simulated_portal(portal_id: str, pay: Payments) -> HTMLResponse:
    fake, portal = _fake_portal(pay, portal_id)
    async with get_sessionmaker()() as db:
        student = await db.scalar(
            select(Student).where(Student.stripe_customer_id == portal.customer)
        )
    return HTMLResponse(_portal_page(fake, portal, student), headers={"Cache-Control": "no-store"})


@router.post("/paiement/portail-simule/{portal_id}/{action}")
async def simulated_portal_action(portal_id: str, action: str, pay: Payments) -> RedirectResponse:
    """« Annuler » (at the end of the period) or « Renouveler »: the events of the real portal,
    signed, through the webhook's own path."""
    fake, portal = _fake_portal(pay, portal_id)
    if action not in PORTAL_ACTIONS:
        raise HTTPException(404, "Not found.")
    async with get_sessionmaker()() as db:
        for evt in fake.set_cancel(portal.customer, PORTAL_ACTIONS[action]):
            payload, signature = fake.signed(evt)
            await paiement.handle(db, pay.verify(payload, signature), pay)
    return RedirectResponse(f"../{portal.id}", status_code=303)
