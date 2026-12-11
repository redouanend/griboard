"""B1 (DECISIONS 11/12 03 h 10): the writing of the board chosen by the student (« manuscrite »
or « imprimee »), kept on the account so that every device shows the same board.

Revision ID: 0017
Revises: 0016
Create Date: 2026-12-11
"""

import sqlalchemy as sa
from alembic import op

revision = "0017"
down_revision = "0016"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("students", sa.Column("board_writing", sa.String(16), nullable=True))


def downgrade() -> None:
    op.drop_column("students", "board_writing")
