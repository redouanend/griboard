"""FastAPI application entry point."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app import erreurs
from app.accounts import inactifs
from app.accounts.garde import Refused
from app.config import get_settings
from app.providers.check import provider_modes, report_unknown_providers, simulated
from app.routes.comptes import router as comptes_router
from app.routes.entree import router as entree_router
from app.routes.generation import router as generation_router
from app.routes.legal import router as legal_router
from app.routes.live import router as live_router
from app.routes.paiement import router as paiement_router
from app.routes.scenario import router as scenario_router
from app.routes.temps import refused_response
from app.routes.temps import router as temps_router
from app.routes.voix import router as voix_router


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    # S11h: a misspelled provider (e.g. TTS_PROVIDER=register) is logged at startup
    report_unknown_providers(get_settings())
    if get_settings().db_create_all:  # B0a: SQLite of the tests / e2e (no migrations there)
        await create_tables()
    journal = erreurs.install(get_settings())  # B0d: journal of the errors, e-mail alert
    sweeper = inactifs.start(get_settings())  # B0g: inactive accounts (3 years), every day
    try:
        yield
    finally:
        if sweeper is not None:
            sweeper.cancel()
        erreurs.uninstall(journal)


async def create_tables() -> None:
    import app.accounts.models  # noqa: F401
    import app.generation.journal  # noqa: F401
    import app.voice.journal  # noqa: F401
    import app.voice.lesson  # noqa: F401
    from app.db import Base, get_engine

    async with get_engine().begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


app = FastAPI(title="Griboard API", version="0.1.0", lifespan=lifespan)
app.include_router(scenario_router)
app.include_router(generation_router)
app.include_router(voix_router)
app.include_router(entree_router)
app.include_router(comptes_router)
app.include_router(temps_router)  # B0b
app.include_router(paiement_router)  # B0c
app.include_router(legal_router)  # B0e
app.add_exception_handler(Refused, refused_response)
if get_settings().live_enabled:  # S13u: Gemini Live kept but off (LIVE_ENABLED=false)
    app.include_router(live_router)


@app.get("/health")
async def health() -> dict:
    # S13k2: which providers answer, so that the e2e refuse an API that would pay (names of
    # the configuration only, never a secret)
    settings = get_settings()
    return {
        "status": "ok",
        "providers": provider_modes(settings),
        "simulated": simulated(settings),
    }
