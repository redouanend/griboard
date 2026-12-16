"""B0b, the guards: limits per account and per IP address, the daily spending cap, the start of
a lesson (the balance).

Limits are sliding windows of one hour kept in this process (one API process in the beta: a
second one would count apart). The « account » of a limit is its session cookie (else its
device cookie), hashed: no database read on the routes of a lesson.
"""

import logging
import time
from collections import deque
from collections.abc import Callable
from datetime import datetime
from typing import Any

from fastapi import Depends, HTTPException, Request
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.accounts import temps
from app.accounts.models import Device, Student, now
from app.config import Settings, get_settings

log = logging.getLogger(__name__)

WINDOW_S = 3600.0
TOO_MANY = "Doucement : trop de demandes en peu de temps. Réessaie dans un moment."
RESTING = "Gribou se repose, reviens demain."
EMPTY = "Tu as utilisé tes minutes de tableau : choisis une offre pour continuer."
ACCOUNT = "Crée ton compte pour lancer ta leçon : c'est gratuit."
SPENT_KEEP_S = 60.0

# what each kind of call counts against: the settings (per account, per IP address)
KINDS: dict[str, tuple[str, str]] = {
    "demarrage": ("limite_demarrages_compte", "limite_demarrages_ip"),
    "intervention": ("limite_interventions_compte", "limite_interventions_ip"),
    "voix": ("limite_voix_compte", "limite_voix_ip"),
    "lecture": ("limite_lectures_compte", "limite_lectures_ip"),
    "lien": ("", "limite_liens_ip"),
    "preparation": ("limite_preparations_compte", "limite_preparations_ip"),  # SEC2
}


class Windows:
    """Calls within the last hour, per key."""

    def __init__(self, clock: Callable[[], float] = time.monotonic) -> None:
        self.clock = clock
        self.hits: dict[str, deque[float]] = {}

    def allow(self, key: str, limit: int, window_s: float = WINDOW_S) -> bool:
        if limit <= 0:
            return True
        moment = self.clock()
        hits = self.hits.setdefault(key, deque())
        while hits and hits[0] <= moment - window_s:
            hits.popleft()
        if len(hits) >= limit:
            return False
        hits.append(moment)
        if len(self.hits) > 50_000:
            self._prune(moment - window_s)
        return True

    def _prune(self, before: float) -> None:
        for key in [k for k, v in self.hits.items() if not v or v[-1] <= before]:
            del self.hits[key]

    def reset(self) -> None:
        self.hits.clear()


WINDOWS = Windows()


def client_ip(request: Request, settings: Settings) -> str:
    """The student's address: the last one of X-Forwarded-For behind our proxy (Caddy writes
    it), else the address of the connection."""
    if settings.ip_depuis_proxy:
        forwarded = request.headers.get("x-forwarded-for", "")
        last = forwarded.split(",")[-1].strip()
        if last:
            return last[:64]
    return (request.client.host if request.client else "")[:64] or "?"


def account_key(request: Request) -> str:
    from app.accounts.service import digest

    for name in ("gb_session", "gb_appareil"):
        value = request.cookies.get(name)
        if value:
            return f"{name}:{digest(value)[:32]}"
    return ""


def check(request: Request, kind: str, settings: Settings | None = None) -> None:
    """429 beyond the limits of `kind` (the IP address first, then the account)."""
    settings = settings or get_settings()
    per_account, per_ip = KINDS[kind]
    ip_limit = int(getattr(settings, per_ip)) if per_ip else 0
    if not WINDOWS.allow(f"{kind}:ip:{client_ip(request, settings)}", ip_limit):
        raise HTTPException(429, TOO_MANY)
    key = account_key(request)
    account_limit = int(getattr(settings, per_account)) if per_account else 0
    if key and not WINDOWS.allow(f"{kind}:{key}", account_limit):
        raise HTTPException(429, TOO_MANY)


def limit(kind: str) -> Any:
    """A route dependency: `dependencies=[limit("intervention")]`."""
    if kind not in KINDS:
        raise ValueError(kind)

    async def dependency(request: Request) -> None:
        check(request, kind)

    return Depends(dependency)


# --- the daily spending cap ------------------------------------------------------------------

_spent: dict[str, tuple[float, float]] = {}  # day -> (when read, dollars)


def reset_spent() -> None:
    _spent.clear()


async def spent_today(db: AsyncSession, moment: datetime | None = None) -> float:
    """Dollars journaled since midnight (Europe/Paris): the model calls and the voices. Read
    again at most once a minute."""
    from app.generation.journal import LlmCall
    from app.voice.journal import TtsCall

    moment = moment or now()
    day = temps.paris_day(moment).isoformat()
    kept = _spent.get(day)
    if kept is not None and time.monotonic() - kept[0] < SPENT_KEEP_S:
        return kept[1]
    since = temps.paris_midnight(moment)
    total = 0.0
    for table in (LlmCall, TtsCall):
        value = await db.scalar(
            select(func.coalesce(func.sum(table.cost_usd), 0.0)).where(table.created_at >= since)
        )
        total += float(value or 0.0)
    _spent.clear()
    _spent[day] = (time.monotonic(), total)
    return total


async def resting(db: AsyncSession, settings: Settings, moment: datetime | None = None) -> bool:
    cap = settings.plafond_jour_usd
    return cap > 0 and await spent_today(db, moment) >= cap


async def daily_cap(request: Request) -> None:
    """SEC1: a route dependency for what pays a model outside a lesson (a document, a link, a
    page « Mon examen »): refused past PLAFOND_JOUR_USD, as a start is (503 « repos »). The
    lessons already started go on (a lesson started always ends)."""
    settings = get_settings()
    if request.method != "POST" or not settings.database_url or settings.plafond_jour_usd <= 0:
        return
    from app.db import get_sessionmaker

    try:
        async with get_sessionmaker()() as db:
            over = await resting(db, settings)
    except Exception as exc:  # noqa: BLE001 - the spending unknown: the route's limits apply
        log.warning("daily cap not read: %s", type(exc).__name__)
        return
    if over:
        raise HTTPException(503, {"code": "repos", "message": RESTING})


# --- the start of a lesson -------------------------------------------------------------------


class Refused(Exception):
    def __init__(self, status: int, code: str, message: str) -> None:
        super().__init__(message)
        self.status, self.code, self.message = status, code, message


async def may_start(
    db: AsyncSession,
    student: Student | None,
    device: Device,
    settings: Settings,
    moment: datetime | None = None,
) -> None:
    """Refused (`Refused`): no minutes left (402 « solde »), without an account past its
    minutes (401 « compte »), beyond the daily cap (503 « repos »; B0f: subscribers too, the
    cap bounds the spending of the day whoever spends it). A1: an account of ADMIN_EMAILS is
    never refused for its minutes (the daily cap still applies)."""
    moment = moment or now()
    if student is None:
        if temps.anonymous_balance(device, settings).minutes <= 0:
            raise Refused(401, "compte", ACCOUNT)
    elif temps.balance(student, settings, moment).stops:
        raise Refused(402, "solde", EMPTY)
    if await resting(db, settings, moment):
        raise Refused(503, "repos", RESTING)
