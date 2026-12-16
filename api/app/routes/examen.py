"""E1: POST /examen, the page « Mon examen »: its subject and the important notions, at once.

Body: `lecture` (a course sent by POST /entree/lire with `examen=true`; nothing of it is read
here) and/or `demande` (what the student typed: « mon examen de maths sur les dérivées »).
With a course: one short call on the titles names the notions in French and the course
(E2; the code's titles when it fails; billed with the next lesson on this course, like the
notions of R3/R9); without a course: one short call (journaled under `examen-<id>`). Nothing
is generated before a notion's board is opened (POST /generation/fil with `examen`).

E2 (feedback 63): the text of each notion's pages is prepared by the code in the background
as soon as the notions are known, and again by POST /examen/preparer when a page kept in
« Mes tableaux » is opened again (no model): a board opened starts without a reading.

V1: the course's text is kept 30 days on the account (`entree/kept.py`): after the hour in
memory, the page and its boards take it again from there (404 only past those days).

B3: the page is a course (« Un cours »): its plan in chapters and notions is kept with the
account (`entree/espace.py`) and changed by the student (POST /examen/{id}/plan, no model);
the state of each notion (POST /examen/{id}/etat) and its small exercise answered (POST
/examen/{id}/exercice); GET /examen/cours lists the courses, GET /examen/{id} gives one (its
days, and those of its text, start again); POST /examen/importer takes a page made before B3.
"""

import asyncio
import logging
import uuid
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field

from app.accounts.garde import daily_cap, limit
from app.accounts.models import now
from app.config import get_settings
from app.entree import espace, kept, store
from app.entree.exam import (
    EXAM_MAX,
    NOTION_CHARS,
    chapter_notions,
    course_notions,
    exam_title,
    has_text,
    prepare,
)
from app.entree.reading import document_title
from app.routes.comptes import account_required, check_owner, owner_of, terms_required
from app.routes.entree import UNKNOWN, WAIT_MAX_S, notions_reader

log = logging.getLogger(__name__)

router = APIRouter(prefix="/examen", tags=["examen"], dependencies=[Depends(account_required)])

NO_NOTION = (
    "Je n'ai pas trouvé de notion à réviser. Dis-moi le chapitre de ton examen "
    "(« mon examen de maths sur les dérivées ») ou dépose ton cours."
)
_JOURNALING: set[asyncio.Task] = set()


class ExamBody(BaseModel):
    lecture: str | None = Field(default=None, max_length=24)
    demande: str = Field(default="", max_length=2000)


class PrepareBody(BaseModel):
    lecture: str = Field(min_length=1, max_length=24)
    notions: list[Annotated[str, Field(max_length=NOTION_CHARS)]] = Field(
        default_factory=list, max_length=espace.NOTIONS_MAX
    )


SPACE_ID = r"^x[0-9a-f]{11}$"
GONE_SPACE = "Ce cours n'existe pas, ou il a été effacé après 30 jours sans l'ouvrir."


class ImportBody(BaseModel):
    """A page « Mon examen » made before B3, kept in « Mes tableaux » only."""

    id: str = Field(pattern=SPACE_ID)
    titre: str = Field(default="", max_length=200)
    lecture: str | None = Field(default=None, max_length=24)
    notions: list[Annotated[str, Field(max_length=NOTION_CHARS)]] = Field(
        min_length=1, max_length=EXAM_MAX
    )
    etats: str = Field(default="", max_length=EXAM_MAX + 1)
    sessions: list[Annotated[str, Field(max_length=40)]] = Field(
        default_factory=list, max_length=EXAM_MAX + 1
    )


class StateBody(BaseModel):
    notion: str = Field(min_length=1, max_length=12)  # `n…`, or « blanc » (the mock exam)
    etat: Literal["e", "v"]
    session: str = Field(default="", max_length=40)


class ExerciseBody(BaseModel):
    notion: str = Field(min_length=1, max_length=12)


def start_preparing(up: store.Upload, notions: list[str]) -> asyncio.Task | None:
    """E2 (feedback 63): the pages and text of each notion (and of the mock exam), prepared in
    a thread (plain code, no model); a board opened meanwhile waits for it (a fraction of a
    second) or prepares its own notion."""
    if up.doc is None or not has_text(up.doc) or not notions:
        return None
    doc, known = up.doc, up.prepared

    async def run() -> None:
        up.prepared = await asyncio.to_thread(prepare, doc, list(notions), known)
        log.info(
            "exam course %s: %d notion(s) prepared in %.3f s (no model)",
            up.fingerprint,
            len(notions),
            up.prepared.seconds,
        )

    task = asyncio.get_running_loop().create_task(run())
    task.add_done_callback(lambda t: t.cancelled() or t.exception())
    up.prepare_task = task
    return task


def _journal(records: list, lesson: str) -> None:
    """The call of a page without course, journaled at once (no lesson takes it)."""
    if not records:
        return
    from app.routes.generation import journal_for  # here: generation imports the routes

    journal = journal_for(get_settings())

    async def write() -> None:
        for record in records:
            record.lesson = lesson
            await journal.add(record)

    task = asyncio.get_running_loop().create_task(write())
    _JOURNALING.add(task)
    task.add_done_callback(_JOURNALING.discard)


async def _read_title(up: store.Upload) -> str:
    try:
        result = await asyncio.wait_for(up.wait(), WAIT_MAX_S)
    except Exception:  # noqa: BLE001 - not read (yet): the request alone
        return ""
    return document_title(result.reading)


@router.post("", dependencies=[limit("lecture"), Depends(terms_required), Depends(daily_cap)])
async def exam_page(body: ExamBody, request: Request) -> dict:
    settings = get_settings()
    demande = body.demande.strip()
    page_id = "x" + uuid.uuid4().hex[:11]
    up = None
    if body.lecture:
        up = await kept.find(body.lecture, request)  # V1: its kept text after the hour
        if up is None:
            raise HTTPException(404, UNKNOWN)
        await check_owner(request, up.owner, UNKNOWN)
        up.exam = True
    if up is not None and has_text(up.doc):
        assert up.doc is not None
        found = await course_notions(up.doc, notions_reader(settings), lesson=f"lecture-{up.id}")
        up.extra_records += found.records  # billed with the first board opened
        title = exam_title(demande, up.doc, found.title)
        start_preparing(up, found.notions)
        kept.keep_later(up)  # V1: its text kept 30 days on the account
    else:
        if up is not None:  # E1: a photo or a scan, read whole: its title names the chapter
            demande = f"{demande} {await _read_title(up)}".strip()
        if not demande:
            raise HTTPException(422, {"code": "vide", "message": NO_NOTION})
        found = await chapter_notions(demande, notions_reader(settings), lesson=f"examen-{page_id}")
        _journal(found.records, f"examen-{page_id}")
        title = exam_title(body.demande)
        if title == exam_title("") and found.title:  # nothing but « mon examen » typed
            title = found.title
    if not found.notions:
        raise HTTPException(422, {"code": "aucune", "message": NO_NOTION})
    # B3: the plan in chapters (those of the short call, else one), kept with the account
    space = espace.Space(
        id=page_id,
        owner=await owner_of(request),
        lecture=up.id if up is not None else None,
        title=title,
        plan=espace.new_plan(espace.chapters_of(found.chapters, found.notions, title)),
        created_at=now(),
        updated_at=now(),
    )
    await espace.save(space)
    log.info("course %s: plan of %d notion(s) kept", page_id, len(found.notions))
    return {
        **space.public(),
        "notions": found.notions,
        "chemin": found.path,
        "appels": len(found.records),
    }


# --- B3: the course's plan and progress -------------------------------------------------------


@router.get("/cours")
async def my_courses(request: Request) -> dict:
    """The courses of this account (the most recently used first), for the home page."""
    spaces = await espace.mine(await owner_of(request))
    return {"cours": [s.public() for s in spaces]}


async def _space(space_id: str, request: Request) -> espace.Space:
    space = await espace.get(space_id, await owner_of(request))
    if space is None:
        raise HTTPException(404, GONE_SPACE)
    return space


async def _saved(space: espace.Space, plan: espace.Plan) -> dict:
    space.plan = plan
    await espace.save(space)
    return space.public()


@router.post("/importer", dependencies=[Depends(terms_required)])
async def import_page(body: ImportBody, request: Request) -> dict:
    """A page made before B3 (its notions and states in « Mes tableaux »): kept as a course of
    one chapter, no model. A page already kept is given as it is."""
    owner = await owner_of(request)
    found = await espace.get(body.id, owner)
    if found is not None:
        return found.public()
    lecture = body.lecture if body.lecture and body.lecture.isalnum() else None
    title = espace.clean(body.titre, 200) or "Mon cours"
    space = espace.Space(
        id=body.id,
        owner=owner,
        lecture=lecture,
        title=title,
        plan=espace.from_flat(title, body.notions, list(body.etats), body.sessions),
        created_at=now(),
        updated_at=now(),
    )
    try:
        await espace.save(space)
    except espace.PlanError as exc:  # the id of another account
        raise HTTPException(404, GONE_SPACE) from exc
    return space.public()


@router.get("/{space_id}")
async def get_course(space_id: str, request: Request) -> dict:
    return (await _space(space_id, request)).public()


@router.post("/{space_id}/plan", dependencies=[Depends(terms_required)])
async def change_plan(space_id: str, body: espace.Change, request: Request) -> dict:
    """One change of the plan: rename, move, remove, add a notion by a sentence (no model)."""
    space = await _space(space_id, request)
    try:
        plan = espace.apply(space.plan, body)
    except espace.PlanError as exc:
        raise HTTPException(422, {"code": "plan", "message": str(exc)}) from exc
    return await _saved(space, plan)


@router.post("/{space_id}/etat")
async def notion_state(space_id: str, body: StateBody, request: Request) -> dict:
    """A notion's board opened (« En cours », its lesson) or finished (« Vue »)."""
    space = await _space(space_id, request)
    try:
        plan = espace.mark(space.plan, body.notion, body.etat, body.session)
    except espace.PlanError as exc:
        raise HTTPException(404, str(exc)) from exc
    return await _saved(space, plan)


@router.post("/{space_id}/exercice")
async def exercise_answered(space_id: str, body: ExerciseBody, request: Request) -> dict:
    """The small exercise after a notion answered (or skipped): not proposed again."""
    space = await _space(space_id, request)
    try:
        plan = espace.exercise_done(space.plan, body.notion)
    except espace.PlanError as exc:
        raise HTTPException(404, str(exc)) from exc
    return await _saved(space, plan)


@router.post("/preparer", dependencies=[Depends(terms_required)])
async def prepare_page(body: PrepareBody, request: Request) -> dict:
    """E2 (feedback 63): a page kept in « Mes tableaux » opened again: the text of its notions
    prepared in the background (no model, nothing billed); 404 when the course is no longer
    on the API (the page says so, its boards follow the curriculum)."""
    up = await kept.find(body.lecture, request)  # V1: its kept text after the hour
    if up is None:
        raise HTTPException(404, UNKNOWN)
    await check_owner(request, up.owner, UNKNOWN)
    task = start_preparing(up, [n for n in body.notions if n.strip()])
    return {"lecture": up.id, "prepare": task is not None}
