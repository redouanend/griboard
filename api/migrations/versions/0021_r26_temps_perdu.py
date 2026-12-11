"""R26: the exact time lost by each start refused (`start_delays`), read by /admin instead of
the estimate from `llm_calls`. Erased with the account when it is linked to one.

Follows B3's 0020.

Revision ID: 0021
Revises: 0020
Create Date: 2026-12-11
"""

import sqlalchemy as sa
from alembic import op

revision = "0021"
down_revision = "0020"
branch_labels = None
depends_on = None

TZ = sa.DateTime(timezone=True)


def upgrade() -> None:
    op.create_table(
        "start_delays",
        sa.Column("lesson", sa.String(64), primary_key=True),
        sa.Column(
            "student_id",
            sa.String(32),
            sa.ForeignKey("students.id", ondelete="CASCADE"),
            nullable=True,
        ),
        sa.Column("refused", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("lost_s", sa.Float(), nullable=False, server_default="0"),
        sa.Column("ready_s", sa.Float(), nullable=False, server_default="0"),
        sa.Column("created_at", TZ, nullable=False),
    )
    op.create_index("ix_start_delays_student_id", "start_delays", ["student_id"])
    op.create_index("ix_start_delays_created_at", "start_delays", ["created_at"])


def downgrade() -> None:
    op.drop_index("ix_start_delays_created_at", table_name="start_delays")
    op.drop_index("ix_start_delays_student_id", table_name="start_delays")
    op.drop_table("start_delays")
