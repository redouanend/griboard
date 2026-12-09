"""Legal (B0e): the consents (CGU at the creation of an account, CGV at a purchase) and the
reports of « Signaler un problème ».

Revision ID: 0009
Revises: 0008
Create Date: 2026-12-09
"""

import sqlalchemy as sa
from alembic import op

revision = "0009"
down_revision = "0008"
branch_labels = None
depends_on = None

TZ = sa.DateTime(timezone=True)


def upgrade() -> None:
    with op.batch_alter_table("students") as table:
        table.add_column(sa.Column("terms_version", sa.String(16), nullable=True))
        table.add_column(sa.Column("terms_at", TZ, nullable=True))
        table.add_column(sa.Column("sales_terms_version", sa.String(16), nullable=True))
        table.add_column(sa.Column("sales_terms_at", TZ, nullable=True))
    with op.batch_alter_table("login_requests") as table:
        table.add_column(sa.Column("terms_version", sa.String(16), nullable=True))
    op.create_table(
        "reports",
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column(
            "student_id",
            sa.String(32),
            sa.ForeignKey("students.id", ondelete="CASCADE"),
            nullable=True,
        ),
        sa.Column("category", sa.String(16), nullable=False),
        sa.Column("text", sa.String(2000), nullable=False),
        sa.Column("lesson", sa.String(40), nullable=False),
        sa.Column("board", sa.String(120), nullable=False),
        sa.Column("step", sa.String(40), nullable=False),
        sa.Column("page", sa.String(200), nullable=False),
        sa.Column("created_at", TZ, nullable=False),
    )
    op.create_index("ix_reports_student_id", "reports", ["student_id"])
    op.create_index("ix_reports_created_at", "reports", ["created_at"])


def downgrade() -> None:
    op.drop_index("ix_reports_created_at", table_name="reports")
    op.drop_index("ix_reports_student_id", table_name="reports")
    op.drop_table("reports")
    with op.batch_alter_table("login_requests") as table:
        table.drop_column("terms_version")
    with op.batch_alter_table("students") as table:
        for name in ("sales_terms_at", "sales_terms_version", "terms_at", "terms_version"):
            table.drop_column(name)
