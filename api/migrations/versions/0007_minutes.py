"""Minutes of lesson (B0b): balances of the students, minutes without an account, lessons.

Revision ID: 0007
Revises: 0006
Create Date: 2026-12-09
"""

import sqlalchemy as sa
from alembic import op

revision = "0007"
down_revision = "0006"
branch_labels = None
depends_on = None

TZ = sa.DateTime(timezone=True)


def upgrade() -> None:
    with op.batch_alter_table("students") as table:
        table.add_column(sa.Column("offered_min", sa.Float(), nullable=False, server_default="0"))
        table.add_column(sa.Column("week_key", sa.String(10), nullable=False, server_default=""))
        table.add_column(sa.Column("week_used", sa.Float(), nullable=False, server_default="0"))
        table.add_column(sa.Column("plan", sa.String(16), nullable=True))
        table.add_column(sa.Column("plan_started_at", TZ, nullable=True))
        table.add_column(sa.Column("plan_ends_at", TZ, nullable=True))
        table.add_column(sa.Column("period_key", sa.String(32), nullable=False, server_default=""))
        table.add_column(sa.Column("period_used", sa.Float(), nullable=False, server_default="0"))
        table.add_column(sa.Column("bonus_at", TZ, nullable=True))
    with op.batch_alter_table("devices") as table:
        table.add_column(sa.Column("anon_min", sa.Float(), nullable=False, server_default="0"))
    op.create_table(
        "lesson_usage",
        sa.Column("id", sa.String(40), primary_key=True),
        sa.Column(
            "student_id",
            sa.String(32),
            sa.ForeignKey("students.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("device_id", sa.String(64), nullable=True),
        sa.Column("started_at", TZ, nullable=False),
        sa.Column("last_event_at", TZ, nullable=False),
        sa.Column("minutes", sa.Float(), nullable=False),
        sa.Column("hidden_ms", sa.Integer(), nullable=False),
    )
    op.create_index("ix_lesson_usage_student_id", "lesson_usage", ["student_id"])
    op.create_index("ix_lesson_usage_started_at", "lesson_usage", ["started_at"])


def downgrade() -> None:
    op.drop_index("ix_lesson_usage_started_at", "lesson_usage")
    op.drop_index("ix_lesson_usage_student_id", "lesson_usage")
    op.drop_table("lesson_usage")
    with op.batch_alter_table("devices") as table:
        table.drop_column("anon_min")
    with op.batch_alter_table("students") as table:
        for name in (
            "bonus_at",
            "period_used",
            "period_key",
            "plan_ends_at",
            "plan_started_at",
            "plan",
            "week_used",
            "week_key",
            "offered_min",
        ):
            table.drop_column(name)
