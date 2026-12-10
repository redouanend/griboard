"""T1 (DECISIONS 10/12 3 h 30, « Grille à trois offres »): the plans are now
`<offre>_<periode>` (`essentiel_trimestriel`: 21 characters), longer than 16.

Revision ID: 0013
Revises: 0012
Create Date: 2026-12-10
"""

import sqlalchemy as sa
from alembic import op

revision = "0013"
down_revision = "0012"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("students") as table:
        table.alter_column(
            "plan", existing_type=sa.String(16), type_=sa.String(32), existing_nullable=True
        )
    with op.batch_alter_table("payments") as table:
        table.alter_column(
            "plan", existing_type=sa.String(16), type_=sa.String(32), existing_nullable=False
        )


def downgrade() -> None:
    with op.batch_alter_table("payments") as table:
        table.alter_column(
            "plan", existing_type=sa.String(32), type_=sa.String(16), existing_nullable=False
        )
    with op.batch_alter_table("students") as table:
        table.alter_column(
            "plan", existing_type=sa.String(32), type_=sa.String(16), existing_nullable=True
        )
