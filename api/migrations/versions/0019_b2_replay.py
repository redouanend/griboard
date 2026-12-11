"""B2 (DECISIONS 11/12 03 h 10): the replay of a board shared by a public link (random token),
played again with its voice from the cache. « Arrêter le partage » deletes the row. Erased with
the account.

Follows R20's 0018 (`lesson_states`, purged 24 h after the last activity: a replay keeps its
own snapshot in its table, never relies on it).

Revision ID: 0019
Revises: 0018
Create Date: 2026-12-11
"""

import sqlalchemy as sa
from alembic import op

revision = "0019"
down_revision = "0018"
branch_labels = None
depends_on = None

TZ = sa.DateTime(timezone=True)


def upgrade() -> None:
    op.create_table(
        "replays",
        sa.Column("token", sa.String(32), primary_key=True),
        sa.Column(
            "student_id",
            sa.String(32),
            sa.ForeignKey("students.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("board_id", sa.String(40), nullable=False),
        sa.Column("title", sa.String(120), nullable=False, server_default=""),
        sa.Column("questions", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("preview", sa.LargeBinary(), nullable=True),
        sa.Column("views", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", TZ, nullable=False),
        sa.Column("updated_at", TZ, nullable=False),
    )
    op.create_index("ix_replays_student_id", "replays", ["student_id"])


def downgrade() -> None:
    op.drop_index("ix_replays_student_id", table_name="replays")
    op.drop_table("replays")
