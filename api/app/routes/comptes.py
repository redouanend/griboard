"""Accounts (B0a): sign-in (Google, magic link), the account, the boards of the student.

Cookies, all `Secure` and `SameSite=Lax`:
- `gb_session` (HttpOnly): the session, replaced at each sign-in;
- `gb_csrf` (read by the page): sent back in `X-CSRF-Token` by every route that writes
  (double submit), and bound to the session once signed in;
- `gb_appareil` (HttpOnly): the anonymous device, attached to the account at sign-in;
- `gb_oauth` (HttpOnly, 15 min): the state of a Google consent, checked at its return.
Without a database (DATABASE_URL empty) `/auth/moi` says the accounts are off; the rest 503.
"""

import hmac
import logging
import math
import time
from collections.abc import AsyncIterator
from functools import lru_cache
from typing import Annotated, Any
from urllib.parse import urlencode, urlsplit, urlunsplit

from fastapi import APIRouter, Body, Depends, HTTPException, Request, Response
from fastapi.responses import JSONResponse, RedirectResponse
from pydantic import BaseModel, Field
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from app.accounts import garde, service, temps
from app.accounts.models import AuthSession, Student, aware, now
from app.accounts.service import AccountError, digest
from app.config import get_settings
from app.db import get_sessionmaker
from app.legal import TERMS_TO_ACCEPT, TERMS_VERSION, terms_accepted
from app.providers.check import simulation_allowed
from app.providers.email import EmailMessage, LimitedEmail, build_email
from app.providers.errors import ProviderError
from app.providers.google_oauth import LimitedOAuth, build_google_oauth, challenge

SESSION = "gb_session"
CSRF = "gb_csrf"
DEVICE = "gb_appareil"
OAUTH = "gb_oauth"
CSRF_HEADER = "x-csrf-token"
CALLBACK_PATH = "/api/auth/google/callback"  # as seen from the web origin (see ACTIONS)
DEVICE_DAYS = 400

router = APIRouter(tags=["comptes"])


# --- dependencies ----------------------------------------------------------------------------


async def database() -> AsyncIterator[AsyncSession]:
    if not get_settings().database_url:
        raise HTTPException(503, "Les comptes ne sont pas disponibles ici.")
    async with get_sessionmaker()() as session:
        yield session


@lru_cache
def email_sender() -> LimitedEmail:
    return build_email(get_settings())


@lru_cache
def google_oauth() -> LimitedOAuth:
    return build_google_oauth(get_settings())


Db = Annotated[AsyncSession, Depends(database)]


def redirect_uri() -> str:
    return get_settings().public_url.rstrip("/") + CALLBACK_PATH


def _cookie(response: Response, name: str, value: str, max_age: int, http_only: bool = True):
    response.set_cookie(
        name,
        value,
        max_age=max_age,
        path="/",
        secure=get_settings().cookie_secure,
        httponly=http_only,
        samesite="lax",
    )


def _drop(response: Response, name: str) -> None:
    response.delete_cookie(name, path="/", secure=get_settings().cookie_secure, samesite="lax")


def _session_cookies(response: Response, signed: service.SignedIn) -> None:
    days = get_settings().session_days
    _cookie(response, SESSION, signed.session_token, days * 86400)
    _cookie(response, CSRF, signed.csrf_token, days * 86400, http_only=False)


def _refused(exc: AccountError, status: int = 400) -> JSONResponse:
    return JSONResponse({"detail": str(exc), "code": exc.code}, status_code=status)


async def signed_in(request: Request, db: Db) -> tuple[Student, AuthSession] | None:
    return await service.current(db, request.cookies.get(SESSION))


Who = Annotated[tuple[Student, AuthSession] | None, Depends(signed_in)]


def check_csrf(request: Request, who: tuple[Student, AuthSession] | None) -> None:
    """Every route that writes: the header equals the cookie (and the session's token)."""
    sent = request.headers.get(CSRF_HEADER, "")
    kept = request.cookies.get(CSRF, "")
    if not sent or not kept or not hmac.compare_digest(sent, kept):
        raise HTTPException(403, "Requête refusée (jeton CSRF).")
    if who is not None and not hmac.compare_digest(digest(sent), who[1].csrf_hash):
        raise HTTPException(403, "Requête refusée (jeton CSRF).")


async def account_required(request: Request) -> None:
    """B0g (review B0, I7): a route that pays a model or calls out (the readings of /entree)
    needs a signed-in account (asked from the first click since B0e). Without a database (dev
    without accounts) everything stays open, as the rest of the accounts."""
    if not get_settings().database_url:
        return
    raw = request.cookies.get(SESSION)
    if not raw:  # no cookie: refused without reading the database
        raise HTTPException(401, "Connecte-toi d'abord.")
    try:
        async with get_sessionmaker()() as db:
            who = await service.current(db, raw)
            await db.commit()
    except SQLAlchemyError as exc:
        raise HTTPException(503, "Griboard ne répond pas : réessaie dans un instant.") from exc
    if who is None:
        raise HTTPException(401, "Connecte-toi d'abord.")
    remember_owner(raw, who[0].id)


# --- C1 (review M1): the owner of a reading or a lesson kept in memory ------------------------

OWNER_TTL_S = 600.0
OWNERS_MAX = 5000
_OWNERS: dict[str, tuple[str, float]] = {}  # digest of the session cookie -> (student, when)


async def terms_required(request: Request) -> None:
    """D3: the page « Mon examen » (POST /examen…) also needs the CGU of this version accepted
    (409 `cgu`: the site opens « Les CGU ont changé », then tries again). After
    `account_required`; without a database, open as the rest of the accounts."""
    if not get_settings().database_url:
        return
    try:
        async with get_sessionmaker()() as db:
            who = await service.current(db, request.cookies.get(SESSION))
            await db.commit()
    except SQLAlchemyError as exc:
        raise HTTPException(503, "Griboard ne répond pas : réessaie dans un instant.") from exc
    if who is None:
        raise HTTPException(401, "Connecte-toi d'abord.")
    if not terms_accepted(who[0].terms_version):
        raise garde.Refused(409, "cgu", TERMS_TO_ACCEPT)


def remember_owner(session_token: str | None, student_id: str) -> None:
    """The account of a session cookie, kept OWNER_TTL_S (the routes of a lesson then never
    read the database to know who asks)."""
    if not session_token:
        return
    if len(_OWNERS) >= OWNERS_MAX:
        _OWNERS.clear()
    _OWNERS[digest(session_token)] = (student_id, time.monotonic())


def forget_owner(session_token: str | None) -> None:
    """SEC1: a session signed out (or erased) no longer opens the lessons of its account, even
    from the cache of `remember_owner` (OWNER_TTL_S)."""
    if session_token:
        _OWNERS.pop(digest(session_token), None)


def owner_key(student_id: str | None, device_id: str | None) -> str | None:
    """The owner of a reading or a lesson: its account, else its anonymous device."""
    if student_id:
        return f"s:{student_id}"
    if device_id:
        return f"d:{device_id}"
    return None


async def owner_of(request: Request) -> str | None:
    """C1: who asks (`owner_key`); None without database (dev without accounts: all open)."""
    if not get_settings().database_url:
        return None
    raw = request.cookies.get(SESSION)
    if raw:
        hit = _OWNERS.get(digest(raw))
        if hit is not None and time.monotonic() - hit[1] < OWNER_TTL_S:
            return owner_key(hit[0], None)
        try:
            async with get_sessionmaker()() as db:
                who = await service.current(db, raw)
                await db.commit()
        except SQLAlchemyError as exc:
            raise HTTPException(503, "Griboard ne répond pas : réessaie dans un instant.") from exc
        if who is not None:
            remember_owner(raw, who[0].id)
            return owner_key(who[0].id, None)
    device = request.cookies.get(DEVICE)
    return owner_key(None, digest(device) if device else None) or ""


async def check_owner(request: Request, owner: str | None, message: str = "Introuvable.") -> None:
    """C1: a reading or a lesson of another account (or device) is unknown to this one (404,
    never 403: its id says nothing)."""
    if owner is None:
        return
    if owner.startswith(PENDING):  # SEC1: a start not yet checked: its browser only
        if pending_owner(request) != owner:
            raise HTTPException(404, message)
        return
    if await owner_of(request) != owner:
        raise HTTPException(404, message)


PENDING = "p:"


def pending_owner(request: Request) -> str | None:
    """SEC1: the provisional owner of a lesson started while the database was slow (`deferred`):
    the digest of the browser's session (else device) cookie, until the late check says whose
    it is. Without a cookie: None (nobody else can open it)."""
    for name in (SESSION, DEVICE):
        raw = request.cookies.get(name)
        if raw:
            return f"{PENDING}{name}:{digest(raw)}"
    return None


def need(who: tuple[Student, AuthSession] | None) -> Student:
    if who is None:
        raise HTTPException(401, "Connecte-toi d'abord.")
    return who[0]


def _with(path: str, **params: str) -> str:
    parts = urlsplit(path)
    query = parts.query + ("&" if parts.query else "") + urlencode(params)
    return urlunsplit(("", "", parts.path, query, parts.fragment))


def _student(student: Student) -> dict[str, Any]:
    return {
        "id": student.id,
        "email": student.email,
        "nom": student.display_name,
        "age": student.declared_age,
        # B0g: the first name is asked once (prefilled by Google), then used by the tutor
        "prenom_a_demander": student.name_asked_at is None,
        # D2: the CGU changed since this account accepted them: « Les CGU ont changé », once
        "cgu_a_accepter": student.terms_version != TERMS_VERSION,
        # B1: the writing of the board chosen on this account (None: the browser's own)
        "ecriture": student.board_writing,
        # P1: an e-mail of ADMIN_EMAILS (« ∞ admin » on the account page)
        "admin": student.email.strip().lower()
        in {x.strip().lower() for x in get_settings().admin_emails.split(",") if x.strip()},
        # A2: « Recevoir des rappels » (on by default; off by the one-click unsubscribe)
        "rappels": bool(student.reminders),
    }


def _payment(student: Student) -> dict[str, Any]:
    """B0c: the offer running (or None), its end, and whether the Stripe portal can open."""
    running = temps.plan_active(student, now())
    end = student.plan_ends_at if running else None
    return {
        "offre": student.plan if running else None,
        "fin": aware(end).isoformat() if end else None,
        "abonnement": running and bool(student.stripe_subscription_id),
        "gerer": bool(student.stripe_customer_id),
        # B0h: canceled in the portal, the offer ends at `fin` (not renewed)
        "resiliation": running and bool(student.cancel_at_period_end),
    }


# --- who is there ----------------------------------------------------------------------------


@router.get("/auth/moi")
async def me(request: Request) -> JSONResponse:
    settings = get_settings()
    if not settings.database_url:
        return JSONResponse({"comptes": False, "connecte": False, "eleve": None})
    async with get_sessionmaker()() as db:
        who = await service.current(db, request.cookies.get(SESSION))
        fresh_device, device = await service.device_of(db, request.cookies.get(DEVICE))
        body: dict[str, Any] = {"comptes": True, "connecte": who is not None, "eleve": None}
        csrf = request.cookies.get(CSRF, "")
        new_csrf = ""
        if who is not None:
            body["eleve"] = _student(who[0])
            body["essai_disponible"] = await service.trial_available(db, who[0], device.id)
            body["paiement"] = _payment(who[0])
            if not csrf or digest(csrf) != who[1].csrf_hash:  # lost cookie: a new token
                new_csrf = service.token()
                who[1].csrf_hash = digest(new_csrf)
        elif not csrf:
            new_csrf = service.token()
        await db.commit()
    response = JSONResponse(body)
    if fresh_device:
        _cookie(response, DEVICE, fresh_device, DEVICE_DAYS * 86400)
    if new_csrf:
        _cookie(response, CSRF, new_csrf, settings.session_days * 86400, http_only=False)
    return response


# --- magic link ------------------------------------------------------------------------------


class EmailAsk(BaseModel):
    email: str = Field(max_length=320)
    age: int | None = None
    next: str = Field(default="/", max_length=2000)
    cgu: bool = False  # B0e: « J'accepte les CGU » ticked (required to create the account)


def magic_message(to: str, link: str, minutes: int, request_id: str) -> EmailMessage:
    """A1: the sign-in link, laid out by the one template of the students' e-mails."""
    from app.emails import eleves

    return eleves.magic_link(to, link, minutes, request_id, get_settings().public_url)


log = logging.getLogger(__name__)
LINKS_ALERT = 0.8  # V1: share of LIENS_PAR_HEURE at which the admin is told (once an hour)
ALERT_EVERY_S = 3600.0
_LINKS_ALERTED: list[float] = []  # when the last alert went (monotonic)


def links_alert_due(count: int, cap: int, clock: float | None = None) -> bool:
    """V1: `count` magic links this hour reach LINKS_ALERT of the cap; once an hour."""
    if cap <= 0 or count < math.ceil(cap * LINKS_ALERT):
        return False
    clock = time.monotonic() if clock is None else clock
    if _LINKS_ALERTED and clock - _LINKS_ALERTED[-1] < ALERT_EVERY_S:
        return False
    _LINKS_ALERTED[:] = [clock]
    return True


async def _links_alert(count: int, cap: int, sender: LimitedEmail) -> None:
    """V1 (DECISIONS 10/12 17 h 50): the magic links near the global cap (the Resend quota is
    shared with Carrieretudes): a warning in the journal and an e-mail to the admin."""
    log.warning("magic links: %d of %d this hour (alert at %d %%)", count, cap, LINKS_ALERT * 100)
    from app.erreurs import recipients

    for i, to in enumerate(recipients(get_settings())):
        message = EmailMessage(
            to=to,
            subject=f"[Griboard] {count} liens de connexion sur {cap} cette heure",
            text=(
                f"{count} liens de connexion demandés dans la dernière heure, pour un plafond de "
                f"{cap} (LIENS_PAR_HEURE). Au plafond, les nouveaux liens sont refusés (Google "
                "reste possible). Le quota d'e-mails Resend est partagé avec Carrieretudes.\n"
                "Prochaine alerte au plus tôt dans une heure."
            ),
            idempotency_key=f"griboard-liens-{int(time.time())}-{i}",
        )
        try:
            await sender.send(message)
        except Exception:  # noqa: BLE001 - the link itself still goes
            log.warning("magic links alert not sent")


@router.post("/auth/email")
async def ask_link(
    request: Request,
    db: Db,
    who: Who,
    ask: EmailAsk,
    sender: Annotated[LimitedEmail, Depends(email_sender)],
) -> JSONResponse:
    check_csrf(request, who)
    garde.check(request, "lien")  # B0b: per IP address too (the e-mail has its own limit)
    settings = get_settings()
    count = await service.links_last_hour(db)
    if count >= settings.liens_par_heure > 0:
        # B0g (review B0, I5): the e-mail quota is shared with Carrieretudes
        return JSONResponse(
            {
                "detail": "Trop de demandes de liens en ce moment : réessaie dans quelques "
                "minutes, ou continue avec Google.",
                "code": "trop",
            },
            status_code=429,
        )
    try:
        email = service.clean_email(ask.email)
        _, device = await service.device_of(db, request.cookies.get(DEVICE))
        raw = await service.start_email(
            db,
            email,
            ask.age,
            device.id,
            ask.next,
            settings.magic_link_minutes,
            settings.magic_links_per_hour,
            TERMS_VERSION if ask.cgu else None,
        )
    except AccountError as exc:
        return _refused(exc, 429 if exc.code == "trop" else 400)
    await db.commit()
    if links_alert_due(count + 1, settings.liens_par_heure):  # V1: 80 % of the global cap
        await _links_alert(count + 1, settings.liens_par_heure, sender)
    link = settings.public_url.rstrip("/") + "/connexion?" + urlencode({"jeton": raw})
    try:
        await sender.send(magic_message(email, link, settings.magic_link_minutes, digest(raw)))
    except ProviderError:
        return JSONResponse(
            {"detail": "L'e-mail n'a pas pu partir : réessaie dans un instant.", "code": "envoi"},
            status_code=502,
        )
    return JSONResponse({"envoye": True})


class LinkUse(BaseModel):
    jeton: str = Field(max_length=200)


@router.post("/auth/email/lien")
async def use_link(request: Request, db: Db, who: Who, use: LinkUse) -> JSONResponse:
    check_csrf(request, who)
    try:
        login = await service.take_request(db, "email", use.jeton)
        await db.commit()  # used, even if what follows fails
        _, device = await service.device_of(db, request.cookies.get(DEVICE))
        signed = await service.sign_in(
            db,
            login.email or "",
            login.declared_age,
            "",
            device.id,
            request.cookies.get(SESSION),
            get_settings().session_days,
            login.terms_version,
        )
        if signed.created:  # B0b: the offered minutes (the trial), once
            await temps.grant_trial(
                db,
                signed.student,
                device.id,
                get_settings(),
                garde.client_ip(request, get_settings()),
            )
    except AccountError as exc:
        return _refused(exc)
    await db.commit()
    if signed.created:  # A1: the welcome e-mail, once per account (never breaks the sign-in)
        await _welcome(db, signed.student)
    response = JSONResponse({"connecte": True, "suite": login.next_path})
    _session_cookies(response, signed)
    return response


# --- Google ----------------------------------------------------------------------------------


@router.get("/auth/google")
async def google_start(
    request: Request,
    db: Db,
    oauth: Annotated[LimitedOAuth, Depends(google_oauth)],
    age: int | None = None,
    next: str = "/",
    cgu: bool = False,
    email_simule: str = "",
) -> Response:
    back = service.safe_next(next)
    # B0e: the e2e sign each test in with its own account; B0f: the fake provider only, and
    # never on the public site
    door = simulation_allowed(get_settings(), oauth.name)
    hint = email_simule.strip().lower()[:254] if door and email_simule else None
    try:
        _, device = await service.device_of(db, request.cookies.get(DEVICE))
        state, verifier = await service.start_google(
            db, age, device.id, back, TERMS_VERSION if cgu else None, hint
        )
    except AccountError as exc:
        return RedirectResponse(_with(back, compte=exc.code), status_code=303)
    await db.commit()
    response = RedirectResponse(
        oauth.authorize_url(state, challenge(verifier), redirect_uri()), status_code=303
    )
    _cookie(response, OAUTH, state, service.GOOGLE_REQUEST_MIN * 60)
    return response


@router.get("/auth/google/callback")
async def google_back(
    request: Request,
    db: Db,
    oauth: Annotated[LimitedOAuth, Depends(google_oauth)],
    code: str = "",
    state: str = "",
    error: str = "",
) -> Response:
    kept = request.cookies.get(OAUTH, "")
    # the state must be the one this browser started (no sign-in pushed by another site)
    if not state or not kept or not hmac.compare_digest(state, kept):
        return _google_fail("/", "google")
    try:
        login = await service.take_request(db, "google", state)
    except AccountError:
        return _google_fail("/", "google")
    await db.commit()
    back = login.next_path
    if error or not code:
        return _google_fail(back, "annule")
    try:
        identity = await oauth.exchange(code, login.verifier or "", redirect_uri())
    except ProviderError:
        return _google_fail(back, "google")
    if not identity.email_verified:
        return _google_fail(back, "google")
    try:
        email = identity.email.strip().lower()
        # B0e: the account asked by an e2e (B0f: never on the public site)
        if login.email and simulation_allowed(get_settings(), oauth.name):
            email = login.email
        signed = await service.sign_in(
            db,
            email,
            login.declared_age,
            service.google_first_name(identity.given_name, identity.name) or "",
            login.device_id,
            request.cookies.get(SESSION),
            get_settings().session_days,
            login.terms_version,
        )
        if signed.created:  # B0b: the offered minutes (the trial), once
            await temps.grant_trial(
                db,
                signed.student,
                login.device_id,
                get_settings(),
                garde.client_ip(request, get_settings()),
            )
    except AccountError as exc:
        return _google_fail(back, exc.code)
    await db.commit()
    if signed.created:  # A1: the welcome e-mail, once per account (never breaks the sign-in)
        await _welcome(db, signed.student)
    response = RedirectResponse(_with(back, compte="ok"), status_code=303)
    _session_cookies(response, signed)
    _drop(response, OAUTH)
    return response


async def _welcome(db: AsyncSession, student: Student) -> None:
    from app.emails import avis

    try:
        await avis.welcome(db, student)
    except Exception as exc:  # noqa: BLE001 - A1: an e-mail never breaks the sign-in
        log.warning("welcome e-mail: not sent (%s)", type(exc).__name__)


def _google_fail(back: str, code: str) -> Response:
    response = RedirectResponse(_with(back, compte=code), status_code=303)
    _drop(response, OAUTH)
    return response


# --- the session, the account ----------------------------------------------------------------


@router.post("/auth/deconnexion")
async def sign_out(request: Request, db: Db, who: Who) -> JSONResponse:
    check_csrf(request, who)
    await service.sign_out(db, request.cookies.get(SESSION))
    forget_owner(request.cookies.get(SESSION))  # SEC1: the lessons' cache forgets it at once
    await db.commit()
    response = JSONResponse({"connecte": False})
    _drop(response, SESSION)
    _cookie(response, CSRF, service.token(), get_settings().session_days * 86400, False)
    return response


class FirstName(BaseModel):
    prenom: str = Field(default="", max_length=80)


@router.post("/compte/prenom")
async def set_first_name(request: Request, db: Db, who: Who, body: FirstName) -> JSONResponse:
    """B0g: « Ton prénom » at the first sign-in (and in the settings of the lesson)."""
    check_csrf(request, who)
    student = need(who)
    try:
        name = await service.set_first_name(db, student, body.prenom)
    except AccountError as exc:
        return _refused(exc)
    await db.commit()
    return JSONResponse({"prenom": name})


class BoardWriting(BaseModel):
    ecriture: str = Field(default="", max_length=16)


@router.post("/compte/ecriture")
async def set_board_writing(request: Request, db: Db, who: Who, body: BoardWriting) -> JSONResponse:
    """B1: « Écriture du tableau » (« Manuscrite » / « Imprimée ») in the settings of the lesson."""
    check_csrf(request, who)
    student = need(who)
    try:
        writing = await service.set_board_writing(db, student, body.ecriture)
    except AccountError as exc:
        return _refused(exc)
    await db.commit()
    return JSONResponse({"ecriture": writing})


class TermsAccepted(BaseModel):
    version: str = Field(default="", max_length=16)


@router.post("/compte/cgu")
async def accept_terms(request: Request, db: Db, who: Who, body: TermsAccepted) -> JSONResponse:
    """D2: « Les CGU ont changé » → « J'accepte »: the version read is kept with its date. A
    page older than the texts (another version) is refused: it reloads and shows the new one."""
    check_csrf(request, who)
    student = need(who)
    if body.version != TERMS_VERSION:
        again = "Les CGU ont encore changé : recharge la page pour lire la dernière version."
        return JSONResponse({"detail": again, "code": "version"}, status_code=409)
    if student.terms_version != TERMS_VERSION:
        student.terms_version, student.terms_at = TERMS_VERSION, now()
    await db.commit()
    return JSONResponse({"version": TERMS_VERSION})


@router.post("/compte/essai")
async def trial(request: Request, db: Db, who: Who) -> JSONResponse:
    check_csrf(request, who)
    student = need(who)
    _, device = await service.device_of(db, request.cookies.get(DEVICE))
    ip = garde.client_ip(request, get_settings())
    granted = await service.claim_trial(db, student, device.id, ip=ip)
    await db.commit()
    return JSONResponse({"accorde": granted})


@router.get("/compte/export")
async def export(db: Db, who: Who) -> JSONResponse:
    data = await service.export(db, need(who))
    return JSONResponse(
        data,
        headers={"Content-Disposition": 'attachment; filename="griboard-mes-donnees.json"'},
    )


class Erase(BaseModel):
    confirmer: bool = False


@router.post("/compte/effacer")
async def erase(request: Request, db: Db, who: Who, body: Erase) -> JSONResponse:
    check_csrf(request, who)
    student = need(who)
    if not body.confirmer:
        raise HTTPException(400, "Confirme l'effacement de ton compte.")
    # B0c: an erased account is never charged again; B0f: every subscription of its customer
    if student.stripe_subscription_id or student.stripe_customer_id:
        from app.accounts.paiement import cancel_all
        from app.routes.paiement import payments

        try:
            await cancel_all(student, payments())
        except ProviderError as exc:
            raise HTTPException(502, "Ton abonnement n'a pas pu être résilié : réessaie.") from exc
    await service.erase(db, student)
    await db.commit()
    forget_owner(request.cookies.get(SESSION))  # SEC1
    response = JSONResponse({"efface": True})
    _drop(response, SESSION)
    _cookie(response, CSRF, service.token(), get_settings().session_days * 86400, False)
    return response


# --- the boards ------------------------------------------------------------------------------


@router.get("/tableaux")
async def boards(db: Db, who: Who) -> JSONResponse:
    return JSONResponse({"boards": await service.list_boards(db, need(who))})


@router.put("/tableaux/{board_id}")
async def save(
    request: Request, db: Db, who: Who, board_id: str, board: Annotated[dict, Body()]
) -> JSONResponse:
    check_csrf(request, who)
    student = need(who)
    if board.get("id") != board_id or not await service.save_board(db, student, board):
        raise HTTPException(422, "Tableau invalide.")
    await db.commit()
    return JSONResponse({"ok": True})


class StateIn(BaseModel):
    state: str = Field(max_length=16)


@router.post("/tableaux/{board_id}/etat")
async def set_state(
    request: Request, db: Db, who: Who, board_id: str, body: StateIn
) -> JSONResponse:
    check_csrf(request, who)
    found = await service.set_board_state(db, need(who), board_id, body.state)
    await db.commit()
    return JSONResponse({"ok": found})


class Import(BaseModel):
    boards: list[Any] = Field(default_factory=list, max_length=200)


@router.post("/tableaux/import")
async def import_boards(request: Request, db: Db, who: Who, body: Import) -> JSONResponse:
    check_csrf(request, who)
    kept = await service.import_boards(db, need(who), body.boards)
    await db.commit()
    return JSONResponse({"importes": kept})
