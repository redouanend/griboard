"""B3 (DECISIONS 11/12 03 h 10): « Mon examen » becomes a course: its plan (chapters and
notions, changed by the student) and the progress of each notion, kept with the account as long
as the text of its course (30 days, prolonged while it is used). Erased with the account.

Follows B2's 0019.

Revision ID: 0020
Revises: 0019
Create Date: 2026-12-11
"""

import sqlalchemy as sa
from alembic import op

revision = "0020"
down_revision = "0019"
branch_labels = None
depends_on = None

TZ = sa.DateTime(timezone=True)


def upgrade() -> None:
    op.create_table(
        "course_spaces",
        sa.Column("id", sa.String(24), primary_key=True),
        sa.Column(
            "student_id",
            sa.String(32),
            sa.ForeignKey("students.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("lecture", sa.String(24), nullable=True),
        sa.Column("title", sa.String(200), nullable=False, server_default=""),
        sa.Column("plan", sa.Text(), nullable=False),
        sa.Column("created_at", TZ, nullable=False),
        sa.Column("updated_at", TZ, nullable=False),
        sa.Column("expires_at", TZ, nullable=False),
    )
    op.create_index("ix_course_spaces_student_id", "course_spaces", ["student_id"])
    op.create_index("ix_course_spaces_expires_at", "course_spaces", ["expires_at"])


def downgrade() -> None:
    op.drop_index("ix_course_spaces_expires_at", table_name="course_spaces")
    op.drop_index("ix_course_spaces_student_id", table_name="course_spaces")
    op.drop_table("course_spaces")
