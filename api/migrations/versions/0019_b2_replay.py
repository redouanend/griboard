"""B2 (DECISIONS 11/12 03 h 10): the replay of a board shared by a public link (random token),
played again with its voice from the cache. « Arrêter le partage » deletes the row. Erased with
the account.

0018 is R20's (the state of the lessons kept in the database), made in parallel: while R20 is
not merged, this one follows 0017. Merged after R20: `down_revision = "0018"` (one head).

Revision ID: 0019
Revises: 0017
Create Date: 2026-12-11
"""

import sqlalchemy as sa
from alembic import op

revision = "0019"
down_revision = "0017"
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
