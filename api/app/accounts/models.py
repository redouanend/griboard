"""Tables of the accounts (B0a, migration 0006).

Only hashes of the secrets are stored (session, magic link, device, trial keys): a copy of the
database lets nobody sign in. Times are UTC.
"""

from datetime import UTC, datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    String,
)
from sqlalchemy.orm import Mapped, mapped_column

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
    display_name: Mapped[str | None] = mapped_column(String(80), nullable=True)
    declared_age: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    last_login_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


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
