"""Add default-deny Rahat AI pilot approval and guardian consent.

Revision ID: m6b7c8d9e0f1
Revises: l5a6b7c8d9e0
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "m6b7c8d9e0f1"
down_revision: Union[str, Sequence[str], None] = "l5a6b7c8d9e0"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "rahat_ai_chat_sessions",
        sa.Column("organization_id", sa.Uuid(), nullable=True),
    )
    op.create_foreign_key(
        "fk_rahat_ai_chat_sessions_organization_id_organizations",
        "rahat_ai_chat_sessions",
        "organizations",
        ["organization_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_index(
        "ix_rahat_ai_chat_sessions_organization_id",
        "rahat_ai_chat_sessions",
        ["organization_id"],
    )
    op.add_column("organizations", sa.Column("ai_pilot_approved", sa.Boolean(), server_default=sa.text("false"), nullable=False))
    op.add_column("organizations", sa.Column("ai_pilot_approved_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("organizations", sa.Column("ai_pilot_approved_by", sa.Uuid(), nullable=True))
    op.create_foreign_key("fk_organizations_ai_pilot_approved_by_users", "organizations", "users", ["ai_pilot_approved_by"], ["id"], ondelete="SET NULL")
    op.create_table(
        "rahat_ai_guardian_consents",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("learner_id", sa.Uuid(), nullable=False),
        sa.Column("status", sa.String(length=16), server_default="active", nullable=False),
        sa.Column("evidence_reference", sa.String(length=255), nullable=False),
        sa.Column("verified_by", sa.Uuid(), nullable=False),
        sa.Column("verified_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("status IN ('active', 'revoked')", name="ck_rahat_ai_guardian_consent_status"),
        sa.CheckConstraint("length(trim(evidence_reference)) > 0", name="ck_rahat_ai_guardian_consent_evidence"),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["learner_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["verified_by"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("organization_id", "learner_id", name="uq_rahat_ai_guardian_consent_org_learner"),
    )
    op.create_index("ix_rahat_ai_guardian_consents_organization_id", "rahat_ai_guardian_consents", ["organization_id"])
    op.create_index("ix_rahat_ai_guardian_consents_learner_id", "rahat_ai_guardian_consents", ["learner_id"])


def downgrade() -> None:
    op.drop_index("ix_rahat_ai_chat_sessions_organization_id", table_name="rahat_ai_chat_sessions")
    op.drop_constraint(
        "fk_rahat_ai_chat_sessions_organization_id_organizations",
        "rahat_ai_chat_sessions",
        type_="foreignkey",
    )
    op.drop_column("rahat_ai_chat_sessions", "organization_id")
    op.drop_index("ix_rahat_ai_guardian_consents_learner_id", table_name="rahat_ai_guardian_consents")
    op.drop_index("ix_rahat_ai_guardian_consents_organization_id", table_name="rahat_ai_guardian_consents")
    op.drop_table("rahat_ai_guardian_consents")
    op.drop_constraint("fk_organizations_ai_pilot_approved_by_users", "organizations", type_="foreignkey")
    op.drop_column("organizations", "ai_pilot_approved_by")
    op.drop_column("organizations", "ai_pilot_approved_at")
    op.drop_column("organizations", "ai_pilot_approved")
