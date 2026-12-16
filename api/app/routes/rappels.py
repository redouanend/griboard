"""A2: stopping (and taking back) the reminders by e-mail.

- `POST /rappels/desinscription?jeton=…`: the one-click unsubscribe. Without a sign-in: the
  signed token says the account. Gmail's one-click POST (RFC 8058, body
  `List-Unsubscribe=One-Click`, no cookie) and the page /rappels of the site both come here;
- `POST /rappels/reinscription?jeton=…`: « Annuler » on that page;
- `POST /compte/rappels` {actif}: the switch « Recevoir des rappels » of the account page
  (signed in, CSRF checked).
A GET never changes anything (mail scanners open the links). The service e-mails are never
stopped by any of this (`app/emails/rappels.py` is the only reader of `students.reminders`).
"""

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from app.accounts.models import Student
from app.config import get_settings
from app.emails import rappels
from app.routes.comptes import Db, Who, check_csrf, need

router = APIRouter(tags=["rappels"])

INVALID = "Ce lien n'est pas valide. Tu peux couper les rappels dans la page Mon compte."


async def _set_by_token(db, jeton: str, on: bool) -> JSONResponse:
    student_id = rappels.student_of(jeton, get_settings())
    student = await db.get(Student, student_id) if student_id else None
    if student is None:
        return JSONResponse({"detail": INVALID, "code": "jeton"}, status_code=400)
    student.reminders = on
    await db.commit()
    return JSONResponse({"rappels": on})


@router.post("/rappels/desinscription")
async def unsubscribe(db: Db, jeton: str = "") -> JSONResponse:
    """One click: the reminders stop (the body of the RFC 8058 POST is not needed)."""
    return await _set_by_token(db, jeton, False)


@router.post("/rappels/reinscription")
async def resubscribe(db: Db, jeton: str = "") -> JSONResponse:
    return await _set_by_token(db, jeton, True)


class Switch(BaseModel):
    actif: bool


@router.post("/compte/rappels")
async def switch(request: Request, db: Db, who: Who, body: Switch) -> JSONResponse:
    """« Recevoir des rappels » in the account page."""
    check_csrf(request, who)
    student = need(who)
    student.reminders = body.actif
    await db.commit()
    return JSONResponse({"rappels": body.actif})
