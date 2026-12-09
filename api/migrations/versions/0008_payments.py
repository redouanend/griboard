"""Payment (B0c): the Stripe customer of an account, its plan's minutes, the events handled.

Revision ID: 0008
Revises: 0007
Create Date: 2026-12-09
"""

import sqlalchemy as sa
from alembic import op

revision = "0008"
down_revision = "0007"
branch_labels = None
depends_on = None

TZ = sa.DateTime(timezone=True)


def upgrade() -> None:
    with op.batch_alter_table("students") as table:
        table.add_column(sa.Column("stripe_customer_id", sa.String(64), nullable=True))
        table.add_column(sa.Column("stripe_subscription_id", sa.String(64), nullable=True))
        table.add_column(sa.Column("plan_minutes", sa.Float(), nullable=True))
        table.add_column(sa.Column("student_declared_at", TZ, nullable=True))
        table.create_index("ix_students_stripe_customer_id", ["stripe_customer_id"], unique=True)
    op.create_table(
        "stripe_events",
        sa.Column("id", sa.String(80), primary_key=True),
        sa.Column("type", sa.String(80), nullable=False),
        sa.Column("outcome", sa.String(24), nullable=False),
        sa.Column("received_at", TZ, nullable=False),
    )


def downgrade() -> None:
    op.drop_table("stripe_events")
    with op.batch_alter_table("students") as table:
        table.drop_index("ix_students_stripe_customer_id")
        for name in (
            "student_declared_at",
            "plan_minutes",
            "stripe_subscription_id",
            "stripe_customer_id",
        ):
            table.drop_column(name)
