"""B0h (DECISIONS 10/12 01 h, « page /admin complète »): the payments and refunds received from
Stripe (the revenue of /admin), and the cancellation planned at the end of the period (the
customer portal).

Revision ID: 0012
Revises: 0011
Create Date: 2026-12-10
"""

import sqlalchemy as sa
from alembic import op

revision = "0012"
down_revision = "0011"
branch_labels = None
depends_on = None

TZ = sa.DateTime(timezone=True)


def upgrade() -> None:
    with op.batch_alter_table("students") as table:
        table.add_column(
            sa.Column(
                "cancel_at_period_end", sa.Boolean(), nullable=False, server_default=sa.false()
            )
        )
    op.create_table(
        "payments",
        sa.Column("id", sa.String(96), primary_key=True),
        sa.Column(
            "student_id",
            sa.String(32),
            sa.ForeignKey("students.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("plan", sa.String(16), nullable=False),
        sa.Column("kind", sa.String(16), nullable=False),
        sa.Column("amount_cents", sa.Integer(), nullable=False),
        sa.Column("currency", sa.String(8), nullable=False),
        sa.Column("payment_intent", sa.String(80), nullable=True),
        sa.Column("created_at", TZ, nullable=False),
    )
    op.create_index("ix_payments_student_id", "payments", ["student_id"])
    op.create_index("ix_payments_payment_intent", "payments", ["payment_intent"])
    op.create_index("ix_payments_created_at", "payments", ["created_at"])


def downgrade() -> None:
    op.drop_index("ix_payments_created_at", table_name="payments")
    op.drop_index("ix_payments_payment_intent", table_name="payments")
    op.drop_index("ix_payments_student_id", table_name="payments")
    op.drop_table("payments")
    with op.batch_alter_table("students") as table:
        table.drop_column("cancel_at_period_end")
