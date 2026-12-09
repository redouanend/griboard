"""S09: POST /entree/lire, a photo or PDF of an exercise -> the exercises read in it.
S10: also Word, slides and text files, a pasted text (`texte`: the fallback of a web page or
a video), and POST /entree/lien (a web page or a YouTube video, told apart by the link);
POST /entree/video: what a video will count before it is launched (title, duration, minutes).
S10b: POST /entree/lien takes any link (a document, a video or audio file too: `app/entree/
links.py`); POST /entree/lien/info (same as /entree/video): what the link aims at and counts.

Multipart form: `fichier` (JPG, PNG, WebP, HEIC, PDF, DOCX, PPTX, TXT, MD) or `texte`, `pages`
(optional, "1-3,5": the pages of a long PDF, the slides of a long deck), `attendre` (default
true: the answer waits for the reading; false: the `id` at once, the reading goes on and POST
/generation/fil with `lecture` waits for it, so the student is already at the board). GET
/entree/{id}: the state of a reading; GET /entree/{id}/vignette: the thumbnail (JPEG) shown
during the lesson.

Errors are for the student (French `detail`): 413 (too big / too many pages: choose the
pages), 415 (format), 422 (unreadable). The file stays in memory for the time of the lesson
(`app/entree/store.py`); logs carry its fingerprint only.
"""

import asyncio
import logging
from collections.abc import Awaitable, Callable

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import Response
from pydantic import BaseModel, Field

from app.accounts.garde import limit
from app.config import Settings, get_settings
from app.entree import links, store, video, web
from app.entree.files import InputError, load
from app.entree.office import TEXT_MAX, plain
from app.entree.reading import Reader, ReadingError, ReadResult, read_figure
from app.providers.llm import LLMProvider, get_llm
from app.providers.registry import ModelSpec, get_registry
from app.routes.comptes import account_required

# B0g (review B0, I7): every reading needs a signed-in account (app/routes/comptes.py)
router = APIRouter(prefix="/entree", tags=["entree"], dependencies=[Depends(account_required)])
log = logging.getLogger(__name__)

READ_FAILED = (
    "Je n'ai pas réussi à lire ce document. Essaie une photo plus nette, ou tape l'énoncé."
)

Prepare = Callable[[], Awaitable[None]]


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
        "kind": doc.kind if doc else "",  # S10
        "name": doc.name if doc else "",
        "url": doc.url if doc else "",
        "minutes": up.minutes,
        "note": doc.note if doc else "",  # S13k: pages read as text only
    }


async def _read(up: store.Upload, reader: Reader, prepare: Prepare | None = None) -> ReadResult:
    try:
        if prepare is not None:  # S10: a video is summed up first (Gemini), then read
            await prepare()
        assert up.doc is not None
        result = await reader.read(up.doc, lesson=f"lecture-{up.id}")
        result.records[:0] = up.pending_records
    except InputError as err:  # S10: the video could not be watched: its own message
        up.error = str(err)
        log.warning("video %s failed (%s)", up.fingerprint, err.code)
        raise ReadingError(err.code) from err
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


def _refused(err: InputError) -> HTTPException:
    return HTTPException(err.status, {"code": err.code, "message": str(err)})


async def _start(
    up: store.Upload, settings: Settings, attendre: bool, prepare: Prepare | None = None
) -> dict:
    up.task = asyncio.create_task(_read(up, reader_for(settings), prepare))
    up.task.add_done_callback(lambda t: t.cancelled() or t.exception())  # no « never retrieved »
    if attendre:
        try:
            await up.wait()
        except (ReadingError, LookupError) as err:
            message = up.error or READ_FAILED
            raise HTTPException(422, {"code": "lecture", "message": message}) from err
    return public(up)


@router.post("/lire", dependencies=[limit("lecture")])
async def read_file(
    fichier: UploadFile | None = File(default=None),  # noqa: B008 - FastAPI form parameter
    texte: str = Form(default="", max_length=TEXT_MAX + 2000),
    pages: str = Form(default="", max_length=60),
    attendre: bool = Form(default=True),
) -> dict:
    """A file, or (S10) a pasted text: a page or a video transcription we could not open."""
    settings = get_settings()
    max_bytes = settings.entree_taille_max_mo * 1024 * 1024
    if fichier is None:
        if not texte.strip():
            raise HTTPException(
                422, {"code": "vide", "message": "Envoie un fichier ou colle un texte."}
            )
        data = texte.encode("utf-8")
        try:
            doc = plain(texte, kind="texte", name="Texte collé")
        except InputError as err:
            raise _refused(err) from err
    else:
        data = await fichier.read(max_bytes + 1)
        name = (fichier.filename or "")[:120]
        await fichier.close()
        try:
            doc = await asyncio.to_thread(
                load,
                data,
                max_bytes=max_bytes,
                max_pages=settings.entree_pages_max,
                ask_pages=settings.entree_pages_demande,
                pages=pages,
                name=name,
            )
        except InputError as err:
            raise _refused(err) from err
    up = store.add(store.Upload(doc, store.fingerprint(data)))
    up.minutes = settings.lien_texte_forfait_min  # S10b: a text counts its flat time (0)
    del data
    return await _start(up, settings, attendre)


# --- S10: links (web pages, YouTube) --------------------------------------------------------------


class Link(BaseModel):
    lien: str = Field(min_length=4, max_length=2000)
    debut: str = Field(default="", max_length=10)  # a video extract: "12:30"
    fin: str = Field(default="", max_length=10)
    pages: str = Field(default="", max_length=60)  # S10b: a long document given by its link
    attendre: bool = True


def _video_llm(settings: Settings) -> tuple[ModelSpec, LLMProvider]:
    spec = get_registry(settings).get(settings.role_video)
    override = settings.llm_provider.strip().lower()
    return spec, get_llm(provider=spec.provider if override == "registre" else override)


async def _video_info(vid: str, body: Link, settings: Settings) -> tuple[video.Info, video.Extract]:
    rules = links.rules_of(settings)
    title, duration = await video.metadata(vid, settings.youtube_api_key)
    info = video.Info(vid, video.watch_url(vid), title, duration)
    try:
        extract = video.extract_for(duration, body.debut, body.fin, rules)
    except InputError as err:
        if err.code != "duree_max":
            raise
        info.needs_extract = True
        return info, video.Extract(0, rules.max_s)
    info.cached = links.cache_of(settings).get(vid, extract) is not None
    info.counted_minutes = rules.counted_minutes(info.cached)
    return info, extract


@router.post("/video", dependencies=[limit("lecture")])
@router.post("/lien/info", dependencies=[limit("lecture")])  # B0g (I7): it calls out too
async def link_info(body: Link) -> dict:
    """Before launching a link (S10: a YouTube video; S10b: any link): what it aims at
    (`kind`: "youtube", "video", "audio", "document", "page"), its title, duration and the
    minutes it will count (`needs_extract`: a video longer than the maximum)."""
    settings = get_settings()
    vid = video.video_id(body.lien)
    try:
        if vid is not None:
            info, _ = await _video_info(vid, body, settings)
            return info.public()
        opened = await links.open_target(body.lien, settings)
        target = opened.target
        if target.kind == "media":
            return links.media_info(target, settings).public()
        if target.kind == "page":  # a video site with no text: said at once
            web.page_document(target.url, target.ctype, opened.text)
    except InputError as err:
        raise _refused(err) from err
    kind = links.kind_of(target)
    minutes = settings.lien_texte_forfait_min
    info = video.Info("", target.url, target.name, kind=kind, counted_minutes=minutes)
    return info.public()


@router.post("/lien", dependencies=[limit("lecture")])
async def read_link(body: Link) -> dict:
    """S10: a web page (fetched now: an error is shown in the form) or a YouTube video (summed
    up by Gemini, then read; in the background when `attendre` is false). S10b: any link: a
    document (downloaded now) or a video / audio file (downloaded and read in the background)."""
    settings = get_settings()
    vid = video.video_id(body.lien)
    if vid is None:
        try:
            opened = await links.open_target(body.lien, settings)
            doc = None
            if opened.target.kind != "media":
                doc = await links.document_of(opened, settings, body.pages)
        except InputError as err:
            raise _refused(err) from err
        if doc is not None:
            up = store.add(store.Upload(doc, store.fingerprint(opened.data or body.lien)))
            up.minutes = settings.lien_texte_forfait_min
            del opened
            return await _start(up, settings, body.attendre)
        return await _read_media(opened.target, body, settings)
    try:
        info, extract = await _video_info(vid, body, settings)
    except InputError as err:
        raise _refused(err) from err
    if info.needs_extract:
        message = (
            f"Cette vidéo dure plus de {settings.video_duree_max_min} minutes : "
            "choisis un extrait (début et fin)."
        )
        raise HTTPException(413, {"code": "duree_max", "message": message})
    up = store.add(store.Upload(None, store.fingerprint(vid)))
    spec, llm = _video_llm(settings)

    async def prepare() -> None:
        got = await video.read_video(
            vid,
            extract,
            title=info.title,
            duration=info.duration_s,
            spec=spec,
            llm=llm,
            cache=links.cache_of(settings),
            rules=links.rules_of(settings),
            lesson=f"lecture-{up.id}",
        )
        up.doc = got.doc
        up.minutes = got.counted_minutes
        up.pending_records = got.records

    return await _start(up, settings, body.attendre, prepare)


async def _read_media(target: web.Target, body: Link, settings: Settings) -> dict:
    """S10b: a video or audio file: downloaded, sent to Gemini, deleted, in the background."""
    up = store.add(store.Upload(None, store.fingerprint(target.url)))
    spec, llm = _video_llm(settings)

    async def prepare() -> None:
        got = await links.read_media_link(
            target,
            settings,
            spec=spec,
            llm=llm,
            start=body.debut,
            end=body.fin,
            lesson=f"lecture-{up.id}",
        )
        up.doc = got.doc
        up.minutes = got.counted_minutes
        up.pending_records = got.records

    return await _start(up, settings, body.attendre, prepare)


def _upload(key: str) -> store.Upload:
    up = store.get(key)
    if up is None:
        raise HTTPException(404, "Document inconnu ou expiré.")
    return up


FIGURE_FAILED = (
    "Je n'ai pas réussi à lire cette figure. Essaie une photo plus nette, ou continue sans."
)


@router.post("/{key}/figure", dependencies=[limit("lecture")])
async def add_figure(
    key: str,
    fichier: UploadFile = File(...),  # noqa: B008 - FastAPI form parameter
    exercice: int = Form(default=0, ge=0, le=19),
) -> dict:
    """S13k2: the figure a statement refers to, sent after the reading (it was not in the
    document). The figure is read alone (one call), its description joins the exercise and
    the exercise no longer misses a figure; nothing of the document is read again."""
    settings = get_settings()
    up = _upload(key)
    if up.result is None:
        raise HTTPException(409, {"code": "lecture", "message": "Le document est encore lu."})
    exercises = up.result.reading.exercises
    if exercice >= len(exercises):
        raise HTTPException(404, "Exercice inconnu.")
    max_bytes = settings.entree_taille_max_mo * 1024 * 1024
    data = await fichier.read(max_bytes + 1)
    name = (fichier.filename or "")[:120]
    await fichier.close()
    try:
        doc = await asyncio.to_thread(
            load, data, max_bytes=max_bytes, max_pages=2, ask_pages=2, name=name
        )
    except InputError as err:
        raise _refused(err) from err
    mark = store.fingerprint(data)
    del data
    try:
        figures, records = await read_figure(
            reader_for(settings), doc, exercises[exercice], lesson=f"lecture-{up.id}"
        )
    except ReadingError as err:
        log.warning("figure %s failed", mark)
        raise HTTPException(422, {"code": "figure", "message": FIGURE_FAILED}) from err
    ex = exercises[exercice]
    exercises[exercice] = ex.model_copy(
        update={"figures": [*ex.figures, *figures], "figures_manquantes": []}
    )
    up.extra_records += records
    log.info("figure %s read for reading %s: %d description(s)", mark, up.fingerprint, len(figures))
    return {"id": up.id, "exercice": exercice, "figures": len(figures)}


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
