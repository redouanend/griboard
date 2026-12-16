"""FastAPI application entry point."""

import asyncio
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.responses import JSONResponse

from app import erreurs, logs
from app.accounts import inactifs
from app.accounts.garde import Refused
from app.config import get_settings, production
from app.providers.check import (
    check_production,
    provider_modes,
    report_unknown_providers,
    simulated,
)
from app.routes.admin import router as admin_router
from app.routes.beta import router as beta_router
from app.routes.comptes import router as comptes_router
from app.routes.entree import router as entree_router
from app.routes.examen import router as examen_router
from app.routes.fin import router as fin_router
from app.routes.flux import router as flux_router
from app.routes.generation import router as generation_router
from app.routes.legal import router as legal_router
from app.routes.live import router as live_router
from app.routes.paiement import router as paiement_router
from app.routes.prod import SameOrigin, docs_urls
from app.routes.rappels import router as rappels_router
from app.routes.replay import router as replay_router
from app.routes.scenario import router as scenario_router
from app.routes.temps import refused_response
from app.routes.temps import router as temps_router
from app.routes.voix import router as voix_router


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    logs.install()  # D1: the time (tenths of a second) on every line, the app's INFO lines
    # S11h: a misspelled provider (e.g. TTS_PROVIDER=register) is logged at startup
    report_unknown_providers(get_settings())
    check_production(get_settings())  # B0f: never the simulated sign-in / payment in production
    if get_settings().db_create_all:  # B0a: SQLite of the tests / e2e (no migrations there)
        await create_tables()
    journal = erreurs.install(get_settings())  # B0d: journal of the errors, e-mail alert
    sweeper = inactifs.start(get_settings())  # B0g: inactive accounts (3 years), every day
    from app.emails import rappels

    reminders = rappels.start(get_settings())  # A2: the reminders by e-mail, every hour
    # R6 (point 47): fonts and formula glyphs loaded now, never by the first lesson
    from app.warm import warm

    warming = asyncio.create_task(warm())
    # R34 (point 6): a held event loop is said in the log (the slow start of 13/12)
    watching = asyncio.create_task(logs.watch_loop(logging.getLogger("app.loop")))
    prices = None
    if get_settings().stripe_provider.strip().lower() == "stripe":
        # C1 (review I1): the Stripe prices compared with the grid (in the background)
        from app.routes.paiement import check_catalogue

        prices = asyncio.create_task(check_catalogue())
    try:
        yield
    finally:
        if not warming.done():
            warming.cancel()
        watching.cancel()
        if sweeper is not None:
            sweeper.cancel()
        if reminders is not None:
            reminders.cancel()
        if prices is not None and not prices.done():
            prices.cancel()
        erreurs.uninstall(journal)


async def create_tables() -> None:
    import app.accounts.models  # noqa: F401
    import app.generation.journal  # noqa: F401
    import app.voice.journal  # noqa: F401
    import app.voice.lesson  # noqa: F401
    from app.db import Base, get_engine

    async with get_engine().begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


# SEC1: no /docs, /redoc nor /openapi.json on the public site (the list of the routes)
app = FastAPI(title="Griboard API", version="0.1.0", lifespan=lifespan, **docs_urls(get_settings()))


class LessonActivity:
    """R14 (retour 82): each request of a lesson tells the warm-up to wait (`warm.active`): it
    never computes in a thread while a lesson is asking the API."""

    PREFIXES = ("/generation/", "/scenario/", "/voix/", "/entree/", "/examen/", "/temps/lecon/")

    def __init__(self, inner) -> None:
        self.inner = inner

    async def __call__(self, scope, receive, send) -> None:
        if scope["type"] == "http" and scope.get("path", "").startswith(self.PREFIXES):
            from app.warm import active

            active()
        await self.inner(scope, receive, send)


app.add_middleware(LessonActivity)
app.add_middleware(SameOrigin)  # SEC1: no write from another site (production only)
app.include_router(scenario_router)
app.include_router(generation_router)
app.include_router(voix_router)
app.include_router(entree_router)
app.include_router(examen_router)  # E1
app.include_router(comptes_router)
app.include_router(temps_router)  # B0b
app.include_router(paiement_router)  # B0c
app.include_router(legal_router)  # B0e
app.include_router(admin_router)  # B0h
app.include_router(fin_router)  # A3
app.include_router(replay_router)  # B2
app.include_router(flux_router)  # STT1
app.include_router(beta_router)  # BETA1
app.include_router(rappels_router)  # A2
app.add_exception_handler(Refused, refused_response)
# S13u: Gemini Live kept but off (LIVE_ENABLED=false). SEC1: never on the public site (an open
# WebSocket, no account, a paid Gemini Live session each time: the page /dev/live only)
if get_settings().live_enabled and not production(get_settings()):
    app.include_router(live_router)


HEALTH_DB_TIMEOUT_S = 3.0


async def database_state() -> str:
    """B0f: "ok", "aucune" (no DATABASE_URL: accounts off) or "erreur" (out of reach)."""
    if not get_settings().database_url:
        return "aucune"
    from sqlalchemy import text

    from app.db import get_engine

    async def ping() -> None:
        async with get_engine().connect() as conn:
            await conn.execute(text("SELECT 1"))

    try:
        await asyncio.wait_for(ping(), HEALTH_DB_TIMEOUT_S)
    except Exception:  # noqa: BLE001 - any failure: not healthy
        return "erreur"
    return "ok"


@app.get("/health")
async def health() -> JSONResponse:
    # S13k2: which providers answer, so that the e2e refuse an API that would pay (names of
    # the configuration only, never a secret). B0f: the database answers too (deploie.sh and
    # the healthcheck of the image: an API without its Postgres is not healthy, 503)
    settings = get_settings()
    base = await database_state()
    body = {"status": "erreur" if base == "erreur" else "ok", "base": base}
    if not production(settings):  # SEC1: the public site never names its providers
        body |= {"providers": provider_modes(settings), "simulated": simulated(settings)}
    return JSONResponse(body, status_code=503 if base == "erreur" else 200)
