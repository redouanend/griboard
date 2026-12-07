"""FastAPI application entry point."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.config import get_settings
from app.providers.check import report_unknown_providers
from app.routes.entree import router as entree_router
from app.routes.generation import router as generation_router
from app.routes.live import router as live_router
from app.routes.scenario import router as scenario_router
from app.routes.voix import router as voix_router


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    # S11h: a misspelled provider (e.g. TTS_PROVIDER=register) is logged at startup
    report_unknown_providers(get_settings())
    yield


app = FastAPI(title="Griboard API", version="0.1.0", lifespan=lifespan)
app.include_router(scenario_router)
app.include_router(generation_router)
app.include_router(voix_router)
app.include_router(entree_router)
if get_settings().live_enabled:  # S13u: Gemini Live kept but off (LIVE_ENABLED=false)
    app.include_router(live_router)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}
