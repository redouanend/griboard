"""SEC2: one account per real address. `students.email_key`, the normalized address (no
`+tag`; for Gmail and googlemail.com, no dots either), unique.

Accounts already created twice for one person are never merged: the oldest keeps the key, the
others keep None (still signed in by their own address; listed in /admin, « Comptes en
double »).

Revision ID: 0025
Revises: 0024
Create Date: 2026-12-16
"""

import sqlalchemy as sa
from alembic import op

revision = "0025"
down_revision = "0024"
branch_labels = None
depends_on = None

GMAIL = ("gmail.com", "googlemail.com")


def email_key(email: str) -> str:
    """A copy of `app.accounts.service.email_key` (a migration never imports the app)."""
    raw_local, _, domain = email.strip().lower().rpartition("@")
    local = raw_local.split("+", 1)[0]
    if domain in GMAIL:
        local, domain = local.replace(".", ""), "gmail.com"
    return f"{local or raw_local}@{domain}"


def upgrade() -> None:
    op.add_column("students", sa.Column("email_key", sa.String(254), nullable=True))
    bind = op.get_bind()
    rows = bind.execute(
        sa.text("SELECT id, email FROM students ORDER BY created_at, id")
    ).fetchall()
    taken: set[str] = set()
    for student_id, email in rows:
        key = email_key(email or "")
        if key in taken:
            continue  # a duplicate: no key (never merged)
        taken.add(key)
        bind.execute(
            sa.text("UPDATE students SET email_key = :key WHERE id = :id"),
            {"key": key, "id": student_id},
        )
    op.create_index("ix_students_email_key", "students", ["email_key"], unique=True)


def downgrade() -> None:
    op.drop_index("ix_students_email_key", table_name="students")
    op.drop_column("students", "email_key")
