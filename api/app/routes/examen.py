"""E1: POST /examen, the page « Mon examen »: its subject and the important notions, at once.

Body: `lecture` (a course sent by POST /entree/lire with `examen=true`; nothing of it is read
here) and/or `demande` (what the student typed: « mon examen de maths sur les dérivées »).
With a course: the notions found by the code, one short call only when it finds too few
(billed with the next lesson on this course, like the notions of R3/R9); without a course:
one short call (journaled under `examen-<id>`). Nothing is generated before a notion's
board is opened (POST /generation/fil with `examen`).
"""

import asyncio
import logging
import uuid

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field

from app.accounts.garde import limit
from app.config import get_settings
from app.entree import store
from app.entree.exam import chapter_notions, course_notions, exam_title, has_text
from app.entree.reading import document_title
from app.routes.comptes import account_required, check_owner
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


@router.post("", dependencies=[limit("lecture")])
async def exam_page(body: ExamBody, request: Request) -> dict:
    settings = get_settings()
    demande = body.demande.strip()
    page_id = "x" + uuid.uuid4().hex[:11]
    up = None
    if body.lecture:
        up = store.get(body.lecture)
        if up is None:
            raise HTTPException(404, UNKNOWN)
        await check_owner(request, up.owner, UNKNOWN)
        up.exam = True
    if up is not None and has_text(up.doc):
        assert up.doc is not None
        found = await course_notions(up.doc, notions_reader(settings), lesson=f"lecture-{up.id}")
        up.extra_records += found.records  # billed with the first board opened
        title = exam_title(demande, up.doc)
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
    return {
        "id": page_id,
        "titre": title,
        "notions": found.notions,
        "chemin": found.path,
        "appels": len(found.records),
        "lecture": up.id if up is not None else None,
    }
