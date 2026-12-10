"""C1 (review of the night of 10/12, M7): the lessons started before B0f have their minutes
already counted (`minutes`) but `debited` at 0 (column added by 0010): reopened, their first
report would take those minutes again. `debited = minutes` for them.

Revision ID: 0014
Revises: 0013
Create Date: 2026-12-10
"""

from alembic import op

revision = "0014"
down_revision = "0013"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        "UPDATE lesson_usage SET debited = minutes "
        "WHERE (debited IS NULL OR debited = 0) AND minutes > 0"
    )


def downgrade() -> None:
    pass  # nothing to undo: `debited` only says what was already counted
