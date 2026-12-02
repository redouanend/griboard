"""FastAPI application entry point."""

from fastapi import FastAPI

from app.routes.generation import router as generation_router
from app.routes.scenario import router as scenario_router
from app.routes.voix import router as voix_router

app = FastAPI(title="Griboard API", version="0.1.0")
app.include_router(scenario_router)
app.include_router(generation_router)
app.include_router(voix_router)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}
