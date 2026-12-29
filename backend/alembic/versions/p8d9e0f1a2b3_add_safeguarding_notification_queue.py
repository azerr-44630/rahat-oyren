"""Add generic safeguarding notification delivery queue.

Revision ID: p8d9e0f1a2b3
Revises: n7c8d9e0f1a
Create Date: 2026-12-29
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "p8d9e0f1a2b3"
down_revision: Union[str, Sequence[str], None] = "n7c8d9e0f1a"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "safeguarding_notifications",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("referral_id", sa.Uuid(), nullable=False),
        sa.Column("recipient_user_id", sa.Uuid(), nullable=False),
        sa.Column("kind", sa.String(length=24), nullable=False),
        sa.Column("status", sa.String(length=16), server_default="pending", nullable=False),
        sa.Column("attempts", sa.Integer(), server_default="0", nullable=False),
        sa.Column("next_attempt_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("last_error", sa.String(length=80), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("sent_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "kind IN ('new_referral', 'assignment', 'escalation', 'urgent')",
            name="ck_safeguarding_notifications_kind",
        ),
        sa.CheckConstraint(
            "status IN ('pending', 'sent', 'failed')",
            name="ck_safeguarding_notifications_status",
        ),
        sa.CheckConstraint("attempts >= 0", name="ck_safeguarding_notifications_attempts"),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["referral_id"], ["safeguarding_referrals.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["recipient_user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "referral_id", "recipient_user_id", "kind",
            name="uq_safeguarding_notifications_referral_recipient_kind",
        ),
    )
    op.create_index(
        "ix_safeguarding_notifications_due",
        "safeguarding_notifications",
        ["status", "next_attempt_at"],
    )


def downgrade() -> None:
    op.drop_index("ix_safeguarding_notifications_due", table_name="safeguarding_notifications")
    op.drop_table("safeguarding_notifications")
