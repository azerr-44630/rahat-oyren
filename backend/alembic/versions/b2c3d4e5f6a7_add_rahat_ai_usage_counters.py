"""Add durable daily Rahat AI usage counters.

Revision ID: b2c3d4e5f6a7
Revises: a1b2c3d4e5f6
Create Date: 2026-12-09 00:05:00
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "b2c3d4e5f6a7"
down_revision: Union[str, Sequence[str], None] = "a1b2c3d4e5f6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

def upgrade() -> None:
    op.create_table(
        "rahat_ai_usage_counters",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("learner_id", sa.Uuid(), nullable=False),
        sa.Column("usage_date", sa.Date(), nullable=False),
        sa.Column("request_count", sa.Integer(), server_default="0", nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("request_count >= 0", name="ck_rahat_ai_usage_request_count"),
        sa.ForeignKeyConstraint(["learner_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("learner_id", "usage_date", name="uq_rahat_ai_usage_learner_date"),
    )
    op.create_index("ix_rahat_ai_usage_counters_learner_id", "rahat_ai_usage_counters", ["learner_id"], unique=False)

def downgrade() -> None:
    op.drop_index("ix_rahat_ai_usage_counters_learner_id", table_name="rahat_ai_usage_counters")
    op.drop_table("rahat_ai_usage_counters")
