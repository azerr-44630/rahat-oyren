"""Add school psychologist safeguarding referrals and role.

Revision ID: m6b7c8d9e0f1
Revises: l5a6b7c8d9e0
Create Date: 2026-12-29
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "m6b7c8d9e0f1"
down_revision: Union[str, Sequence[str], None] = "l5a6b7c8d9e0"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("organization_memberships") as batch_op:
        batch_op.drop_constraint("ck_organization_memberships_role", type_="check")
        batch_op.create_check_constraint(
            "ck_organization_memberships_role",
            "role IN ('director', 'deputy', 'teacher', 'psychologist', 'student')",
        )

    op.create_table(
        "safeguarding_referrals",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("learner_id", sa.Uuid(), nullable=False),
        sa.Column("assigned_to", sa.Uuid(), nullable=True),
        sa.Column("created_by", sa.Uuid(), nullable=True),
        sa.Column("source", sa.String(length=24), server_default="ai_signal", nullable=False),
        sa.Column("risk_level", sa.String(length=16), nullable=False),
        sa.Column("categories", sa.JSON(), server_default="[]", nullable=False),
        sa.Column("reason_codes", sa.JSON(), server_default="[]", nullable=False),
        sa.Column("status", sa.String(length=24), server_default="pending_assignment", nullable=False),
        sa.Column("resolution_code", sa.String(length=32), nullable=True),
        sa.Column("acknowledged_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("closed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "source IN ('ai_signal')",
            name="ck_safeguarding_referrals_source",
        ),
        sa.CheckConstraint(
            "risk_level IN ('support', 'serious', 'urgent')",
            name="ck_safeguarding_referrals_risk_level",
        ),
        sa.CheckConstraint(
            "status IN ('pending_assignment', 'pending', 'acknowledged', 'in_progress', 'closed', 'escalated')",
            name="ck_safeguarding_referrals_status",
        ),
        sa.CheckConstraint(
            "resolution_code IS NULL OR resolution_code IN ('support_provided', 'referred_to_service', 'no_contact', 'duplicate', 'false_positive', 'other')",
            name="ck_safeguarding_referrals_resolution",
        ),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["learner_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["assigned_to"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["created_by"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_safeguarding_referrals_organization_id", "safeguarding_referrals", ["organization_id"])
    op.create_index("ix_safeguarding_referrals_learner_id", "safeguarding_referrals", ["learner_id"])
    op.create_index("ix_safeguarding_referrals_assigned_to", "safeguarding_referrals", ["assigned_to"])
    op.create_index(
        "ix_safeguarding_referrals_org_assignee_status",
        "safeguarding_referrals",
        ["organization_id", "assigned_to", "status", "created_at"],
    )
    op.create_index("ix_safeguarding_referrals_expires", "safeguarding_referrals", ["expires_at"])
    op.create_index(
        "uq_safeguarding_referrals_open_learner_org",
        "safeguarding_referrals",
        ["organization_id", "learner_id"],
        unique=True,
        postgresql_where=sa.text("status IN ('pending_assignment', 'pending', 'acknowledged', 'in_progress', 'escalated')"),
        sqlite_where=sa.text("status IN ('pending_assignment', 'pending', 'acknowledged', 'in_progress', 'escalated')"),
    )


def downgrade() -> None:
    op.drop_index("uq_safeguarding_referrals_open_learner_org", table_name="safeguarding_referrals")
    op.drop_index("ix_safeguarding_referrals_expires", table_name="safeguarding_referrals")
    op.drop_index("ix_safeguarding_referrals_org_assignee_status", table_name="safeguarding_referrals")
    op.drop_index("ix_safeguarding_referrals_assigned_to", table_name="safeguarding_referrals")
    op.drop_index("ix_safeguarding_referrals_learner_id", table_name="safeguarding_referrals")
    op.drop_index("ix_safeguarding_referrals_organization_id", table_name="safeguarding_referrals")
    op.drop_table("safeguarding_referrals")

    with op.batch_alter_table("organization_memberships") as batch_op:
        batch_op.drop_constraint("ck_organization_memberships_role", type_="check")
        batch_op.create_check_constraint(
            "ck_organization_memberships_role",
            "role IN ('director', 'deputy', 'teacher', 'student')",
        )
