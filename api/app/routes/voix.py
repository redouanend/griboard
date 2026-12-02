"""Voice samples for the listening page /dev/voix (S11, development only).

The list (`echantillons.json`) names the files by their random code only; the key
(`cle.json`, code -> voice) is a separate route, read by the page when the listener
clicks « Révéler ». `?simule=1` reads the folder of `cli voix echantillons --simule`.
"""

import json
import re
from pathlib import Path

from fastapi import APIRouter
from fastapi.responses import FileResponse, JSONResponse

from app.config import get_settings
from app.voice.samples import DEFAULT_DIR, SIMULATED_DIR

router = APIRouter(prefix="/voix", tags=["voix"])
AUDIO_FILE = r"[0-9a-f]{6}\.(mp3|wav)"
MIME = {"mp3": "audio/mpeg", "wav": "audio/wav"}


def samples_dir(simulated: bool) -> Path:
    if simulated:
        return SIMULATED_DIR
    configured = get_settings().voix_dir
    return Path(configured) if configured else DEFAULT_DIR


def _json(path: Path) -> JSONResponse:
    if not path.exists():
        return JSONResponse(
            {"detail": f"{path.name} absent : lance d'abord `cli voix echantillons`"},
            status_code=404,
        )
    return JSONResponse(json.loads(path.read_text(encoding="utf-8")))


@router.get("/echantillons")
async def listing(simule: bool = False) -> JSONResponse:
    return _json(samples_dir(simule) / "echantillons.json")


@router.get("/cle")
async def key(simule: bool = False) -> JSONResponse:
    return _json(samples_dir(simule) / "cle.json")


@router.get("/audio/{name}", response_model=None)
async def audio(name: str, simule: bool = False) -> FileResponse | JSONResponse:
    if not re.fullmatch(AUDIO_FILE, name):
        return JSONResponse({"detail": "unknown file"}, status_code=404)
    path = samples_dir(simule) / "audio" / name
    if not path.is_file():
        return JSONResponse({"detail": "unknown file"}, status_code=404)
    return FileResponse(path, media_type=MIME[name.rsplit(".", 1)[1]])


# --- S11c: the voice of the lessons ----------------------------------------------------------

CACHED_FILE = r"[0-9a-f]{32}\.(mp3|wav)"
YEAR = 365 * 24 * 3600


@router.get("/lecon/{name}", response_model=None)
async def lesson_audio(name: str) -> FileResponse | JSONResponse:
    """A beat said (cache of the voice, `app/voice/lesson.py`): never changes, cached long."""
    if not re.fullmatch(CACHED_FILE, name):
        return JSONResponse({"detail": "unknown file"}, status_code=404)
    from app.voice.lesson import DEFAULT_CACHE_DIR

    folder = Path(get_settings().voix_cache_dir or DEFAULT_CACHE_DIR)
    path = folder / name
    if not path.is_file():
        return JSONResponse({"detail": "unknown file"}, status_code=404)
    headers = {"Cache-Control": f"public, max-age={YEAR}, immutable"}
    return FileResponse(path, media_type=MIME[name.rsplit(".", 1)[1]], headers=headers)
