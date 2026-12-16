"""A1: the e-mails to the students sent once: the welcome (`welcome_sent_at`) and the warning
« minutes bientôt épuisées » (`low_warned_at`, None again once the balance went back up).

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
    op.add_column("students", sa.Column("welcome_sent_at", TZ, nullable=True))
    op.add_column("students", sa.Column("low_warned_at", TZ, nullable=True))


def downgrade() -> None:
    op.drop_column("students", "low_warned_at")
    op.drop_column("students", "welcome_sent_at")
