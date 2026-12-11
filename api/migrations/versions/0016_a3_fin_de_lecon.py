"""A3 (DECISIONS 11/12 03 h 05): the end of a lesson: its rating (1 to 5 stars, an optional
comment, once per lesson) and its recap (kept with the lesson: shown again without a call).
Both erased with the account.

Revision ID: 0016
Revises: 0015
Create Date: 2026-12-11
"""

import sqlalchemy as sa
from alembic import op

revision = "0016"
down_revision = "0015"
branch_labels = None
depends_on = None

TZ = sa.DateTime(timezone=True)


def _student() -> sa.Column:
    return sa.Column(
        "student_id",
        sa.String(32),
        sa.ForeignKey("students.id", ondelete="CASCADE"),
        nullable=True,
    )


def upgrade() -> None:
    op.create_table(
        "lesson_ratings",
        sa.Column("id", sa.String(40), primary_key=True),
        _student(),
        sa.Column("owner", sa.String(80), nullable=False, server_default=""),
        sa.Column("title", sa.String(120), nullable=False, server_default=""),
        sa.Column("stars", sa.Integer(), nullable=False),
        sa.Column("comment", sa.String(500), nullable=False, server_default=""),
        sa.Column("created_at", TZ, nullable=False),
    )
    op.create_index("ix_lesson_ratings_student_id", "lesson_ratings", ["student_id"])
    op.create_index("ix_lesson_ratings_created_at", "lesson_ratings", ["created_at"])
    op.create_table(
        "lesson_recaps",
        sa.Column("id", sa.String(40), primary_key=True),
        _student(),
        sa.Column("owner", sa.String(80), nullable=False, server_default=""),
        sa.Column("title", sa.String(120), nullable=False, server_default=""),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("cost_usd", sa.Float(), nullable=False, server_default="0"),
        sa.Column("created_at", TZ, nullable=False),
    )
    op.create_index("ix_lesson_recaps_student_id", "lesson_recaps", ["student_id"])


def downgrade() -> None:
    op.drop_index("ix_lesson_recaps_student_id", table_name="lesson_recaps")
    op.drop_table("lesson_recaps")
    op.drop_index("ix_lesson_ratings_created_at", table_name="lesson_ratings")
    op.drop_index("ix_lesson_ratings_student_id", table_name="lesson_ratings")
    op.drop_table("lesson_ratings")
