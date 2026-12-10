"""V1 (DECISIONS 10/12 17 h 50): the text extracted from a course sent (never the file), kept
30 days on the account (« Mon examen », « Une autre notion du cours »), erased with it.

Revision ID: 0015
Revises: 0014
Create Date: 2026-12-10
"""

import sqlalchemy as sa
from alembic import op

revision = "0015"
down_revision = "0014"
branch_labels = None
depends_on = None

TZ = sa.DateTime(timezone=True)


def upgrade() -> None:
    op.create_table(
        "course_texts",
        sa.Column("id", sa.String(24), primary_key=True),
        sa.Column(
            "student_id",
            sa.String(32),
            sa.ForeignKey("students.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("kind", sa.String(16), nullable=False),
        sa.Column("name", sa.String(200), nullable=False, server_default=""),
        sa.Column("title", sa.String(200), nullable=False, server_default=""),
        sa.Column("total_pages", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("pages", sa.Text(), nullable=False),
        sa.Column("exam", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", TZ, nullable=False),
        sa.Column("expires_at", TZ, nullable=False),
    )
    op.create_index("ix_course_texts_student_id", "course_texts", ["student_id"])
    op.create_index("ix_course_texts_expires_at", "course_texts", ["expires_at"])


def downgrade() -> None:
    op.drop_index("ix_course_texts_expires_at", table_name="course_texts")
    op.drop_index("ix_course_texts_student_id", table_name="course_texts")
    op.drop_table("course_texts")
