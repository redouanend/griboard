"""Step written by each call (S08k, lesson « au fil »).

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-01
"""

import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "llm_calls", sa.Column("step", sa.String(40), nullable=False, server_default="")
    )


def downgrade() -> None:
    op.drop_column("llm_calls", "step")
