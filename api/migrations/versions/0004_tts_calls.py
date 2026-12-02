"""Journal of the voice calls (S11).

Revision ID: 0004
Revises: 0003
Create Date: 2026-12-02
"""

import sqlalchemy as sa
from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "tts_calls",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("series", sa.String(64), nullable=False),
        sa.Column("code", sa.String(16), nullable=False),
        sa.Column("voice", sa.String(48), nullable=False),
        sa.Column("provider", sa.String(16), nullable=False),
        sa.Column("model", sa.String(64), nullable=False),
        sa.Column("voice_id", sa.String(96), nullable=False),
        sa.Column("phrase", sa.String(48), nullable=False),
        sa.Column("chars", sa.Integer(), nullable=False),
        sa.Column("billed_chars", sa.Integer(), nullable=False),
        sa.Column("input_tokens", sa.Integer(), nullable=False),
        sa.Column("audio_tokens", sa.Integer(), nullable=False),
        sa.Column("duration_s", sa.Float(), nullable=False),
        sa.Column("words", sa.Integer(), nullable=False),
        sa.Column("cost_usd", sa.Float(), nullable=False),
        sa.Column("total_s", sa.Float(), nullable=False),
        sa.Column("outcome", sa.String(16), nullable=False),
        sa.Column("error", sa.String(300), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_tts_calls_series", "tts_calls", ["series"])


def downgrade() -> None:
    op.drop_index("ix_tts_calls_series", table_name="tts_calls")
    op.drop_table("tts_calls")
