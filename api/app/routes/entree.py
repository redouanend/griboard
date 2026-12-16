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
import contextlib
import copy
import logging
import time
from collections.abc import Awaitable, Callable

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import Response
from pydantic import BaseModel, Field

from app.accounts import garde
from app.accounts.garde import limit
from app.config import Settings, get_settings
from app.entree import links, store, video, web
from app.entree.exam import has_text, part_text
from app.entree.files import InputError, load, render_pages
from app.entree.notion_find import find_notion
from app.entree.notions import name_notions
from app.entree.office import TEXT_MAX, plain
from app.entree.reading import Reader, Reading, ReadingError, ReadResult, read_figure
from app.entree.scan import (
    TEXT_KINDS,
    _plain,
    find_exercises,
    first_pages,
    notion_of,
    outline,
    outline_candidates,
    subset,
)
from app.providers.llm import LLMProvider, get_llm
from app.providers.registry import ModelSpec, get_registry
from app.routes.comptes import account_required, check_owner, owner_of

# B0g (review B0, I7): every reading needs a signed-in account (app/routes/comptes.py)
UNKNOWN = "Document inconnu ou expiré."


async def owner_required(request: Request) -> None:
    """C1 (review M1): a reading is read only by the account that sent it (404 otherwise)."""
    key = request.path_params.get("key")
    if key is None:
        return
    up = store.get(str(key))
    if up is not None:
        await check_owner(request, up.owner, UNKNOWN)


router = APIRouter(
    prefix="/entree",
    tags=["entree"],
    # SEC1: past the daily cap, no reading (a model or a download paid) is started
    dependencies=[Depends(account_required), Depends(owner_required), Depends(garde.daily_cap)],
)


async def _add(request: Request, up: store.Upload) -> store.Upload:
    """C1: a new upload, with its owner."""
    up.owner = await owner_of(request)
    return store.add(up)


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


def notions_reader(settings: Settings) -> Reader:
    """R3: the model that names the notions of a course: the exchange model (ROLE_ECHANGES,
    a short call), through the same adaptation module as the reading."""
    override = settings.llm_provider.strip().lower()

    def llm_for(spec: ModelSpec):
        return get_llm(provider=spec.provider if override == "registre" else override)

    return Reader(get_registry(settings).get(settings.role_echanges), None, llm_for)


PART_MIN_PAGES = 6  # D1: a longer document with text is read in parts (a notion, an exercise)
WAIT_MAX_S = 20.0  # D1: GET /entree/{id}?attendre=1 waits at most this long


def choices(up: store.Upload) -> list[dict]:
    """D1: the exercises the student chooses from (the card « J'ai trouvé N exercices »),
    before any lesson: found by the code (nothing read yet) or by the reading. One: []."""
    if up.found:
        return [f.public(i) for i, f in enumerate(up.found)]
    if up.result is None or len(up.result.reading.exercises) < 2:
        return []
    return [
        {"index": i, "title": ex.title, "start": ex.statement[:180], "number": ex.number}
        for i, ex in enumerate(up.result.reading.exercises)
    ]


def public(up: store.Upload) -> dict:
    """What the student's page gets: the exercises (text read), never the file. D1: `apercu`,
    the exercises found by the code (the student chooses, then only that part is read)."""
    out: dict = {"id": up.id, "status": "en_cours", "notion": up.notion}
    if up.error:
        return out | {"status": "echec", "detail": up.error}
    result = up.result
    doc = up.doc
    if result is None and up.deferred:
        return out | {
            "status": "apercu",
            "exercises": [],
            "choix": choices(up),
            "pages": len(doc.pages) if doc else 0,
            "thumbnail": bool(up.thumbnail),
            "kind": doc.kind if doc else "",
            "name": doc.name if doc else "",
        }
    if result is None:
        return out
    return out | {
        "choix": choices(up),
        "status": "lu",
        "exercises": [
            ex.model_dump(exclude={"correction", "rappel"}) for ex in result.reading.exercises
        ],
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


def shown_pages(up: store.Upload, result: ReadResult) -> list[int]:
    """D1: the pages drawn for the pin « Ton énoncé »: those of each exercise (two at most
    each), else the first pages of the part read (a notion of a course)."""
    out: list[int] = []
    for ex in result.reading.exercises:
        out += [n for n in ex.pages[:2] if n not in out]
    if not out:
        out = list(up.part[:3])
    return out


async def _read(
    up: store.Upload, reader: Reader, prepare: Prepare | None = None, pages: tuple[int, ...] = ()
) -> ReadResult:
    t0 = time.monotonic()

    def mine() -> bool:
        """C1 (I3): this reading is still the one asked (a part asked since replaced it)."""
        return up.task is None or up.task is asyncio.current_task()

    try:
        if prepare is not None:  # S10: a video is summed up first (Gemini), then read
            await prepare()
        assert up.doc is not None
        doc = subset(up.doc, list(pages)) if pages else up.doc  # D1: a part only
        result = await reader.read(doc, lesson=f"lecture-{up.id}")
        if not mine():
            raise asyncio.CancelledError
        result.records[:0] = up.pending_records
        up.pending_records = []
        if up.doc is not None and up.doc.source:  # D1: the exercise's pages for the pin
            wanted = [n for n in shown_pages(up, result) if n not in up.page_images]
            if wanted:
                # R4 (night test, point 42): drawn beside the lesson, never before it (the
                # pin asks for them later, `page_image` waits for them)
                up.pages_coming |= set(wanted)
                up.render_task = draw_pages(up, copy.copy(up.doc), wanted)
    except InputError as err:  # S10: the video could not be watched: its own message
        if mine():
            up.error = str(err)
        log.warning("video %s failed (%s)", up.fingerprint, err.code)
        raise ReadingError(err.code) from err
    except ReadingError as err:
        if mine():
            up.error = READ_FAILED
        log.warning("reading %s failed (%s)", up.fingerprint, err)
        journal_unbilled(up, [*up.pending_records, *err.records])  # C1 (review M4)
        up.pending_records = []
        raise
    except asyncio.CancelledError:
        if mine():
            up.error = READ_FAILED
        raise
    if not mine():  # C1 (I3): an old part finished last: never written over the new one
        raise asyncio.CancelledError
    up.read_s = round(time.monotonic() - t0, 1)
    up.done(result)
    log.info(
        "reading %s: %d exercise(s), %d page(s) read, %.1f s, escalated=%s, cost=%.5f",
        up.fingerprint,
        len(result.reading.exercises),
        len(pages) or (len(up.doc.pages) if up.doc else 0),
        up.read_s,
        result.escalated,
        result.cost_usd,
    )
    return result


PAGES_WAIT_S = 15.0  # R4: GET /entree/{id}/page/{n} waits at most this long for the drawing


def draw_pages(up: store.Upload, doc, wanted: list[int]) -> asyncio.Task:
    """R4: the pages of the pin drawn in the background (`doc`: a copy that keeps the PDF bytes
    even once the reading lets them go)."""

    async def run() -> None:
        images = await asyncio.to_thread(render_pages, doc, wanted)
        up.page_images |= images

    task = asyncio.create_task(run())
    task.add_done_callback(lambda t: t.cancelled() or t.exception())
    return task


def journal_unbilled(up: store.Upload, records: list) -> None:
    """C1 (review M4): calls of a reading that no lesson took (failed, replaced by another
    part, dropped): journaled under `lecture-<id>`, so /admin and the costs see them."""
    if not records:
        return
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        return
    from app.routes.generation import journal_for  # here: generation imports this module

    journal = journal_for(get_settings())

    async def write() -> None:
        for record in records:
            await journal.add(record)

    task = loop.create_task(write())
    _JOURNALING.add(task)
    task.add_done_callback(_JOURNALING.discard)
    log.info(
        "reading %s: %d call(s) without lesson journaled (%.5f $)",
        up.fingerprint,
        len(records),
        sum(getattr(r, "cost_usd", 0.0) for r in records),
    )


_JOURNALING: set[asyncio.Task] = set()
store.UNBILLED = journal_unbilled


def _refused(err: InputError) -> HTTPException:
    return HTTPException(err.status, {"code": err.code, "message": str(err)})


def split_notion(up: store.Upload, settings: Settings, pages: list[int]) -> tuple[list, list]:
    """C4: a notion's pages as (first pages, rest): the lesson starts once the first ones are
    read, the rest is read at the same time (LECTURE_PREMIERES_PAGES; 0: all at once)."""
    if up.doc is None or not pages:
        return list(pages), []
    names = [up.notion, up.notion_term]
    first = first_pages(up.doc, names, list(pages), settings.lecture_premieres_pages)
    return first, [n for n in pages if n not in first]


def read_rest(up: store.Upload, settings: Settings, rest: list[int]) -> None:
    """C4: the rest of a notion's part, read beside its first pages (the start never waits for
    it); [] drops a rest asked before (another part)."""
    if up.rest_task is not None and not up.rest_task.done():
        up.rest_task.cancel()
    if up.rest_result is not None and not up.rest_billed:  # C1 (M4): no lesson took it
        journal_unbilled(up, list(up.rest_result.records))
    up.rest_pages, up.rest_result, up.rest_billed, up.rest_task = tuple(rest), None, False, None
    if not rest or up.doc is None:
        return
    doc = subset(up.doc, rest)  # page copies: kept when the first part lets its images go
    reader = reader_for(settings)

    async def run() -> ReadResult:
        t0 = time.monotonic()
        try:
            result = await reader.read(doc, lesson=f"lecture-{up.id}")
        except ReadingError as err:
            journal_unbilled(up, list(err.records))
            raise
        up.rest_result = result
        log.info(
            "reading %s: rest of the notion, %d page(s), %.1f s",
            up.fingerprint,
            len(rest),
            time.monotonic() - t0,
        )
        return result

    up.rest_task = asyncio.create_task(run())
    up.rest_task.add_done_callback(lambda t: t.cancelled() or t.exception())


def read_part(up: store.Upload, settings: Settings, pages: list[int], notion: bool = False) -> None:
    """D1: reads a part of a document kept whole (the pages of an exercise or of a notion);
    the same part already read or being read is not read again. C4: a notion's part is read
    in two (`split_notion`): its first pages, then the rest at the same time."""
    key = tuple(pages)
    if up.part == key and (up.result is not None or (up.task and not up.task.done())):
        return
    if up.task is not None and not up.task.done():
        up.task.cancel()  # C1 (I3): the part asked before is no longer wanted
    store.unbilled(up, extra=False)  # C1 (review M4): the part read before, if no lesson took it
    first, rest = split_notion(up, settings, list(pages)) if notion else (list(pages), [])
    raw = raw_start(up, settings, first) if notion else ""
    if raw:  # R11 (feedback 75): the lesson starts on the text, the model reads all beside it
        read_rest(up, settings, list(pages))
        up.part = key
        up.raw_start = tuple(first)
        _raw_result(up, raw)
        log.info(
            "reading %s: start on the text of %d page(s), the model reads %d page(s) beside",
            up.fingerprint,
            len(first),
            len(pages),
        )
        return
    up.raw_start = ()
    read_rest(up, settings, rest)
    up.part = key
    up.result = None
    up.error = ""
    up.billed = False  # this part's calls join the next lesson
    up.task = asyncio.create_task(_read(up, reader_for(settings), None, tuple(first)))
    up.task.add_done_callback(lambda t: t.cancelled() or t.exception())


def raw_start(up: store.Upload, settings: Settings, first: list[int]) -> str:
    """R11: the text the code extracted from the first pages of a notion, when it is enough to
    start on (a text layer, `LECTURE_TEXTE_BRUT_MIN` characters at least); "" otherwise (a
    scanned document, a photo: the model reads first, as before)."""
    if not settings.lecture_texte_brut or not first or not has_text(up.doc):
        return ""
    assert up.doc is not None
    text = part_text(up.doc, first)
    return text if len(text.strip()) >= settings.lecture_texte_brut_min else ""


def _raw_result(up: store.Upload, text: str) -> None:
    """R11: the part given as the text extracted (no model, no wait); its pages drawn for the
    pin beside the lesson, as after a reading."""
    up.task = None
    up.error = ""
    up.billed = False
    up.read_s = 0.0
    result = ReadResult(Reading(text=text, title=up.notion), [])
    if up.doc is not None and up.doc.source:
        wanted = [n for n in list(up.part)[:3] if n not in up.page_images]
        if wanted:
            up.pages_coming |= set(wanted)
            up.render_task = draw_pages(up, copy.copy(up.doc), wanted)
    up.done(result)


def text_part(
    up: store.Upload, pages: list[int], text: str, seconds: float = 0.0, title: str = ""
) -> None:
    """E2 (feedback 63): a part of a course « Mon examen » taken from the text the code
    extracted (prepared when the page opened): no model, no wait; the pages of the pin are
    drawn beside the lesson as after a reading."""
    if up.task is not None and not up.task.done():
        up.task.cancel()
    store.unbilled(up, extra=False)  # the part read before, if no lesson took it
    up.task = None
    up.part = tuple(pages)
    up.raw_start = ()
    up.error = ""
    up.billed = False
    up.read_s = round(seconds, 1)
    result = ReadResult(Reading(text=text, title=title or up.notion), [])
    if up.doc is not None and up.doc.source:
        wanted = [n for n in list(up.part)[:3] if n not in up.page_images]
        if wanted:
            up.pages_coming |= set(wanted)
            up.render_task = draw_pages(up, copy.copy(up.doc), wanted)
    up.done(result)
    log.info("exam course %s: %d page(s) taken as text, no reading", up.fingerprint, len(pages))


OUTLINE_WAIT_S = 4.0  # R3: the naming of the notions, waited for at most after the reading


def set_outline(up: store.Upload, settings: Settings, notion: str, pages: list[int]) -> None:
    """D1 / R3: the other notions of the course: the code's titles at once, then the exchange
    model picks the real notions among them and names them in French (`notions.py`), while
    the part is read. Its call joins the next lesson."""
    assert up.doc is not None
    doc = up.doc
    up.outline = outline(doc, notion, pages)
    titles = outline_candidates(doc, notion)
    asked = up.notion  # R9: `notion` may carry the course's name too
    if up.outline_task is not None and not up.outline_task.done():
        up.outline_task.cancel()
    up.outline_task = None
    if not titles:
        return

    async def run() -> None:
        found, records = await name_notions(
            notions_reader(settings), doc, notion, titles, lesson=f"lecture-{up.id}"
        )
        up.extra_records += records
        if found and up.notion in (notion, asked):
            up.outline = found

    up.outline_task = asyncio.create_task(run())
    up.outline_task.add_done_callback(lambda t: t.cancelled() or t.exception())


async def outline_ready(up: store.Upload) -> None:
    """R3: the notions named, waited for OUTLINE_WAIT_S at most (the code's titles otherwise)."""
    task = up.outline_task
    if task is None or task.done():
        return
    with contextlib.suppress(Exception):
        await asyncio.wait_for(asyncio.shield(task), OUTLINE_WAIT_S)


def course_notion(notion: str, term: str) -> str:
    """R9: the notion with the course's own name for it (« forêts aléatoires (Random forests) »),
    so the end card and its pages see both names."""
    if not term or _plain(term) == _plain(notion):
        return notion
    return f"{notion} ({term})"


async def locate_notion(up: store.Upload, settings: Settings, notion: str) -> list[int]:
    """R9 (feedback 58): the pages of a notion named by the request, found by the code, the
    lexicon or a short call to the exchange model on the course's titles (`notion_find`);
    the call joins the next lesson, the path and its duration are kept for the start log."""
    assert up.doc is not None
    found = await find_notion(up.doc, notion, notions_reader(settings), lesson=f"lecture-{up.id}")
    up.extra_records += found.records
    up.notion_term, up.notion_path, up.notion_s = found.term, found.path, found.seconds
    return found.pages


async def plan_parts(
    up: store.Upload, demande: str, attendre: bool, settings: Settings | None = None
) -> tuple[int, ...] | None:
    """D1: how a long document with text is read. A request naming a notion: only the pages
    about it (the course runs and the page before each); numbered exercises found by the code
    (and the student does not wait): nothing yet, the choice comes first (`()`); else the
    whole document (None)."""
    doc = up.doc
    up.demande = demande
    if doc is None or doc.kind not in TEXT_KINDS or len(doc.pages) <= PART_MIN_PAGES:
        return None
    notion = notion_of(demande)
    if notion:
        settings = settings or get_settings()
        pages = await locate_notion(up, settings, notion)
        if not pages:
            return None
        up.notion, up.partial = notion, True
        set_outline(up, settings, course_notion(notion, up.notion_term), pages)
        return tuple(pages)
    if not attendre:
        found = find_exercises(doc)
        if len(found) >= 2:
            up.found, up.partial = found, True
            return ()
    return None


async def _start(
    up: store.Upload,
    settings: Settings,
    attendre: bool,
    prepare: Prepare | None = None,
    demande: str = "",
) -> dict:
    part = await plan_parts(up, demande, attendre, settings) if prepare is None else None
    if part == ():  # D1: the choice first, nothing read before it
        log.info("reading %s: %d exercise(s) found by the code", up.fingerprint, len(up.found))
        return public(up)
    up.part = part or ()
    first, rest = list(up.part), []
    if part and up.notion:  # C4: a notion's first pages first, the rest at the same time
        first, rest = split_notion(up, settings, list(part))
        raw = raw_start(up, settings, first) if prepare is None else ""
        if raw:  # R11 (feedback 75): the start on the text, the model reads all beside it
            read_rest(up, settings, list(part))
            up.raw_start = tuple(first)
            _raw_result(up, raw)
            log.info("reading %s: start on the text of %d page(s)", up.fingerprint, len(first))
            return public(up)
    up.raw_start = ()
    read_rest(up, settings, rest)
    up.task = asyncio.create_task(_read(up, reader_for(settings), prepare, tuple(first)))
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
    request: Request,
    fichier: UploadFile | None = File(default=None),  # noqa: B008 - FastAPI form parameter
    texte: str = Form(default="", max_length=TEXT_MAX + 2000),
    pages: str = Form(default="", max_length=60),
    attendre: bool = Form(default=True),
    demande: str = Form(default="", max_length=2000),  # D1: what the student typed with it
    examen: bool = Form(default=False),  # E1: the course of a page « Mon examen »
) -> dict:
    """A file, or (S10) a pasted text: a page or a video transcription we could not open.
    D1: `demande` (« c'est quoi le bagging ? ») lets a long course be read in parts."""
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
    up = await _add(request, store.Upload(doc, store.fingerprint(data)))
    up.minutes = settings.lien_texte_forfait_min  # S10b: a text counts its flat time (0)
    del data
    if examen:
        return await exam_upload(up, settings, attendre)
    return await _start(up, settings, attendre, demande=demande)


async def exam_upload(up: store.Upload, settings: Settings, attendre: bool) -> dict:
    """E1: the course of a page « Mon examen ». With text: nothing is read now (each notion's
    pages are read when its board is opened); a photo or a scan: read whole, as before."""
    up.exam = True
    if has_text(up.doc):
        up.partial = True
        log.info("exam course %s: %d page(s), nothing read yet", up.fingerprint, len(up.doc.pages))
        return public(up)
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
async def read_link(body: Link, request: Request) -> dict:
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
            up = await _add(request, store.Upload(doc, store.fingerprint(opened.data or body.lien)))
            up.minutes = settings.lien_texte_forfait_min
            del opened
            return await _start(up, settings, body.attendre)
        return await _read_media(opened.target, body, settings, request)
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
    up = await _add(request, store.Upload(None, store.fingerprint(vid)))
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


async def _read_media(target: web.Target, body: Link, settings: Settings, request: Request) -> dict:
    """S10b: a video or audio file: downloaded, sent to Gemini, deleted, in the background."""
    up = await _add(request, store.Upload(None, store.fingerprint(target.url)))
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
        raise HTTPException(404, UNKNOWN)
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
async def reading_state(key: str, attendre: bool = False) -> dict:
    """The state of a reading; D1: `attendre`, waits (WAIT_MAX_S at most) for its end, so the
    student's page knows the exercises before any lesson starts."""
    up = _upload(key)
    # R6 (point 47): a notion named by the typed request is never a choice: the page starts
    # the lesson at once (the tutor says hello while the pages of the notion are read)
    if attendre and not up.notion and up.task is not None and not up.task.done():
        with contextlib.suppress(Exception):
            await asyncio.wait_for(asyncio.shield(up.task), WAIT_MAX_S)
    return public(up)


@router.get("/{key}/page/{number}")
async def page_image(key: str, number: int) -> Response:
    """D1: a page of the exercise (the pin « Ton énoncé », opened in large). R4: drawn after
    the reading, in the background: waited for here."""
    up = _upload(key)
    task = up.render_task
    if number not in up.page_images and task is not None and not task.done():
        with contextlib.suppress(Exception):
            await asyncio.wait_for(asyncio.shield(task), PAGES_WAIT_S)
    image = up.page_images.get(number)
    if not image:
        raise HTTPException(404, "Pas d'image de cette page.")
    return Response(
        image, media_type="image/jpeg", headers={"cache-control": "private, max-age=3600"}
    )


@router.get("/{key}/vignette")
async def thumbnail(key: str) -> Response:
    up = _upload(key)
    if not up.thumbnail:
        raise HTTPException(404, "Pas de vignette.")
    return Response(
        up.thumbnail, media_type="image/jpeg", headers={"cache-control": "private, max-age=3600"}
    )
