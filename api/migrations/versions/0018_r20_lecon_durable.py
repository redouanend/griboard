"""R20 (feedback 91): the state of a lesson « au fil » kept in the database, so that it survives
a restart of the API (a deployment). Erased with the account, purged 24 h after its last
activity.

Revision ID: 0018
Revises: 0017
Create Date: 2026-12-11
"""

import sqlalchemy as sa
from alembic import op

revision = "0018"
down_revision = "0017"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "lesson_states",
        sa.Column("id", sa.String(40), primary_key=True),
        sa.Column(
            "student_id",
            sa.String(32),
            sa.ForeignKey("students.id", ondelete="CASCADE"),
            nullable=True,
        ),
        sa.Column("owner", sa.String(80), nullable=False, server_default=""),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_lesson_states_student_id", "lesson_states", ["student_id"])
    op.create_index("ix_lesson_states_updated_at", "lesson_states", ["updated_at"])


def downgrade() -> None:
    op.drop_index("ix_lesson_states_updated_at", table_name="lesson_states")
    op.drop_index("ix_lesson_states_student_id", table_name="lesson_states")
    op.drop_table("lesson_states")
