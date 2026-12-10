"""B0g (feedback of the test of 10/12, decisions of 09/12): the age is no longer typed (the box
« J'ai 15 ans ou plus » of the CGU says it), the first name asked once at the first sign-in,
and the warning before an inactive account is erased (3 years); the normal minutes of the
steps shown of a lesson (DECISIONS 10/12: skipping steps does not save minutes) and the time
waiting on a step without any action (2 minutes counted at most).

Revision ID: 0011
Revises: 0010
Create Date: 2026-12-10
"""

import sqlalchemy as sa
from alembic import op

revision = "0011"
down_revision = "0010"
branch_labels = None
depends_on = None

TZ = sa.DateTime(timezone=True)


def upgrade() -> None:
    with op.batch_alter_table("students") as table:
        table.alter_column("declared_age", existing_type=sa.Integer(), nullable=True)
        table.add_column(sa.Column("name_asked_at", TZ, nullable=True))
        table.add_column(sa.Column("inactive_warned_at", TZ, nullable=True))
    # the accounts created before: their name was never asked (asked once at their next visit)
    with op.batch_alter_table("lesson_usage") as table:
        table.add_column(sa.Column("normal_min", sa.Float(), nullable=False, server_default="0"))
        table.add_column(sa.Column("idle_ms", sa.Integer(), nullable=False, server_default="0"))


def downgrade() -> None:
    with op.batch_alter_table("lesson_usage") as table:
        table.drop_column("idle_ms")
        table.drop_column("normal_min")
    with op.batch_alter_table("students") as table:
        table.drop_column("inactive_warned_at")
        table.drop_column("name_asked_at")
    # accounts created without an age get the minimum (the box said « 15 ans ou plus »)
    op.execute("UPDATE students SET declared_age = 15 WHERE declared_age IS NULL")
    with op.batch_alter_table("students") as table:
        table.alter_column("declared_age", existing_type=sa.Integer(), nullable=False)
