"""Tables of the accounts (B0a, migration 0006).

Only hashes of the secrets are stored (session, magic link, device, trial keys): a copy of the
database lets nobody sign in. Times are UTC.
"""

from datetime import UTC, datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    LargeBinary,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql.expression import false as sa_false
from sqlalchemy.sql.expression import true as sa_true

from app.db import Base

MIN_AGE = 15


def now() -> datetime:
    return datetime.now(UTC)


def aware(value: datetime) -> datetime:
    """SQLite gives naive datetimes back: they are UTC."""
    return value if value.tzinfo else value.replace(tzinfo=UTC)


class Student(Base):
    __tablename__ = "students"
    __table_args__ = (CheckConstraint(f"declared_age >= {MIN_AGE}", name="ck_students_age"),)

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    email: Mapped[str] = mapped_column(String(254), unique=True, nullable=False)
    # SEC2 (migration 0025): the normalized address (`service.email_key`: no `+tag`, no Gmail
    # dots), unique: one account per real address. None for an account created twice before
    # SEC2 (the oldest one keeps the key; listed in /admin, never merged)
    email_key: Mapped[str | None] = mapped_column(
        String(254), unique=True, index=True, nullable=True
    )
    display_name: Mapped[str | None] = mapped_column(String(80), nullable=True)
    # B0g: no longer typed (the box « J'ai 15 ans ou plus » of the CGU says it): None, or the
    # age typed by an account created before (migration 0010)
    declared_age: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    last_login_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    # B0b, the minutes (migration 0007; app/accounts/temps.py). Offered once (the trial, then
    # the social bonus), left; the free week (its Monday, Europe/Paris) and what it used
    offered_min: Mapped[float] = mapped_column(Float, default=0.0, server_default="0")
    week_key: Mapped[str] = mapped_column(String(10), default="", server_default="")
    week_used: Mapped[float] = mapped_column(Float, default=0.0, server_default="0")
    # the subscription (written by B0c; T1: "<offre>_<periode>" of app/grille.py, or "pass")
    plan: Mapped[str | None] = mapped_column(String(32), nullable=True)
    plan_started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    plan_ends_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    period_key: Mapped[str] = mapped_column(String(32), default="", server_default="")
    period_used: Mapped[float] = mapped_column(Float, default=0.0, server_default="0")
    bonus_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    # B0c, payment (migration 0008): the Stripe customer and subscription of the account, the
    # minutes of the plan (metadata of the Stripe product), « Je certifie être étudiant » (when)
    stripe_customer_id: Mapped[str | None] = mapped_column(
        String(64), unique=True, index=True, nullable=True
    )
    stripe_subscription_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    plan_minutes: Mapped[float | None] = mapped_column(Float, nullable=True)
    # B0f (migration 0010): the last renewal failed (no grace period after it)
    payment_failed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    # B0h (migration 0012): the subscription is canceled at the end of its period (the portal:
    # `customer.subscription.updated`, `cancel_at_period_end`); reactivated: False again
    cancel_at_period_end: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default=sa_false()
    )
    student_declared_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    # B0e, consents (migration 0009): the CGU accepted at the creation of the account, the CGV
    # at a purchase (with the waiver of the withdrawal right): the version of the text, when
    terms_version: Mapped[str | None] = mapped_column(String(16), nullable=True)
    terms_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    sales_terms_version: Mapped[str | None] = mapped_column(String(16), nullable=True)
    sales_terms_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    # B0g (migration 0011): when the first name was asked (once, at the first sign-in; None:
    # still to ask), and the e-mail warning that an inactive account will be erased (3 years)
    name_asked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    inactive_warned_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    # B1 (migration 0017): the writing of the board, « manuscrite » or « imprimee » (None: not
    # chosen on this account; the browser keeps its own)
    board_writing: Mapped[str | None] = mapped_column(String(16), nullable=True)
    # A1 (migration 0022): the welcome e-mail sent (once per account), and the warning « minutes
    # bientôt épuisées » (once under the threshold; None again once the balance went back up)
    welcome_sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    low_warned_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    # A2 (migration 0024): the reminders by e-mail (on by default; « Recevoir des rappels »,
    # the one-click unsubscribe). The service e-mails never read it
    reminders: Mapped[bool] = mapped_column(Boolean, default=True, server_default=sa_true())


class AuthSession(Base):
    """A signed-in browser: the cookie holds the token, the table its hash."""

    __tablename__ = "auth_sessions"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)  # sha256 of the token
    student_id: Mapped[str] = mapped_column(
        ForeignKey("students.id", ondelete="CASCADE"), index=True, nullable=False
    )
    csrf_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    last_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class LoginRequest(Base):
    """A sign-in on its way: a magic link sent, or a Google consent asked (state + PKCE)."""

    __tablename__ = "login_requests"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)  # sha256 of the token/state
    kind: Mapped[str] = mapped_column(String(8), nullable=False)  # "email" or "google"
    email: Mapped[str | None] = mapped_column(String(254), index=True, nullable=True)
    verifier: Mapped[str | None] = mapped_column(String(128), nullable=True)  # PKCE (google)
    declared_age: Mapped[int | None] = mapped_column(Integer, nullable=True)
    device_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    next_path: Mapped[str] = mapped_column(String(2000), nullable=False, default="/")
    # B0e: the version of the CGU ticked when the sign-in was asked (required to create)
    terms_version: Mapped[str | None] = mapped_column(String(16), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class Device(Base):
    """An anonymous browser (cookie `gb_appareil`), attached to an account once signed in."""

    __tablename__ = "devices"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)  # sha256 of the cookie
    student_id: Mapped[str | None] = mapped_column(
        ForeignKey("students.id", ondelete="SET NULL"), index=True, nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    last_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    # B0b: minutes of lesson used without an account on this browser (counted by the server)
    anon_min: Mapped[float] = mapped_column(Float, default=0.0, server_default="0")


class Trial(Base):
    """One trial offer per verified e-mail and per device: the keys are hashes, kept after an
    account is erased (else erasing would give a new trial)."""

    __tablename__ = "trials"

    key: Mapped[str] = mapped_column(String(80), primary_key=True)  # "email:<sha256>"...
    student_id: Mapped[str | None] = mapped_column(
        ForeignKey("students.id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class Board(Base):
    """« Mes tableaux » of a student (web/src/lib/tableaux/store.ts, `SavedBoard`)."""

    __tablename__ = "boards"

    student_id: Mapped[str] = mapped_column(
        ForeignKey("students.id", ondelete="CASCADE"), primary_key=True
    )
    id: Mapped[str] = mapped_column(String(40), primary_key=True)  # the lesson session
    title: Mapped[str] = mapped_column(String(120), nullable=False)
    mode: Mapped[str] = mapped_column(String(16), nullable=False)
    subject: Mapped[str] = mapped_column(String(24), nullable=False)
    date: Mapped[str] = mapped_column(String(40), nullable=False)  # ISO, first written
    state: Mapped[str] = mapped_column(String(16), nullable=False)
    query: Mapped[str] = mapped_column(String(1200), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class LessonUsage(Base):
    """B0b: the minutes of one lesson (its session id), counted by the server from the events
    of the browser, bounded by the real time elapsed. `student_id` is who paid last (the admin's
    cost per student joins `llm_calls.lesson` / `tts_calls.lesson` on `id`)."""

    __tablename__ = "lesson_usage"

    id: Mapped[str] = mapped_column(String(40), primary_key=True)
    student_id: Mapped[str | None] = mapped_column(
        ForeignKey("students.id", ondelete="SET NULL"), index=True, nullable=True
    )
    device_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, index=True)
    last_event_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    minutes: Mapped[float] = mapped_column(Float, default=0.0)
    hidden_ms: Mapped[int] = mapped_column(Integer, default=0)  # the hidden tab, in a row
    # B0f (migration 0010): the minutes the server served (its requests, `temps.serve`) and
    # those taken from the balance: max(the start's minimum, the reports, the server's time)
    served_min: Mapped[float] = mapped_column(Float, default=0.0, server_default="0")
    debited: Mapped[float] = mapped_column(Float, default=0.0, server_default="0")
    # B0g (DECISIONS 10/12 00 h 50, migration 0011): the normal minutes (1x) of the steps shown,
    # skipped or not: skipping steps does not save minutes
    normal_min: Mapped[float] = mapped_column(Float, default=0.0, server_default="0")
    # B0g (DECISIONS 10/12 01 h 05): the time waiting on a step without any action, in a row
    idle_ms: Mapped[int] = mapped_column(Integer, default=0, server_default="0")


class StripeEvent(Base):
    """B0c: a webhook event of Stripe already handled (its id): a replayed event does nothing.
    No link to the student (kept after an account is erased: ids and types only)."""

    __tablename__ = "stripe_events"

    id: Mapped[str] = mapped_column(String(80), primary_key=True)
    type: Mapped[str] = mapped_column(String(80), nullable=False)
    outcome: Mapped[str] = mapped_column(String(24), nullable=False, default="")
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class Report(Base):
    """B0e: « Signaler un problème »: a category, the student's text (data, never an
    instruction), the lesson, its board and its step joined by the page. Erased with the
    account."""

    __tablename__ = "reports"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    student_id: Mapped[str | None] = mapped_column(
        ForeignKey("students.id", ondelete="CASCADE"), index=True, nullable=True
    )
    category: Mapped[str] = mapped_column(String(16), nullable=False)
    text: Mapped[str] = mapped_column(String(2000), nullable=False)
    lesson: Mapped[str] = mapped_column(String(40), nullable=False, default="")
    board: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    step: Mapped[str] = mapped_column(String(40), nullable=False, default="")
    page: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, index=True)


class Payment(Base):
    """B0h: the money received and given back (the revenue of /admin), one row per payment or
    refund, written by the Stripe webhooks (app/accounts/paiement.py). A refund is a negative
    amount. Kept after an account is erased (accounting), without its link to the student."""

    __tablename__ = "payments"

    id: Mapped[str] = mapped_column(String(96), primary_key=True)  # invoice, Checkout, refund
    student_id: Mapped[str | None] = mapped_column(
        ForeignKey("students.id", ondelete="SET NULL"), index=True, nullable=True
    )
    plan: Mapped[str] = mapped_column(String(32), nullable=False)
    kind: Mapped[str] = mapped_column(String(16), nullable=False)  # "paiement", "remboursement"
    amount_cents: Mapped[int] = mapped_column(Integer, nullable=False)
    currency: Mapped[str] = mapped_column(String(8), nullable=False, default="eur")
    payment_intent: Mapped[str | None] = mapped_column(String(80), index=True, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, index=True)


class CourseText(Base):
    """V1 (DECISIONS 10/12 17 h 50): the text extracted from a course sent (never the file: no
    PDF, no image), kept COURSE_DAYS days on the account for « Mon examen » and « Une autre
    notion du cours » once the document has left the memory (1 hour). Erased with the account,
    purged after its days by the daily task (app/entree/kept.py)."""

    __tablename__ = "course_texts"

    id: Mapped[str] = mapped_column(String(24), primary_key=True)  # the reading (`lecture`)
    student_id: Mapped[str] = mapped_column(
        ForeignKey("students.id", ondelete="CASCADE"), index=True, nullable=False
    )
    kind: Mapped[str] = mapped_column(String(16), nullable=False)  # "pdf", "docx", "texte"...
    name: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    title: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    total_pages: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    pages: Mapped[str] = mapped_column(Text, nullable=False)  # JSON [[number, text], ...]
    exam: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)


class LessonRating(Base):
    """A3 (DECISIONS 11/12 03 h 05): « Comment s'est passée cette leçon ? », 1 to 5 stars and an
    optional comment (a datum, never sent to a model), once per lesson. Erased with the account,
    in its export; the average of 7 days and the last ones on /admin."""

    __tablename__ = "lesson_ratings"

    id: Mapped[str] = mapped_column(String(40), primary_key=True)  # the lesson session
    student_id: Mapped[str | None] = mapped_column(
        ForeignKey("students.id", ondelete="CASCADE"), index=True, nullable=True
    )
    owner: Mapped[str] = mapped_column(String(80), nullable=False, default="")
    title: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    stars: Mapped[int] = mapped_column(Integer, nullable=False)
    comment: Mapped[str] = mapped_column(String(500), nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, index=True)


class LessonRecap(Base):
    """A3: the recap of a lesson (the essential, the quiz, the memory cards), made once by the
    exchange model and kept with the lesson: shown again without any call. Erased with the
    account, in its export."""

    __tablename__ = "lesson_recaps"

    id: Mapped[str] = mapped_column(String(40), primary_key=True)  # the lesson session
    student_id: Mapped[str | None] = mapped_column(
        ForeignKey("students.id", ondelete="CASCADE"), index=True, nullable=True
    )
    owner: Mapped[str] = mapped_column(String(80), nullable=False, default="")
    title: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    content: Mapped[str] = mapped_column(Text, nullable=False)  # JSON (generation/recap.Recap)
    cost_usd: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class Replay(Base):
    """B2: the replay of a board shared by a public link (its token: random, never guessed),
    played again with its voice from the cache, without any call. A snapshot taken when the
    student shares: the board's steps (never the first name, never the document), the voice of
    each beat found in the cache, the student's questions only when asked. « Arrêter le
    partage » deletes the row: the link is dead at once. Erased with the account."""

    __tablename__ = "replays"

    token: Mapped[str] = mapped_column(String(32), primary_key=True)
    student_id: Mapped[str] = mapped_column(
        ForeignKey("students.id", ondelete="CASCADE"), index=True, nullable=False
    )
    board_id: Mapped[str] = mapped_column(String(40), nullable=False)  # the lesson session
    title: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    questions: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)  # JSON (app/replay.py)
    preview: Mapped[bytes | None] = mapped_column(LargeBinary, nullable=True)  # JPEG
    views: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class LessonState(Base):
    """R20 (feedback 91): the useful state of a lesson « au fil » being played (header and plan,
    steps sent, answers, recent exchanges, referent, zones, mode, tutor, text of the source
    read: never the document), written in background after each step sent and each decision:
    a lesson survives a restart of the API. Erased with the account; purged 24 h after its
    last activity."""

    __tablename__ = "lesson_states"

    id: Mapped[str] = mapped_column(String(40), primary_key=True)  # the lesson session
    student_id: Mapped[str | None] = mapped_column(
        ForeignKey("students.id", ondelete="CASCADE"), index=True, nullable=True
    )
    owner: Mapped[str] = mapped_column(String(80), nullable=False, default="")
    content: Mapped[str] = mapped_column(Text, nullable=False)  # JSON (generation/durable.py)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, index=True)


class CourseSpace(Base):
    """B3 (DECISIONS 11/12 03 h 10): « Mon examen » becomes a course: the plan of a course sent
    (chapters and notions, changed by the student: renamed, moved, removed, added) and the
    progress of each notion (« À voir », « En cours », « Vue »). Kept with the account as long
    as the text of its course (30 days), both prolonged while the course is used. Erased with
    the account, purged after its days by the daily task (app/entree/espace.py)."""

    __tablename__ = "course_spaces"

    id: Mapped[str] = mapped_column(String(24), primary_key=True)  # the page (`x…`)
    student_id: Mapped[str] = mapped_column(
        ForeignKey("students.id", ondelete="CASCADE"), index=True, nullable=False
    )
    lecture: Mapped[str | None] = mapped_column(String(24), nullable=True)  # the course sent
    title: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    plan: Mapped[str] = mapped_column(Text, nullable=False)  # JSON (app/entree/espace.py)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)


class StartDelay(Base):
    """R26: the exact time lost by a start refused (a lesson « au fil » whose header or step 1
    the code refused): step 1 ready minus the moment the first answer had written it (F2,
    `/cout` → `depart`). Written when step 1 is ready, read by /admin (today, 7 days) instead
    of the estimate from `llm_calls`. A cost trace: erased with the account when it is linked
    to one; none of the cost traces is purged (`llm_calls`, `tts_calls`, `lesson_usage`)."""

    __tablename__ = "start_delays"

    lesson: Mapped[str] = mapped_column(String(64), primary_key=True)  # the lesson session
    student_id: Mapped[str | None] = mapped_column(
        ForeignKey("students.id", ondelete="CASCADE"), index=True, nullable=True
    )
    refused: Mapped[int] = mapped_column(Integer, default=0)  # answers of the start refused
    lost_s: Mapped[float] = mapped_column(Float, default=0.0)
    ready_s: Mapped[float] = mapped_column(Float, default=0.0)  # step 1 ready (from the start)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, index=True)


class BetaRemark(Base):
    """BETA1: a remark written during a lesson (the « Remarque » button of the beta, setting
    BETA_REMARQUES): the student's text (a datum, never an instruction for a model) and where it
    was written (lesson, step, beat, moment, tutor, mode, browser, screen size); no capture.
    Listed on /admin, placed in the O1 export, sent once a day to ADMIN_EMAILS in one recap
    (`digested_at`: the recap that carried it). Erased with the account."""

    __tablename__ = "beta_remarks"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    student_id: Mapped[str | None] = mapped_column(
        ForeignKey("students.id", ondelete="CASCADE"), index=True, nullable=True
    )
    text: Mapped[str] = mapped_column(String(2000), nullable=False)
    lesson: Mapped[str] = mapped_column(String(64), nullable=False, default="", index=True)
    board: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    step: Mapped[str] = mapped_column(String(40), nullable=False, default="")
    beat: Mapped[int | None] = mapped_column(Integer, nullable=True)  # index of the beat
    part: Mapped[str] = mapped_column(String(16), nullable=False, default="")  # beat, ask…
    at_s: Mapped[float | None] = mapped_column(Float, nullable=True)  # s into the lesson
    tutor: Mapped[str] = mapped_column(String(40), nullable=False, default="")
    mode: Mapped[str] = mapped_column(String(40), nullable=False, default="")
    browser: Mapped[str] = mapped_column(String(300), nullable=False, default="")
    screen: Mapped[str] = mapped_column(String(20), nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, index=True)
    digested_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class ReminderSent(Base):
    """A2: a reminder sent (or being sent) to a student: « minutes » (its key: the Monday of
    the week) or « reprendre » (its key: the lesson). Unique: a reminder is never sent twice,
    even after a restart. Also the memory of the frequency (one every 3 days, 2 a week).
    Erased with the account."""

    __tablename__ = "reminders_sent"
    __table_args__ = (UniqueConstraint("student_id", "kind", "key", name="uq_reminders_sent"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    student_id: Mapped[str] = mapped_column(
        ForeignKey("students.id", ondelete="CASCADE"), index=True, nullable=False
    )
    kind: Mapped[str] = mapped_column(String(16), nullable=False)
    key: Mapped[str] = mapped_column(String(64), nullable=False)
    sent_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, index=True)
