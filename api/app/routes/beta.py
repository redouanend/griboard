"""BETA1: noting remarks during the lesson, without hiding the board.

- GET /beta: what the site shows for the beta (`remarques`: the « Remarque » button, setting
  BETA_REMARQUES; read at each lesson, so it is removed without a rebuild);
- POST /remarques: a remark (the student's text, 2000 characters at most, and where it was
  written: lesson, step, beat, moment, tutor, mode, browser, screen size; no capture); an
  account is needed, REMARQUES_PAR_HEURE per hour at most; no e-mail per remark (one recap a
  day, app/accounts/remarques.py);
- GET /admin/remarques: the last remarks, the most recent first, with the link of the replay of
  the lesson when the student shared it (ADMIN_EMAILS only).

The text of a remark is a datum: never sent to a model, escaped in the recap.
"""

import secrets
from datetime import timedelta
from typing import Any

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from sqlalchemy import func, select

from app.accounts.models import BetaRemark, Replay, Student, aware, now
from app.config import get_settings
from app.routes.comptes import Db, Who, check_csrf, need
from app.routes.temps import admins

router = APIRouter(tags=["beta"])

TOO_MANY = "Tu as envoyé beaucoup de remarques : réessaie dans une heure."
CLOSED = "Les remarques de la bêta sont fermées."
EMPTY = "Écris ta remarque."
ADMIN_LIST = 200


@router.get("/beta")
async def beta() -> JSONResponse:
    return JSONResponse({"remarques": bool(get_settings().beta_remarques)})


class RemarkIn(BaseModel):
    texte: str = Field(max_length=2000)
    lecon: str = Field(default="", max_length=64)
    tableau: str = Field(default="", max_length=120)
    etape: str = Field(default="", max_length=40)
    temps: int | None = Field(default=None, ge=0, le=10_000)
    partie: str = Field(default="", max_length=16)
    moment: float | None = Field(default=None, ge=0, le=100_000)
    tuteur: str = Field(default="", max_length=40)
    mode: str = Field(default="", max_length=40)
    navigateur: str = Field(default="", max_length=300)
    ecran: str = Field(default="", max_length=20)


@router.post("/remarques")
async def send_remark(request: Request, db: Db, who: Who, body: RemarkIn) -> JSONResponse:
    check_csrf(request, who)
    student = need(who)
    settings = get_settings()
    if not settings.beta_remarques:
        return JSONResponse({"detail": CLOSED, "code": "ferme"}, status_code=404)
    text = body.texte.strip()
    if not text:
        raise HTTPException(422, EMPTY)
    since = now() - timedelta(hours=1)
    sent = await db.scalar(
        select(func.count())
        .select_from(BetaRemark)
        .where(BetaRemark.student_id == student.id, BetaRemark.created_at >= since)
    )
    if (sent or 0) >= settings.remarques_par_heure:
        return JSONResponse({"detail": TOO_MANY, "code": "trop"}, status_code=429)
    remark = BetaRemark(
        id=secrets.token_hex(16),
        student_id=student.id,
        text=text,
        lesson=body.lecon.strip(),
        board=body.tableau.strip(),
        step=body.etape.strip(),
        beat=body.temps,
        part=body.partie.strip(),
        at_s=round(body.moment, 1) if body.moment is not None else None,
        tutor=body.tuteur.strip(),
        mode=body.mode.strip(),
        browser=body.navigateur.strip(),
        screen=body.ecran.strip(),
        created_at=now(),
    )
    db.add(remark)
    await db.commit()
    return JSONResponse({"envoye": True})


def remark_out(r: BetaRemark) -> dict[str, Any]:
    """A remark as the export of the account and /admin give it."""
    return {
        "le": aware(r.created_at).isoformat(),
        "texte": r.text,
        "lecon": r.lesson,
        "tableau": r.board,
        "etape": r.step,
        "temps": r.beat,
        "partie": r.part,
        "moment": r.at_s,
        "tuteur": r.tutor,
        "mode": r.mode,
        "navigateur": r.browser,
        "ecran": r.screen,
    }


@router.get("/admin/remarques")
async def admin_remarks(db: Db, who: Who) -> JSONResponse:
    student = need(who)
    if student.email.lower() not in admins(get_settings()):
        raise HTTPException(403, "Accès réservé.")
    rows = (
        await db.execute(
            select(BetaRemark, Student.email)
            .join(Student, Student.id == BetaRemark.student_id, isouter=True)
            .order_by(BetaRemark.created_at.desc(), BetaRemark.id)
            .limit(ADMIN_LIST)
        )
    ).all()
    lessons = {r.lesson for r, _ in rows if r.lesson}
    replays: dict[str, str] = {}
    if lessons:
        for board, token in (
            await db.execute(
                select(Replay.board_id, Replay.token).where(Replay.board_id.in_(lessons))
            )
        ).all():
            replays.setdefault(board, f"/replay/{token}")
    out = [
        remark_out(r) | {"eleve": email or "compte effacé", "replay": replays.get(r.lesson, "")}
        for r, email in rows
    ]
    return JSONResponse({"remarques": out})
