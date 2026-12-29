"""Track assignment time for safeguarding acknowledgement SLA.

Revision ID: q9e0f1a2b3c4
Revises: p8d9e0f1a2b3
Create Date: 2026-12-29
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "q9e0f1a2b3c4"
down_revision: Union[str, Sequence[str], None] = "p8d9e0f1a2b3"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "safeguarding_referrals",
        sa.Column("assigned_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index(
        "ix_safeguarding_referrals_sla",
        "safeguarding_referrals",
        ["status", "assigned_at"],
    )


def downgrade() -> None:
    op.drop_index("ix_safeguarding_referrals_sla", table_name="safeguarding_referrals")
    op.drop_column("safeguarding_referrals", "assigned_at")
