"""Add isolated system audit events for safeguarding referrals.

Revision ID: n7c8d9e0f1a
Revises: m6b7c8d9e0f1
Create Date: 2026-12-29
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "n7c8d9e0f1a"
down_revision: Union[str, Sequence[str], None] = "m6b7c8d9e0f1"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "safeguarding_system_events",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("referral_id", sa.Uuid(), nullable=False),
        sa.Column("actor_id", sa.Uuid(), nullable=True),
        sa.Column("actor_kind", sa.String(length=16), server_default="system", nullable=False),
        sa.Column("action", sa.String(length=64), nullable=False),
        sa.Column("details", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint(
            "actor_kind IN ('system', 'psychologist', 'director')",
            name="ck_safeguarding_system_events_actor_kind",
        ),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["referral_id"], ["safeguarding_referrals.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["actor_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_safeguarding_system_events_org_created",
        "safeguarding_system_events",
        ["organization_id", "created_at"],
    )
    op.create_index(
        "ix_safeguarding_system_events_referral",
        "safeguarding_system_events",
        ["referral_id", "created_at"],
    )


def downgrade() -> None:
    op.drop_index("ix_safeguarding_system_events_referral", table_name="safeguarding_system_events")
    op.drop_index("ix_safeguarding_system_events_org_created", table_name="safeguarding_system_events")
    op.drop_table("safeguarding_system_events")
