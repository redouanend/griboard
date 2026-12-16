"""A2: the reminders by e-mail. `students.reminders` (on by default: « Recevoir des rappels »,
the one-click unsubscribe) and `reminders_sent` (each reminder once: its kind and key unique per
student; also the memory of the frequency).

Follows A1's 0022 (0023 is kept for BETA1: once it is in main, this one follows it).

Revision ID: 0024
Revises: 0022
Create Date: 2026-12-15
"""

import sqlalchemy as sa
from alembic import op

revision = "0024"
down_revision = "0022"
branch_labels = None
depends_on = None

TZ = sa.DateTime(timezone=True)


def upgrade() -> None:
    op.add_column(
        "students",
        sa.Column("reminders", sa.Boolean(), nullable=False, server_default=sa.true()),
    )
    op.create_table(
        "reminders_sent",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column(
            "student_id",
            sa.String(32),
            sa.ForeignKey("students.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("kind", sa.String(16), nullable=False),
        sa.Column("key", sa.String(64), nullable=False),
        sa.Column("sent_at", TZ, nullable=False),
        sa.UniqueConstraint("student_id", "kind", "key", name="uq_reminders_sent"),
    )
    op.create_index("ix_reminders_sent_student_id", "reminders_sent", ["student_id"])
    op.create_index("ix_reminders_sent_sent_at", "reminders_sent", ["sent_at"])


def downgrade() -> None:
    op.drop_index("ix_reminders_sent_sent_at", table_name="reminders_sent")
    op.drop_index("ix_reminders_sent_student_id", table_name="reminders_sent")
    op.drop_table("reminders_sent")
    op.drop_column("students", "reminders")
