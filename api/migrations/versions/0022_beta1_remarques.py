"""BETA1: the remarks written during a lesson (`beta_remarks`), listed on /admin, placed in
the O1 export and sent once a day to the admins. Erased with the account.

Follows R26's 0021.

Revision ID: 0022
Revises: 0021
Create Date: 2026-12-15
"""

import sqlalchemy as sa
from alembic import op

revision = "0022"
down_revision = "0021"
branch_labels = None
depends_on = None

TZ = sa.DateTime(timezone=True)


def upgrade() -> None:
    op.create_table(
        "beta_remarks",
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column(
            "student_id",
            sa.String(32),
            sa.ForeignKey("students.id", ondelete="CASCADE"),
            nullable=True,
        ),
        sa.Column("text", sa.String(2000), nullable=False),
        sa.Column("lesson", sa.String(64), nullable=False, server_default=""),
        sa.Column("board", sa.String(120), nullable=False, server_default=""),
        sa.Column("step", sa.String(40), nullable=False, server_default=""),
        sa.Column("beat", sa.Integer(), nullable=True),
        sa.Column("part", sa.String(16), nullable=False, server_default=""),
        sa.Column("at_s", sa.Float(), nullable=True),
        sa.Column("tutor", sa.String(40), nullable=False, server_default=""),
        sa.Column("mode", sa.String(40), nullable=False, server_default=""),
        sa.Column("browser", sa.String(300), nullable=False, server_default=""),
        sa.Column("screen", sa.String(20), nullable=False, server_default=""),
        sa.Column("created_at", TZ, nullable=False),
        sa.Column("digested_at", TZ, nullable=True),
    )
    op.create_index("ix_beta_remarks_student_id", "beta_remarks", ["student_id"])
    op.create_index("ix_beta_remarks_lesson", "beta_remarks", ["lesson"])
    op.create_index("ix_beta_remarks_created_at", "beta_remarks", ["created_at"])


def downgrade() -> None:
    op.drop_index("ix_beta_remarks_created_at", table_name="beta_remarks")
    op.drop_index("ix_beta_remarks_lesson", table_name="beta_remarks")
    op.drop_index("ix_beta_remarks_student_id", table_name="beta_remarks")
    op.drop_table("beta_remarks")
