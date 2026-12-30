"""Add request-idempotent Rahat AI quota ledger.

Revision ID: m6b7c8d9e0f1
Revises: l5a6b7c8d9e0
Create Date: 2026-12-30
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "m6b7c8d9e0f1"
down_revision: Union[str, Sequence[str], None] = "l5a6b7c8d9e0"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "rahat_ai_quota_ledger",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("learner_id", sa.Uuid(), nullable=False),
        sa.Column("request_id", sa.Uuid(), nullable=False),
        sa.Column("idempotency_key", sa.String(length=128), nullable=False),
        sa.Column("quota_date", sa.Date(), nullable=False),
        sa.Column("status", sa.String(length=16), server_default="reserved", nullable=False),
        sa.Column("reserved_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("committed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("refunded_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint(
            "status IN ('reserved', 'committed', 'refunded')",
            name="ck_rahat_ai_quota_status",
        ),
        sa.ForeignKeyConstraint(["learner_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("learner_id", "idempotency_key", name="uq_rahat_ai_quota_learner_idempotency_key"),
        sa.UniqueConstraint("request_id", name="uq_rahat_ai_quota_request_id"),
    )
    op.create_index(
        "ix_rahat_ai_quota_ledger_learner_id",
        "rahat_ai_quota_ledger",
        ["learner_id"],
        unique=False,
    )
    op.create_index(
        "ix_rahat_ai_quota_learner_date_status",
        "rahat_ai_quota_ledger",
        ["learner_id", "quota_date", "status"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_rahat_ai_quota_learner_date_status", table_name="rahat_ai_quota_ledger")
    op.drop_index("ix_rahat_ai_quota_ledger_learner_id", table_name="rahat_ai_quota_ledger")
    op.drop_table("rahat_ai_quota_ledger")
