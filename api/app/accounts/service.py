"""Accounts (B0a): sign-in by Google or by a magic link, sessions, devices, the trial offer,
the boards of a student, export and erasure. No HTTP here (app/routes/comptes.py).

Secrets (session, magic link, Google state, device cookie) are random tokens; only their
SHA-256 is stored, compared by lookup.
"""

import hashlib
import json
import re
import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta
from functools import lru_cache
from pathlib import Path
from typing import Any

from sqlalchemy import delete, func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.accounts.models import (
    MIN_AGE,
    AuthSession,
    BetaRemark,
    Board,
    CourseSpace,
    CourseText,
    Device,
    LessonRating,
    LessonRecap,
    LessonState,
    LessonUsage,
    LoginRequest,
    Payment,
    ReminderSent,
    Replay,
    Report,
    StartDelay,
    Student,
    Trial,
    aware,
    now,
)

MAX_AGE = 120
MAX_BOARDS = 60  # web/src/lib/tableaux/store.ts
DISPOSABLE_FILE = Path(__file__).resolve().parents[2] / "config" / "jetables.txt"
# the patterns stay plain strings: app/ holds no regex compilation call (tests/test_expr.py)
EMAIL = r"^[^@\s\"<>,;]{1,64}@[a-z0-9](?:[a-z0-9.-]{0,251}[a-z0-9])?\.[a-z]{2,24}$"
GOOGLE_REQUEST_MIN = 15
SEEN_EVERY = timedelta(minutes=10)  # last_seen_at of a session: written at most this often


class AccountError(ValueError):
    """A refusal shown to the student: `code` is stable, the message is in French."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


def digest(secret: str) -> str:
    return hashlib.sha256(secret.encode("utf-8")).hexdigest()


def token() -> str:
    return secrets.token_urlsafe(32)


# --- what the student types ----------------------------------------------------------------


@lru_cache
def disposable_domains(path: Path = DISPOSABLE_FILE) -> frozenset[str]:
    lines = path.read_text(encoding="utf-8").splitlines()
    return frozenset(x.strip().lower() for x in lines if x.strip() and not x.startswith("#"))


def is_disposable(email: str) -> bool:
    domain = email.rsplit("@", 1)[-1]
    parts = domain.split(".")
    # the domain and every parent domain (a.b.yopmail.com)
    return any(".".join(parts[i:]) in disposable_domains() for i in range(len(parts) - 1))


def clean_email(raw: str) -> str:
    email = raw.strip().lower()
    if len(email) > 254 or not re.match(EMAIL, email):
        raise AccountError("email", "Cette adresse e-mail n'est pas valide.")
    if is_disposable(email):
        raise AccountError(
            "jetable", "Les adresses e-mail jetables ne sont pas acceptées : utilise la tienne."
        )
    return email


def clean_age(age: int | None) -> int | None:
    """B0g: the age is no longer typed (the box « J'ai 15 ans ou plus » of the CGU says it);
    an age still sent (an old page) is checked."""
    if age is None:
        return None
    if age < MIN_AGE:
        raise AccountError("age", "Griboard est réservé aux élèves de 15 ans et plus.")
    if age > MAX_AGE:
        raise AccountError("age", "Cet âge n'est pas valide.")
    return age


def first_name(raw: str | None) -> str | None:
    """B0g: the first name kept on the account (what the tutor says: « Bonjour Léa ! »): the
    checks of app/safety/names.py, else None. A full name (Google) keeps its first word."""
    from app.safety.names import check_name

    name, refused = check_name(raw)
    return None if refused or not name else name


def google_first_name(given: str, full: str) -> str | None:
    """The first name Google gives (`given_name`), else the first word of its full name."""
    if given.strip():
        return first_name(given)
    words = full.split()
    return first_name(words[0]) if words else None


def safe_next(path: str | None) -> str:
    """A path of this site only (never another host): else the home page."""
    if not path or not path.startswith("/") or path.startswith("//") or "\\" in path:
        return "/"
    if len(path) > 2000 or any(ord(c) < 32 for c in path):
        return "/"
    return path


# --- devices ---------------------------------------------------------------------------------


async def device_of(db: AsyncSession, cookie: str | None) -> tuple[str | None, Device]:
    """The device of the cookie; a new one (and its new cookie value) when there is none."""
    if cookie:
        found = await db.get(Device, digest(cookie))
        if found is not None:
            return None, found
    fresh = token()
    device = Device(id=digest(fresh))
    db.add(device)
    await db.flush()
    return fresh, device


# --- sign-in on its way ----------------------------------------------------------------------

KEEP_REQUESTS = timedelta(days=1)


async def purge_requests(db: AsyncSession) -> None:
    """Sign-ins expired for a day leave (the count of links an hour needs one hour only)."""
    await db.execute(delete(LoginRequest).where(LoginRequest.expires_at < now() - KEEP_REQUESTS))


async def links_last_hour(db: AsyncSession) -> int:
    """B0g (review B0, I5): magic links asked in the last hour, all addresses together."""
    since = now() - timedelta(hours=1)
    return (
        await db.scalar(
            select(func.count())
            .select_from(LoginRequest)
            .where(LoginRequest.kind == "email", LoginRequest.created_at >= since)
        )
        or 0
    )


async def start_email(
    db: AsyncSession,
    email: str,
    age: int | None,
    device_id: str | None,
    next_path: str,
    minutes: int,
    per_hour: int,
    terms_version: str | None = None,
) -> str:
    """A magic link (its raw token) for `email`; refused beyond `per_hour` links an hour.
    `terms_version`: the CGU ticked (B0e), required when the link creates the account."""
    if age is not None:
        clean_age(age)
    await purge_requests(db)
    since = now() - timedelta(hours=1)
    sent = await db.scalar(
        select(func.count())
        .select_from(LoginRequest)
        .where(LoginRequest.email == email, LoginRequest.created_at >= since)
    )
    if (sent or 0) >= per_hour:
        raise AccountError(
            "trop", "Trop de liens demandés pour cette adresse : réessaie dans une heure."
        )
    raw = token()
    db.add(
        LoginRequest(
            id=digest(raw),
            kind="email",
            email=email,
            declared_age=age,
            terms_version=terms_version,
            device_id=device_id,
            next_path=safe_next(next_path),
            expires_at=now() + timedelta(minutes=minutes),
        )
    )
    await db.flush()
    return raw


async def start_google(
    db: AsyncSession,
    age: int | None,
    device_id: str | None,
    next_path: str,
    terms_version: str | None = None,
    email_hint: str | None = None,
) -> tuple[str, str]:
    """(state, PKCE verifier) of a Google consent."""
    if age is not None:
        clean_age(age)
    await purge_requests(db)
    state = token()
    verifier = secrets.token_urlsafe(64)[:96]
    db.add(
        LoginRequest(
            id=digest(state),
            kind="google",
            email=email_hint,  # the fake provider only (e2e): the account it signs in
            verifier=verifier,
            declared_age=age,
            terms_version=terms_version,
            device_id=device_id,
            next_path=safe_next(next_path),
            expires_at=now() + timedelta(minutes=GOOGLE_REQUEST_MIN),
        )
    )
    await db.flush()
    return state, verifier


async def take_request(db: AsyncSession, kind: str, raw: str) -> LoginRequest:
    """The sign-in of this token, used once: expired, used or unknown are refused."""
    found = await db.get(LoginRequest, digest(raw)) if raw else None
    if found is None or found.kind != kind:
        raise AccountError("lien", "Ce lien de connexion n'est pas valide.")
    if found.used_at is not None:
        raise AccountError("lien", "Ce lien de connexion a déjà servi : demandes-en un autre.")
    if aware(found.expires_at) < now():
        raise AccountError("expire", "Ce lien de connexion a expiré : demandes-en un autre.")
    # used once, even when two clicks race: the update only wins for one of them
    taken = await db.execute(
        update(LoginRequest)
        .where(LoginRequest.id == found.id, LoginRequest.used_at.is_(None))
        .values(used_at=now())
    )
    if taken.rowcount != 1:
        raise AccountError("lien", "Ce lien de connexion a déjà servi : demandes-en un autre.")
    return found


# --- sessions --------------------------------------------------------------------------------


@dataclass
class SignedIn:
    student: Student
    session_token: str
    csrf_token: str
    created: bool


async def sign_in(
    db: AsyncSession,
    email: str,
    age: int | None,
    name: str,
    device_id: str | None,
    old_session: str | None,
    days: int,
    terms_version: str | None = None,
) -> SignedIn:
    """Signs `email` in (the account is created on its first sign-in), attaches the device and
    replaces the session of this browser (rotation). B0e: creating an account needs the CGU
    (`terms_version`, kept with its date); a newer version ticked later is kept too."""
    student = await find_account(db, email)
    created = student is None
    if student is None:
        if not terms_version:
            raise AccountError("cgu", "Accepte les conditions d'utilisation pour créer ton compte.")
        student = Student(
            id=secrets.token_hex(16),
            email=email,  # SEC2: the address typed (shown, written to); the key finds it
            email_key=email_key(email),
            # B0g: prefilled (Google's first name), confirmed or changed by the student once
            display_name=first_name(name),
            declared_age=clean_age(age),
        )
        try:
            async with db.begin_nested():  # SEC2: two sign-ins of one person at once
                db.add(student)
        except IntegrityError:
            student = await find_account(db, email)
            if student is None:
                raise
            created = False
    if terms_version and terms_version != student.terms_version:
        student.terms_version, student.terms_at = terms_version, now()
    student.last_login_at = now()
    student.inactive_warned_at = None  # B0g: back before its erasure (app/accounts/inactifs.py)
    await db.flush()
    if device_id:
        device = await db.get(Device, device_id)
        if device is not None:
            device.student_id = student.id
            device.last_seen_at = now()
    if old_session:
        await db.execute(delete(AuthSession).where(AuthSession.id == digest(old_session)))
    session_token, csrf = token(), token()
    db.add(
        AuthSession(
            id=digest(session_token),
            student_id=student.id,
            csrf_hash=digest(csrf),
            expires_at=now() + timedelta(days=days),
        )
    )
    await db.flush()
    return SignedIn(student, session_token, csrf, created)


async def find_account(db: AsyncSession, email: str) -> Student | None:
    """SEC2: the account of this address. The address itself first (an account created twice
    before SEC2 keeps signing in as itself: never merged), then its normalized key
    (`email_key`): prenom.nom+2@gmail.com signs in the account of prenomnom@gmail.com."""
    student = await db.scalar(select(Student).where(Student.email == email))
    if student is not None:
        return student
    return await db.scalar(select(Student).where(Student.email_key == email_key(email)))


async def duplicates(db: AsyncSession) -> list[list[Student]]:
    """SEC2: the accounts of one person created before SEC2 (one normalized address, several
    accounts), the oldest first; never merged by the code (`/admin/doublons`)."""
    groups: dict[str, list[Student]] = {}
    for student in (await db.scalars(select(Student).order_by(Student.created_at))).all():
        groups.setdefault(email_key(student.email), []).append(student)
    return [group for group in groups.values() if len(group) > 1]


async def set_first_name(db: AsyncSession, student: Student, raw: str) -> str | None:
    """B0g: the first name typed (empty: none); a refused one raises. Marks it as asked."""
    clean = first_name(raw)
    if raw.strip() and clean is None:
        raise AccountError(
            "prenom", "Mets ton vrai prénom (des lettres seulement), ou laisse la case vide."
        )
    student.display_name = clean
    student.name_asked_at = now()
    student.updated_at = now()
    await db.flush()
    return clean


BOARD_WRITINGS = ("manuscrite", "imprimee")  # B1


async def set_board_writing(db: AsyncSession, student: Student, writing: str) -> str:
    """B1: « Manuscrite » or « Imprimée », kept on the account (every device shows it)."""
    if writing not in BOARD_WRITINGS:
        raise AccountError("ecriture", "Choisis « Manuscrite » ou « Imprimée ».")
    student.board_writing = writing
    student.updated_at = now()
    await db.flush()
    return writing


async def current(
    db: AsyncSession, session_token: str | None
) -> tuple[Student, AuthSession] | None:
    if not session_token:
        return None
    session = await db.get(AuthSession, digest(session_token))
    if session is None:
        return None
    moment = now()
    if aware(session.expires_at) < moment:
        await db.delete(session)
        await db.flush()
        return None
    student = await db.get(Student, session.student_id)
    if student is None:
        return None
    if moment - aware(session.last_seen_at) > SEEN_EVERY:
        session.last_seen_at = moment
        await db.flush()
    return student, session


async def sign_out(db: AsyncSession, session_token: str | None) -> None:
    if session_token:
        await db.execute(delete(AuthSession).where(AuthSession.id == digest(session_token)))


# --- the trial offer -------------------------------------------------------------------------


GMAIL = ("gmail.com", "googlemail.com")


def email_key(email: str) -> str:
    """B0g (review B0, I4), SEC2 (Redouane, 16/12 9 h 30): one person, one account, one trial.
    The `+tag` of an address is dropped, and for Gmail (googlemail.com is gmail.com) the dots
    too: prenom.nom+1@gmail.com is prenomnom@gmail.com. Other domains keep their dots."""
    raw_local, _, domain = email.strip().lower().rpartition("@")
    local = raw_local.split("+", 1)[0]
    if domain in GMAIL:
        local, domain = local.replace(".", ""), "gmail.com"
    return f"{local or raw_local}@{domain}"


trial_email = email_key  # B0g's name, kept for the trial keys


def trial_keys(student: Student, device_id: str | None) -> list[str]:
    """The keys written: the normalized address (B0g), and the device."""
    keys = [f"email:{digest(trial_email(student.email))}"]
    if device_id:
        keys.append(f"appareil:{device_id}")
    return keys


def _keys_seen(student: Student, device_id: str | None) -> list[str]:
    """The keys looked for: also the raw address (the keys written before B0g)."""
    return list({*trial_keys(student, device_id), f"email:{digest(student.email)}"})


async def trial_available(db: AsyncSession, student: Student, device_id: str | None) -> bool:
    keys = _keys_seen(student, device_id)
    used = await db.scalar(select(func.count()).select_from(Trial).where(Trial.key.in_(keys)))
    return not used


async def trials_today(db: AsyncSession) -> int:
    """Trials granted in the last 24 hours (one e-mail key each)."""
    since = now() - timedelta(days=1)
    return (
        await db.scalar(
            select(func.count())
            .select_from(Trial)
            .where(Trial.key.like("email:%"), Trial.created_at >= since)
        )
        or 0
    )


async def trials_from_ip(db: AsyncSession, ip: str) -> int:
    """C1 (review I6): trials granted in the last 24 hours to this IP address."""
    since = now() - timedelta(days=1)
    return (
        await db.scalar(
            select(func.count())
            .select_from(Trial)
            .where(Trial.key.like(f"{_ip_prefix(ip)}%"), Trial.created_at >= since)
        )
        or 0
    )


def _ip_prefix(ip: str) -> str:
    return f"ip:{digest(ip)[:24]}:"


async def claim_trial(
    db: AsyncSession,
    student: Student,
    device_id: str | None,
    per_day: int | None = None,
    ip: str = "",
) -> bool:
    """True once per person (normalized e-mail) and per device: the trial offer is granted.
    B0g (I4): beyond `per_day` trials in 24 hours (ESSAIS_PAR_JOUR, 0: no cap) none is granted:
    a script that creates accounts cannot drain the daily spending cap with free minutes."""
    if not await trial_available(db, student, device_id):
        return False
    if per_day is None:
        from app.config import get_settings

        per_day = get_settings().essais_par_jour
    if per_day > 0 and await trials_today(db) >= per_day:
        return False
    from app.config import get_settings

    if is_disposable(trial_email(student.email)):
        return False  # V1: a disposable address (signed in by Google too) never gets minutes
    per_ip = get_settings().comptes_par_ip_jour
    if ip and per_ip > 0 and await trials_from_ip(db, ip) >= per_ip:
        return False  # C1 (I6), V1: COMPTES_PAR_IP_JOUR new free accounts per IP address
    keys = trial_keys(student, device_id)
    if ip:
        keys.append((_ip_prefix(ip) + student.id)[:80])
    for key in keys:
        db.add(Trial(key=key, student_id=student.id))
    await db.flush()
    return True


# --- boards ----------------------------------------------------------------------------------

BOARD_ID = r"^[A-Za-z0-9_-]{1,40}$"
MODES = ("exercise", "notion", "exam")
STATES = ("en_cours", "terminee", "expiree", "a_relire")
SUBJECT = r"^[a-z]{1,24}$"


def clean_board(raw: dict[str, Any]) -> dict[str, str] | None:
    """The checks of `valid()` in store.ts: an invalid board is dropped."""
    board_id, title, date, query = (raw.get(k) for k in ("id", "title", "date", "query"))
    if not isinstance(board_id, str) or not re.match(BOARD_ID, board_id):
        return None
    if not isinstance(title, str) or not title.strip():
        return None
    if not isinstance(query, str) or len(query) > 1200:
        return None
    try:
        datetime.fromisoformat(str(date).replace("Z", "+00:00"))
    except ValueError:
        return None
    mode, subject, state = raw.get("mode"), raw.get("subject"), raw.get("state")
    return {
        "id": board_id,
        "title": title.strip()[:120],
        "mode": mode if mode in MODES else "notion",
        "subject": subject if isinstance(subject, str) and re.match(SUBJECT, subject) else "autre",
        "date": str(date)[:40],
        "state": state if state in STATES else "en_cours",
        "query": query,
    }


def board_out(board: Board) -> dict[str, str]:
    return {
        "id": board.id,
        "title": board.title,
        "mode": board.mode,
        "subject": board.subject,
        "date": board.date,
        "state": board.state,
        "query": board.query,
    }


def _when(iso: str) -> datetime:
    return aware(datetime.fromisoformat(iso.replace("Z", "+00:00")))


async def list_boards(db: AsyncSession, student: Student) -> list[dict[str, str]]:
    rows = (await db.scalars(select(Board).where(Board.student_id == student.id))).all()
    return [board_out(b) for b in sorted(rows, key=lambda b: _when(b.date), reverse=True)]


async def save_board(db: AsyncSession, student: Student, raw: dict[str, Any]) -> bool:
    """Adds or updates (`withBoard` of store.ts): the first date is kept, a finished lesson
    stays finished; beyond MAX_BOARDS the oldest leave."""
    clean = clean_board(raw)
    if clean is None:
        return False
    old = await db.get(Board, (student.id, clean["id"]))
    if old is None:
        db.add(Board(student_id=student.id, **clean))
    else:
        keep = old.state == "terminee" and clean["state"] == "en_cours"
        old.title, old.mode, old.subject = clean["title"], clean["mode"], clean["subject"]
        old.query = clean["query"]
        old.state = "terminee" if keep else clean["state"]
        old.updated_at = now()
    await db.flush()
    await _trim(db, student)
    return True


async def _trim(db: AsyncSession, student: Student) -> None:
    rows = (await db.scalars(select(Board).where(Board.student_id == student.id))).all()
    if len(rows) <= MAX_BOARDS:
        return
    for board in sorted(rows, key=lambda b: _when(b.date), reverse=True)[MAX_BOARDS:]:
        await db.delete(board)
    await db.flush()


async def set_board_state(db: AsyncSession, student: Student, board_id: str, state: str) -> bool:
    if state not in STATES:
        return False
    board = await db.get(Board, (student.id, board_id))
    if board is None:
        return False
    if board.state != state:
        board.state = state
        board.updated_at = now()
        await db.flush()
    return True


async def import_boards(db: AsyncSession, student: Student, boards: list[Any]) -> int:
    """The copy kept in the browser, sent once at sign-in: merged, never erasing."""
    kept = 0
    for raw in boards[: MAX_BOARDS * 2]:
        if isinstance(raw, dict) and await save_board(db, student, raw):
            kept += 1
    return kept


# --- export and erasure ----------------------------------------------------------------------


def _iso(value: datetime | None) -> str | None:
    return aware(value).isoformat() if value else None


async def export(db: AsyncSession, student: Student) -> dict[str, Any]:
    sessions = (
        await db.scalars(select(AuthSession).where(AuthSession.student_id == student.id))
    ).all()
    devices = (await db.scalars(select(Device).where(Device.student_id == student.id))).all()
    trial = await db.scalar(select(Trial).where(Trial.student_id == student.id).limit(1))
    lessons = (
        await db.scalars(select(LessonUsage).where(LessonUsage.student_id == student.id))
    ).all()
    reports = (await db.scalars(select(Report).where(Report.student_id == student.id))).all()
    remarks = (  # BETA1: the remarks written during the lessons
        await db.scalars(select(BetaRemark).where(BetaRemark.student_id == student.id))
    ).all()
    courses = (  # V1: the text of the courses kept 30 days
        await db.scalars(select(CourseText).where(CourseText.student_id == student.id))
    ).all()
    ratings = (  # A3: the stars given at the end of a lesson
        await db.scalars(select(LessonRating).where(LessonRating.student_id == student.id))
    ).all()
    recaps = (  # A3: the recaps kept with the lessons
        await db.scalars(select(LessonRecap).where(LessonRecap.student_id == student.id))
    ).all()
    replays = (  # B2: the boards shared by a link
        await db.scalars(select(Replay).where(Replay.student_id == student.id))
    ).all()
    from app.entree import espace  # here: the entree modules import the accounts

    spaces = await espace.listed(db, student.id)  # B3: the plans of the courses
    return {
        "format": "griboard-export-1",
        "exporte_le": _iso(now()),
        "compte": {
            "email": student.email,
            "nom": student.display_name,
            "prenom_demande_le": _iso(student.name_asked_at),  # B0g
            "ecriture_du_tableau": student.board_writing,  # B1
            "rappels_par_email": bool(student.reminders),  # A2
            "age_declare": student.declared_age,
            "cree_le": _iso(student.created_at),
            "derniere_connexion": _iso(student.last_login_at),
            # B0c: the offer (the Stripe ids stay at Stripe: bills, cards)
            "offre": student.plan,
            "offre_debut": _iso(student.plan_started_at),
            "offre_fin": _iso(student.plan_ends_at),
            "etudiant_certifie_le": _iso(student.student_declared_at),
            # B0e: the consents (version of the text, date)
            "cgu_version": student.terms_version,
            "cgu_acceptees_le": _iso(student.terms_at),
            "cgv_version": student.sales_terms_version,
            "cgv_acceptees_le": _iso(student.sales_terms_at),
        },
        "tableaux": await list_boards(db, student),
        "connexions": [
            {
                "ouverte_le": _iso(s.created_at),
                "vue_le": _iso(s.last_seen_at),
                "expire_le": _iso(s.expires_at),
            }
            for s in sessions
        ],
        "appareils": [
            {"premier_passage": _iso(d.created_at), "dernier_passage": _iso(d.last_seen_at)}
            for d in devices
        ],
        "essai": {"pris_le": _iso(trial.created_at)} if trial else None,
        "signalements": [  # B0e
            {
                "le": _iso(r.created_at),
                "categorie": r.category,
                "texte": r.text,
                "lecon": r.lesson,
                "tableau": r.board,
                "etape": r.step,
            }
            for r in reports
        ],
        "remarques_beta": [  # BETA1
            {
                "le": _iso(r.created_at),
                "texte": r.text,
                "lecon": r.lesson,
                "tableau": r.board,
                "etape": r.step,
                "temps": r.beat,
                "moment": r.at_s,
                "navigateur": r.browser,
                "ecran": r.screen,
            }
            for r in remarks
        ],
        "cours_gardes": [  # V1: the text extracted (never the file), kept 30 days
            {
                "nom": c.name or c.title,
                "depose_le": _iso(c.created_at),
                "efface_le": _iso(c.expires_at),
                "pages": [{"numero": n, "texte": t} for n, t in json.loads(c.pages)],
            }
            for c in courses
        ],
        "notes_lecons": [  # A3
            {
                "le": _iso(r.created_at),
                "lecon": r.id,
                "tableau": r.title,
                "etoiles": r.stars,
                "commentaire": r.comment,
            }
            for r in ratings
        ],
        "recaps": [  # A3
            {"le": _iso(r.created_at), "lecon": r.id, "tableau": r.title, **json.loads(r.content)}
            for r in recaps
        ],
        "replays_partages": [  # B2
            {
                "tableau": r.board_id,
                "titre": r.title,
                "lien": f"/replay/{r.token}",
                "avec_mes_questions": r.questions,
                "vues": r.views,
                "partage_le": _iso(r.created_at),
            }
            for r in replays
        ],
        "cours": espace.exported(spaces),  # B3: plan and progress of each course
        "temps": {  # B0b
            "minutes_offertes_restantes": round(student.offered_min or 0.0, 2),
            "semaine": student.week_key or None,
            "minutes_utilisees_semaine": round(student.week_used or 0.0, 2),
            "abonnement": student.plan,
            "bonus_reseaux_le": _iso(student.bonus_at),
            "lecons": [
                {"debut": _iso(x.started_at), "minutes": round(x.minutes or 0.0, 2)}
                for x in lessons
            ],
        },
    }


async def erase(db: AsyncSession, student: Student) -> None:
    """Erases the account and its data now. Kept: the trial keys (hashes, without the
    account), so that erasing never gives a second trial."""
    await db.execute(delete(Board).where(Board.student_id == student.id))
    await db.execute(delete(Report).where(Report.student_id == student.id))  # B0e
    await db.execute(delete(BetaRemark).where(BetaRemark.student_id == student.id))  # BETA1
    await db.execute(delete(CourseText).where(CourseText.student_id == student.id))  # V1
    await db.execute(delete(LessonRating).where(LessonRating.student_id == student.id))  # A3
    await db.execute(delete(LessonRecap).where(LessonRecap.student_id == student.id))  # A3
    await db.execute(delete(Replay).where(Replay.student_id == student.id))  # B2
    await db.execute(delete(CourseSpace).where(CourseSpace.student_id == student.id))  # B3
    await db.execute(delete(LessonState).where(LessonState.student_id == student.id))  # R20
    await db.execute(delete(StartDelay).where(StartDelay.student_id == student.id))  # R26
    await db.execute(delete(ReminderSent).where(ReminderSent.student_id == student.id))  # A2
    await db.execute(delete(AuthSession).where(AuthSession.student_id == student.id))
    devices = select(Device.id).where(Device.student_id == student.id)
    await db.execute(
        delete(LoginRequest).where(
            (LoginRequest.email == student.email) | LoginRequest.device_id.in_(devices)
        )
    )
    await db.execute(update(Device).where(Device.student_id == student.id).values(student_id=None))
    await db.execute(update(Trial).where(Trial.student_id == student.id).values(student_id=None))
    # B0b: the minutes of its lessons stay (the cost of the day), without the account
    await db.execute(
        update(LessonUsage).where(LessonUsage.student_id == student.id).values(student_id=None)
    )
    # B0h: the payments stay (accounting, the revenue of /admin), without the account
    await db.execute(
        update(Payment).where(Payment.student_id == student.id).values(student_id=None)
    )
    await db.delete(student)
    await db.flush()
