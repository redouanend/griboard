"""B0e: the facts of the legal pages, « Signaler un problème » and its list on /admin.

- GET /legal: who publishes Griboard, the contact, the consumer mediator, the version of the
  texts (settings LEGAL_*, filled by Redouane; public, no secret);
- POST /signalements: a report (a category, the student's text, the lesson, its board and its
  step joined by the page), kept in the database and e-mailed to ADMIN_EMAILS; an account is
  needed, SIGNALEMENTS_PAR_HEURE per hour at most;
- GET /admin/signalements: the last reports (ADMIN_EMAILS only).

The text of a report is a datum: it is escaped in the e-mail and never sent to a model.
"""

import html
import logging
import secrets
from datetime import timedelta
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from sqlalchemy import func, select

from app.accounts.models import Report, Student, aware, now
from app.config import Settings, get_settings
from app.legal import TERMS_VERSION
from app.providers.email import EmailMessage, LimitedEmail
from app.providers.errors import ProviderError
from app.routes.comptes import Db, Who, check_csrf, email_sender, need
from app.routes.temps import admins

router = APIRouter(tags=["legal"])
log = logging.getLogger(__name__)

CATEGORIES: dict[str, str] = {
    "erreur": "Erreur dans la leçon",
    "choquant": "Contenu choquant",
    "bug": "Bug",
    "paiement": "Paiement",
}
TOO_MANY = "Tu as envoyé beaucoup de signalements : réessaie dans une heure."
ADMIN_LIST = 100


@router.get("/legal")
async def legal_facts() -> JSONResponse:
    s = get_settings()
    return JSONResponse(
        {
            "version": TERMS_VERSION,
            "editeur": s.legal_editeur,
            "siren": s.legal_siren,
            "adresse": s.legal_adresse,
            "contact": s.legal_contact,
            "mediateur_nom": s.legal_mediateur_nom,
            "mediateur_coordonnees": s.legal_mediateur_coordonnees,
            "hebergement": s.legal_hebergement,
        }
    )


class ReportIn(BaseModel):
    categorie: str = Field(max_length=16)
    texte: str = Field(max_length=2000)
    lecon: str = Field(default="", max_length=40)
    tableau: str = Field(default="", max_length=120)
    etape: str = Field(default="", max_length=40)
    page: str = Field(default="", max_length=200)


def report_message(report: Report, student: Student, to: str) -> EmailMessage:
    """The e-mail to an admin: the student's text escaped (a datum, never markup)."""
    label = CATEGORIES.get(report.category, report.category)
    where = " · ".join(
        x
        for x in (
            f"tableau « {report.board} »" if report.board else "",
            f"leçon {report.lesson}" if report.lesson else "",
            f"étape {report.step}" if report.step else "",
            report.page,
        )
        if x
    )
    text = (
        f"Signalement ({label}) de {student.email}\n"
        f"{where or 'sans leçon'}\n\n{report.text}\n\n"
        "Liste complète : /admin"
    )
    body = "<br>".join(html.escape(line) for line in report.text.splitlines())
    page = (
        f"<p><b>{html.escape(label)}</b> · {html.escape(student.email)}</p>"
        f"<p>{html.escape(where or 'sans leçon')}</p>"
        f"<blockquote>{body}</blockquote><p>Liste complète : /admin</p>"
    )
    return EmailMessage(
        to=to,
        subject=f"[Griboard] Signalement : {label}",
        text=text,
        html=page,
        idempotency_key=f"signalement-{report.id}-{secrets.token_hex(4)}",
    )


async def _tell_admins(
    report: Report, student: Student, settings: Settings, sender: LimitedEmail
) -> None:
    for to in sorted(admins(settings)):
        try:
            await sender.send(report_message(report, student, to))
        except ProviderError as exc:  # the report is kept: /admin lists it anyway
            log.warning("report e-mail not sent: %s", type(exc).__name__)


@router.post("/signalements")
async def send_report(
    request: Request,
    db: Db,
    who: Who,
    body: ReportIn,
    sender: Annotated[LimitedEmail, Depends(email_sender)],
) -> JSONResponse:
    check_csrf(request, who)
    student = need(who)
    settings = get_settings()
    if body.categorie not in CATEGORIES:
        raise HTTPException(422, "Choisis le type de problème.")
    text = body.texte.strip()
    if not text:
        raise HTTPException(422, "Dis-nous ce qui ne va pas.")
    since = now() - timedelta(hours=1)
    sent = await db.scalar(
        select(func.count())
        .select_from(Report)
        .where(Report.student_id == student.id, Report.created_at >= since)
    )
    if (sent or 0) >= settings.signalements_par_heure:
        return JSONResponse({"detail": TOO_MANY, "code": "trop"}, status_code=429)
    report = Report(
        id=secrets.token_hex(16),
        student_id=student.id,
        category=body.categorie,
        text=text,
        lesson=body.lecon.strip(),
        board=body.tableau.strip(),
        step=body.etape.strip(),
        page=body.page.strip(),
        created_at=now(),
    )
    db.add(report)
    await db.commit()
    await _tell_admins(report, student, settings, sender)
    return JSONResponse({"envoye": True})


def _out(report: Report, email: str | None) -> dict[str, Any]:
    return {
        "le": aware(report.created_at).isoformat(),
        "eleve": email or "compte effacé",
        "categorie": report.category,
        "texte": report.text,
        "lecon": report.lesson,
        "tableau": report.board,
        "etape": report.step,
        "page": report.page,
    }


@router.get("/admin/signalements")
async def admin_reports(db: Db, who: Who) -> JSONResponse:
    student = need(who)
    if student.email.lower() not in admins(get_settings()):
        raise HTTPException(403, "Accès réservé.")
    rows = (
        await db.execute(
            select(Report, Student.email)
            .join(Student, Student.id == Report.student_id, isouter=True)
            .order_by(Report.created_at.desc())
            .limit(ADMIN_LIST)
        )
    ).all()
    return JSONResponse({"signalements": [_out(r, email) for r, email in rows]})
