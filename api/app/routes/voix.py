"""Voice samples for the listening page /dev/voix (S11, development only).

The list (`echantillons.json`) names the files by their random code only; the key
(`cle.json`, code -> voice) is a separate route, read by the page when the listener
clicks « Révéler ». `?simule=1` reads the folder of `cli voix echantillons --simule`.
"""

import json
import re
from pathlib import Path

from fastapi import APIRouter, Request
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse

from app.accounts.garde import limit
from app.config import get_settings
from app.providers.limits import Priority
from app.routes.prod import DEV_ONLY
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


@router.get("/echantillons", dependencies=DEV_ONLY)
async def listing(simule: bool = False) -> JSONResponse:
    return _json(samples_dir(simule) / "echantillons.json")


@router.get("/cle", dependencies=DEV_ONLY)
async def key(simule: bool = False) -> JSONResponse:
    return _json(samples_dir(simule) / "cle.json")


@router.get("/audio/{name}", response_model=None, dependencies=DEV_ONLY)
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
async def lesson_audio(name: str) -> FileResponse | JSONResponse | StreamingResponse:
    """A beat said (cache of the voice, `app/voice/lesson.py`): never changes, cached long.
    SV5: a sentence still being said in pieces (VOIX_FLUX) is streamed as it comes (a growing
    WAV, never cached by the browser). SV6: a stream cut after its first piece: the backup
    voice's file under the same URL, else 410 « flux coupé »."""
    if not re.fullmatch(CACHED_FILE, name):
        return JSONResponse({"detail": "unknown file"}, status_code=404)
    from app.voice import flux
    from app.voice.lesson import DEFAULT_CACHE_DIR

    folder = Path(get_settings().voix_cache_dir or DEFAULT_CACHE_DIR)
    path = folder / name
    digest, ext = name.rsplit(".", 1)
    live = flux.live(digest) if ext == "wav" else None
    if live is not None and not path.is_file():
        return StreamingResponse(
            live.read(), media_type="audio/wav", headers={"Cache-Control": "no-store"}
        )
    if not path.is_file():
        # SV6: a stream cut after its first piece: the URL was given to the player. The
        # sentence said again by a backup voice is served under it (never cached by the
        # browser: the tutor's own voice may say it later); else a clear answer (the player
        # shows the subtitle alone)
        other = flux.replaced(digest)
        if other is not None and (folder / f"{other[0]}.{other[1]}").is_file():
            return FileResponse(
                folder / f"{other[0]}.{other[1]}",
                media_type=MIME[other[1]],
                headers={"Cache-Control": "no-store"},
            )
        if flux.is_cut(digest) or other is not None:
            return JSONResponse(
                {"detail": "flux coupé : cette phrase n'a pas de son", "code": "flux_coupe"},
                status_code=410,
                headers={"Cache-Control": "no-store"},
            )
        return JSONResponse({"detail": "unknown file"}, status_code=404)
    headers = {"Cache-Control": f"public, max-age={YEAR}, immutable"}
    return FileResponse(path, media_type=MIME[name.rsplit(".", 1)[1]], headers=headers)


# --- S11d: the tutors ---------------------------------------------------------------------


@router.get("/tuteurs")
async def tutors() -> dict:
    """The four tutors (cards of the choice screen) and the default one."""
    from app.voice.tutors import get_tutors

    found = get_tutors()
    return {"default": found.default, "tutors": [t.public() for t in found.tutors.values()]}


@router.get("/tuteurs/{tutor_id}/dire/{key}", response_model=None, dependencies=[limit("voix")])
async def tutor_phrase(tutor_id: str, key: str, cache: str = "") -> dict | JSONResponse:
    """A phrase of a tutor in its voice: `apercu` (the card preview), `reste`, or a relance
    `<situation>.<i>`. From the cache (`cli voix relances`), else said now, first in the
    queue (priority 1). {"text", "url", "duration", "words"}; url null when it failed.
    R31: `?cache=seul` never says it now (the reaction to a clicked choice, said at once):
    not cached, its text only (url null), shown by the browser."""
    from app.routes.generation import lesson_voice, tutor_voice
    from app.voice.tutors import get_tutors

    settings = get_settings()
    tutor = get_tutors(settings).tutors.get(tutor_id)
    text = tutor.phrase(key) if tutor is not None else None
    if text is None:
        return JSONResponse({"detail": "unknown phrase"}, status_code=404)
    voice = lesson_voice(settings, tutor_voice(settings, tutor), "", "", True, tutor)
    voice.priority, voice.series = Priority.LIVE, "relances"
    said = await (voice.cached_beat(text) if cache == "seul" else voice.beat(key, text))
    return {"text": text, **(said or {"url": None, "duration": 0.0, "words": None})}


# --- R36 (R35 point 8): « Bonjour Redouane, je prépare ton tableau » on the loading screen ------

HELLO_FIXED = "je prépare ton tableau."
HELLO_BARE = "Bonjour, je prépare ton tableau."
# SEC1: a first name not yet in the cache is a paid synthesis: at most this many new names an
# hour per account and per IP address (a loop on `?prenom=<random>` paid one voice each time);
# beyond, and without an account when accounts exist, the greeting without the first name
NEW_NAMES_ACCOUNT = 3
NEW_NAMES_IP = 10


def new_name_allowed(request: Request) -> bool:
    """SEC1: may a greeting with a first name not yet cached be said now?"""
    from app.accounts import garde

    settings = get_settings()
    key = garde.account_key(request)
    if settings.database_url and not key.startswith("gb_session:"):
        return False  # no account: the names of anonymous visitors are never paid
    if key and not garde.WINDOWS.allow(f"bonjour:{key}", NEW_NAMES_ACCOUNT):
        return False
    ip = garde.client_ip(request, settings)
    return garde.WINDOWS.allow(f"bonjour:ip:{ip}", NEW_NAMES_IP)


@router.get("/tuteurs/{tutor_id}/bonjour", response_model=None, dependencies=[limit("voix")])
async def tutor_hello(request: Request, tutor_id: str, prenom: str = "") -> dict | JSONResponse:
    """The greeting said while the board is prepared, in the tutor's voice (`defaut`: the
    default tutor): « Bonjour {prénom}, » (said once per first name and voice, then from the
    cache) and « je prépare ton tableau. » (fixed: cached per tutor); without a first name
    (or one refused by the checks): « Bonjour, je prépare ton tableau. ». {"parts": [{"text",
    "url", "duration", "words"}]}; a url null when that part failed. The browser says it only
    when every part comes in 1.5 s (else nothing: never a wait)."""
    import asyncio

    from app.routes.generation import lesson_voice, tutor_voice
    from app.safety.names import check_name
    from app.voice.tutors import get_tutors

    settings = get_settings()
    found = get_tutors(settings)
    tutor = found.tutors.get(found.default if tutor_id == "defaut" else tutor_id)
    if tutor is None:
        return JSONResponse({"detail": "unknown tutor"}, status_code=404)
    name, refused = check_name(prenom[:60] or None)
    name = "" if refused or not name else name
    voice = lesson_voice(settings, tutor_voice(settings, tutor), "", "", True, tutor)
    voice.priority, voice.series = Priority.LIVE, "relances"
    if (
        name
        and await voice.cached_beat(f"Bonjour {name},") is None
        and not new_name_allowed(request)
    ):
        name = ""  # SEC1: not paid: the greeting without the first name (cached per tutor)
    texts = [f"Bonjour {name},", HELLO_FIXED] if name else [HELLO_BARE]
    keys = [f"bonjour:{name}", "bonjour"] if name else ["bonjour"]
    said = await asyncio.gather(*(voice.beat(k, t) for k, t in zip(keys, texts, strict=True)))
    empty = {"url": None, "duration": 0.0, "words": None}
    return {"parts": [{"text": t, **(s or empty)} for t, s in zip(texts, said, strict=True)]}


# --- S12b: Gribou asks the questions -----------------------------------------------------------


@router.get("/gribou")
async def gribou() -> dict:
    """Gribou's voice and how many opening phrases and reactions (by verdict) it has."""
    from app.voice.gribou import get_gribou

    return get_gribou().public()


@router.get("/gribou/visite")
async def gribou_tour() -> dict:
    """SG2: the phrases of the guided tour by step id (one file of texts: config/tuteurs.toml);
    each one is said by GET /gribou/dire/visite.<step>. Empty: no tour offered."""
    from app.voice.gribou import get_gribou

    return {"etapes": get_gribou().tour}


@router.get("/gribou/dire/{key}", response_model=None, dependencies=[limit("voix")])
async def gribou_phrase(key: str, cache: str = "") -> dict | JSONResponse:
    """An opening phrase (`entree.<i>`) or a reaction (`<verdict>.<i>`, S13h) in Gribou's voice,
    the same whatever the tutor. From the cache (`cli voix relances`), else said now
    (priority 1). {"text", "url", "duration", "words"}; url null when it failed.
    R31: `?cache=seul`, from the cache only (else its text, url null)."""
    from app.routes.generation import lesson_voice
    from app.voice.gribou import get_gribou

    settings = get_settings()
    found = get_gribou(settings)
    text = found.phrase(key)
    if text is None:
        return JSONResponse({"detail": "unknown phrase"}, status_code=404)
    voice = lesson_voice(settings, found.voice, "", "", True)
    voice.priority, voice.series = Priority.LIVE, "gribou"
    # R32 (R2 G3): Gribou's backup voice (`voix_secours`, as for its question): looked up in the
    # cache too, and said by it when its own voice fails
    other = found.backup if found.backup and found.backup != found.voice else ""
    backup = lesson_voice(settings, other, "", "", True) if other else None
    if backup is not None and voice.backup is None:
        voice.backup = (backup.spec, backup.tts)
    said = await (voice.cached_beat(text) if cache == "seul" else voice.beat(f"gribou:{key}", text))
    if said is None and cache != "seul" and backup is not None:
        backup.priority, backup.series = Priority.LIVE, "gribou"
        said = await backup.beat(f"gribou:{key}", text)
    return {"text": text, **(said or {"url": None, "duration": 0.0, "words": None})}
