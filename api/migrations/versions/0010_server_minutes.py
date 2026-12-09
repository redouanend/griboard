"""Minutes debited by the server, grace period (B0f): a lesson's served and debited minutes,
the failed renewal of a subscription.

Revision ID: 0010
Revises: 0009
Create Date: 2026-12-10
"""

import sqlalchemy as sa
from alembic import op

revision = "0010"
down_revision = "0009"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("lesson_usage") as table:
        table.add_column(sa.Column("served_min", sa.Float(), nullable=False, server_default="0"))
        table.add_column(sa.Column("debited", sa.Float(), nullable=False, server_default="0"))
    with op.batch_alter_table("students") as table:
        table.add_column(sa.Column("payment_failed_at", sa.DateTime(timezone=True), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("students") as table:
        table.drop_column("payment_failed_at")
    with op.batch_alter_table("lesson_usage") as table:
        table.drop_column("debited")
        table.drop_column("served_min")
