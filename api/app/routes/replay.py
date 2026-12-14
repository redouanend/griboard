"""B2 (DECISIONS 11/12 03 h 10): share the replay of a board, with its voice.

- POST   /tableaux/{board}/replay: the student shares a board of « Mes tableaux » (signed in,
  CSRF): the browser sends its copy of the lesson; the snapshot is made without any call
  (app/replay.py) and kept; the same board shared again keeps its link (its content and
  preview updated);
- GET    /tableaux/replays: the boards of the student shared, with their link;
- DELETE /tableaux/{board}/replay: « Arrêter le partage »: the row is deleted, the link dead;
- GET    /replay/{token}: public, what the page plays (title, steps, voices from the cache,
  the questions only when the student asked for them); never the student, never a document;
- GET    /replay/{token}/apercu.jpg: public, the preview of the board for the social networks.

An unknown or stopped link: 404 (the same answer: a token says nothing).
"""

import base64
import binascii
import json
import re
from typing import Annotated, Any

from fastapi import APIRouter, Body, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel, Field
from sqlalchemy import select

from app import replay as rp
from app.accounts.models import Board, Replay, now
from app.config import get_settings
from app.providers.voices import get_voices
from app.routes.comptes import Db, Who, check_csrf, need

router = APIRouter(tags=["replay"])

UNKNOWN = "Ce replay n'existe pas ou n'est plus partagé."
NO_BOARD = "Tableau introuvable."
MAX_BODY = 2 * 1024 * 1024


class QuestionIn(BaseModel):
    after: str = Field(max_length=40)
    text: str = Field(max_length=2000)


class ShareIn(BaseModel):
    lecon: dict[str, Any]
    fil: dict[str, Any] | None = None
    voix: str = Field(default="", max_length=48)
    tuteur: str = Field(default="", max_length=40)
    inclure_questions: bool = False
    questions: list[QuestionIn] = Field(default_factory=list, max_length=200)
    apercu: str = Field(default="", max_length=600_000)  # a JPEG, base64


def _link(token: str) -> str:
    return f"/replay/{token}"


def _out(row: Replay) -> dict[str, Any]:
    return {
        "token": row.token,
        "lien": _link(row.token),
        "questions": row.questions,
        "apercu": row.preview is not None,
        "le": row.updated_at.isoformat() if row.updated_at else None,
    }


def _preview(raw: str) -> bytes | None:
    if not raw:
        return None
    try:
        data = base64.b64decode(raw.split(",", 1)[-1], validate=True)
    except (binascii.Error, ValueError):
        return None
    return data if rp.is_jpeg(data) and len(data) <= rp.MAX_PREVIEW else None


def _voices_and_pace(body: ShareIn) -> tuple[list, dict | None, dict]:
    from app.routes.generation import tutor_voice, voice_cache, voice_chain
    from app.voice.tutors import get_tutors

    settings = get_settings()
    voices = get_voices(settings)
    tutor = get_tutors(settings).get(body.tuteur or None)
    first = [body.voix] if body.voix else []
    if tutor is not None:
        # SV3: the voice the lesson really spoke (a cut provider gives way), then its backups
        spec, chain = voice_chain(settings, tutor_voice(settings, tutor), tutor)
        first += [spec.name, *(b.name for b in chain), tutor_voice(settings, tutor)]
    first.append(settings.voix_lecon)
    pauses = {
        "pause": settings.voix_pause_s,
        "step_pause": settings.voix_pause_etape_s,
        "linked": settings.voix_pause_liee_s,
        "definition": settings.voix_pause_definition_s,
        "before": settings.voix_pause_avant_s,
    }
    rhythm = dict(tutor.rhythm) if tutor is not None else None
    return rp.voice_order(voices, first), rhythm, {"cache": voice_cache(settings), **pauses}


@router.post("/tableaux/{board_id}/replay")
async def share(
    request: Request, db: Db, who: Who, board_id: str, body: Annotated[ShareIn, Body()]
) -> JSONResponse:
    check_csrf(request, who)
    student = need(who)
    length = request.headers.get("content-length")
    if length and length.isdigit() and int(length) > MAX_BODY:
        raise HTTPException(413, "Ce tableau est trop long pour être partagé.")
    board = await db.get(Board, (student.id, board_id[:40]))
    if board is None:
        raise HTTPException(404, NO_BOARD)
    specs, rhythm, extra = _voices_and_pace(body)
    cache = extra.pop("cache")
    asked = [q.model_dump() for q in body.questions] if body.inclure_questions else None
    names = [student.display_name or ""]
    try:
        content = await run_in_threadpool(
            lambda: rp.snapshot(
                body.lecon,
                names=names,
                specs=specs,
                cache=cache,
                questions=asked,
                fil=body.fil,
                rhythm=rhythm,
                pauses=extra,
            )
        )
    except rp.ReplayInvalid as err:
        raise HTTPException(422, str(err)) from None
    title = str(content["scenario"]["header"].get("title", ""))[:120] or board.title
    preview = _preview(body.apercu)
    row = await db.scalar(
        select(Replay).where(Replay.student_id == student.id, Replay.board_id == board.id)
    )
    if row is None:
        row = Replay(token=rp.new_token(), student_id=student.id, board_id=board.id)
        db.add(row)
    row.title = title
    row.questions = body.inclure_questions
    row.content = json.dumps(content, ensure_ascii=False)
    if preview is not None:
        row.preview = preview
    row.updated_at = now()
    await db.commit()
    return JSONResponse(_out(row))


@router.get("/tableaux/replays")
async def mine(db: Db, who: Who) -> JSONResponse:
    student = need(who)
    rows = (await db.scalars(select(Replay).where(Replay.student_id == student.id))).all()
    return JSONResponse({"replays": {r.board_id: _out(r) for r in rows}})


@router.delete("/tableaux/{board_id}/replay")
async def stop(request: Request, db: Db, who: Who, board_id: str) -> JSONResponse:
    check_csrf(request, who)
    student = need(who)
    rows = (
        await db.scalars(
            select(Replay).where(Replay.student_id == student.id, Replay.board_id == board_id)
        )
    ).all()
    for row in rows:
        await db.delete(row)
    await db.commit()
    return JSONResponse({"arrete": bool(rows)})


async def _shared(db: Any, token: str) -> Replay:
    if not re.fullmatch(rp.TOKEN, token):
        raise HTTPException(404, UNKNOWN)
    row = await db.get(Replay, token)
    if row is None:
        raise HTTPException(404, UNKNOWN)
    return row


@router.get("/replay/{token}")
async def public(db: Db, token: str, vue: bool = False) -> JSONResponse:
    """`?vue=1`: a visit of the page (counted); without it, the title of the page's metadata."""
    row = await _shared(db, token)
    content = json.loads(row.content)
    if vue:
        row.views = (row.views or 0) + 1
        await db.commit()
    out = {
        "titre": row.title,
        "apercu": f"/api/replay/{token}/apercu.jpg" if row.preview is not None else None,
        **content,
    }
    if not row.questions:
        out.pop("questions", None)
    return JSONResponse(out, headers={"Cache-Control": "no-store", "X-Robots-Tag": "noindex"})


@router.get("/replay/{token}/apercu.jpg", response_model=None)
async def preview(db: Db, token: str) -> Response:
    row = await _shared(db, token)
    if row.preview is None:
        raise HTTPException(404, UNKNOWN)
    return Response(row.preview, media_type="image/jpeg", headers={"Cache-Control": "no-cache"})
