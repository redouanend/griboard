"""S09: POST /entree/lire, a photo or PDF of an exercise -> the exercises read in it.

Multipart form: `fichier` (JPG, PNG, WebP, HEIC or PDF), `pages` (optional, "1-3,5": the pages
of a long PDF), `attendre` (default true: the answer waits for the reading; false: the `id`
at once, the reading goes on and POST /generation/fil with `lecture` waits for it, so the
student is already at the board). GET /entree/{id}: the state of a reading; GET
/entree/{id}/vignette: the thumbnail (JPEG) shown during the lesson.

Errors are for the student (French `detail`): 413 (too big / too many pages: choose the
pages), 415 (format), 422 (unreadable). The file stays in memory for the time of the lesson
(`app/entree/store.py`); logs carry its fingerprint only.
"""

import asyncio
import logging

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.responses import Response

from app.config import Settings, get_settings
from app.entree import store
from app.entree.files import InputError, load
from app.entree.reading import Reader, ReadingError, ReadResult
from app.providers.llm import get_llm
from app.providers.registry import ModelSpec, get_registry

router = APIRouter(prefix="/entree", tags=["entree"])
log = logging.getLogger(__name__)

READ_FAILED = (
    "Je n'ai pas réussi à lire ce document. Essaie une photo plus nette, ou tape l'énoncé."
)


def reader_for(settings: Settings) -> Reader:
    override = settings.llm_provider.strip().lower()

    def llm_for(spec: ModelSpec):
        return get_llm(provider=spec.provider if override == "registre" else override)

    registry = get_registry(settings)
    main = registry.get(settings.role_lecture)
    backup = registry.get(settings.role_escalade)
    return Reader(main, backup if backup.name != main.name else None, llm_for)


def public(up: store.Upload) -> dict:
    """What the student's page gets: the exercises (text read), never the file."""
    out: dict = {"id": up.id, "status": "en_cours"}
    if up.error:
        return out | {"status": "echec", "detail": up.error}
    result = up.result
    if result is None:
        return out
    doc = up.doc
    return out | {
        "status": "lu",
        "exercises": [ex.model_dump(exclude={"correction"}) for ex in result.reading.exercises],
        "doubt": result.reading.doubt.model_dump(),
        "escalated": result.escalated,
        "pages": len(doc.pages) if doc else 0,
        "cost_usd": result.cost_usd,
        "thumbnail": bool(up.thumbnail),
    }


async def _read(up: store.Upload, reader: Reader) -> ReadResult:
    assert up.doc is not None
    try:
        result = await reader.read(up.doc, lesson=f"lecture-{up.id}")
    except ReadingError as err:
        up.error = READ_FAILED
        log.warning("reading %s failed (%s)", up.fingerprint, err)
        raise
    except asyncio.CancelledError:
        up.error = READ_FAILED
        raise
    up.done(result)
    log.info(
        "reading %s: %d exercise(s), escalated=%s, cost=%.5f",
        up.fingerprint,
        len(result.reading.exercises),
        result.escalated,
        result.cost_usd,
    )
    return result


@router.post("/lire")
async def read_file(
    fichier: UploadFile = File(...),  # noqa: B008 - FastAPI form parameter
    pages: str = Form(default="", max_length=60),
    attendre: bool = Form(default=True),
) -> dict:
    settings = get_settings()
    max_bytes = settings.entree_taille_max_mo * 1024 * 1024
    data = await fichier.read(max_bytes + 1)
    await fichier.close()
    try:
        doc = await asyncio.to_thread(
            load, data, max_bytes=max_bytes, max_pages=settings.entree_pages_max, pages=pages
        )
    except InputError as err:
        raise HTTPException(err.status, {"code": err.code, "message": str(err)}) from err
    up = store.add(store.Upload(doc, store.fingerprint(data)))
    del data
    up.task = asyncio.create_task(_read(up, reader_for(settings)))
    up.task.add_done_callback(lambda t: t.cancelled() or t.exception())  # no « never retrieved »
    if attendre:
        try:
            await up.wait()
        except (ReadingError, LookupError) as err:
            raise HTTPException(422, {"code": "lecture", "message": READ_FAILED}) from err
    return public(up)


def _upload(key: str) -> store.Upload:
    up = store.get(key)
    if up is None:
        raise HTTPException(404, "Document inconnu ou expiré.")
    return up


@router.get("/{key}")
async def reading_state(key: str) -> dict:
    return public(_upload(key))


@router.get("/{key}/vignette")
async def thumbnail(key: str) -> Response:
    up = _upload(key)
    if not up.thumbnail:
        raise HTTPException(404, "Pas de vignette.")
    return Response(
        up.thumbnail, media_type="image/jpeg", headers={"cache-control": "private, max-age=3600"}
    )
