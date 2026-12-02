"""Voice of the lessons (S11c): cache of the audio said, lesson and student of a voice call.

Revision ID: 0005
Revises: 0004
Create Date: 2026-12-02
"""

import sqlalchemy as sa
from alembic import op

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "tts_cache",
        sa.Column("hash", sa.String(32), primary_key=True),
        sa.Column("voice", sa.String(48), nullable=False),
        sa.Column("provider", sa.String(16), nullable=False),
        sa.Column("model", sa.String(64), nullable=False),
        sa.Column("chars", sa.Integer(), nullable=False),
        sa.Column("ext", sa.String(8), nullable=False),
        sa.Column("duration_s", sa.Float(), nullable=False),
        sa.Column("words", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.add_column(
        "tts_calls", sa.Column("lesson", sa.String(32), nullable=False, server_default="")
    )
    op.add_column(
        "tts_calls", sa.Column("student", sa.String(64), nullable=False, server_default="")
    )
    op.create_index("ix_tts_calls_lesson", "tts_calls", ["lesson"])
    op.create_index("ix_tts_calls_student", "tts_calls", ["student"])


def downgrade() -> None:
    op.drop_index("ix_tts_calls_student", table_name="tts_calls")
    op.drop_index("ix_tts_calls_lesson", table_name="tts_calls")
    op.drop_column("tts_calls", "student")
    op.drop_column("tts_calls", "lesson")
    op.drop_table("tts_cache")
