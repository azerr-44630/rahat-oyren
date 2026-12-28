"""Add learner-consented Rahat AI teacher review cases.

Revision ID: e8f9a0b1c2d3
Revises: d7e8f9a0b1c2
Create Date: 2026-12-28
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "e8f9a0b1c2d3"
down_revision: Union[str, Sequence[str], None] = "d7e8f9a0b1c2"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "rahat_ai_quality_records",
        sa.Column("topic_id", sa.String(length=120), nullable=True),
    )
    op.add_column(
        "rahat_ai_quality_records",
        sa.Column("question_hmac", sa.String(length=64), nullable=True),
    )
    op.add_column(
        "rahat_ai_quality_records",
        sa.Column("answer_hmac", sa.String(length=64), nullable=True),
    )
    op.add_column(
        "rahat_ai_quality_records",
        sa.Column("context_hmac", sa.String(length=64), nullable=True),
    )

    op.create_table(
        "rahat_ai_review_cases",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("request_id", sa.Uuid(), nullable=False),
        sa.Column("learner_id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("topic_id", sa.String(length=120), nullable=False),
        sa.Column("question_text", sa.Text(), nullable=False),
        sa.Column("answer_text", sa.Text(), nullable=False),
        sa.Column("context_messages", sa.JSON(), server_default="[]", nullable=False),
        sa.Column("learner_comment", sa.Text(), nullable=True),
        sa.Column("consent_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("rating", sa.String(length=16), nullable=False),
        sa.Column("status", sa.String(length=16), server_default="pending", nullable=False),
        sa.Column("review_outcome", sa.String(length=24), nullable=True),
        sa.Column("reviewed_by", sa.Uuid(), nullable=True),
        sa.Column("resolution_note", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "rating IN ('incorrect', 'unclear')",
            name="ck_rahat_ai_review_cases_rating",
        ),
        sa.CheckConstraint(
            "status IN ('pending', 'reviewed')",
            name="ck_rahat_ai_review_cases_status",
        ),
        sa.CheckConstraint(
            "review_outcome IS NULL OR review_outcome IN ('confirmed', 'refuted', 'needs_correction')",
            name="ck_rahat_ai_review_cases_outcome",
        ),
        sa.ForeignKeyConstraint(
            ["request_id"],
            ["rahat_ai_quality_records.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(["learner_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(
            ["organization_id"], ["organizations.id"], ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(["reviewed_by"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("request_id"),
    )
    op.create_index(
        "ix_rahat_ai_review_cases_learner_id",
        "rahat_ai_review_cases",
        ["learner_id"],
        unique=False,
    )
    op.create_index(
        "ix_rahat_ai_review_cases_organization_id",
        "rahat_ai_review_cases",
        ["organization_id"],
        unique=False,
    )
    op.create_index(
        "ix_rahat_ai_review_cases_org_status_created",
        "rahat_ai_review_cases",
        ["organization_id", "status", "created_at"],
        unique=False,
    )
    op.create_index(
        "ix_rahat_ai_review_cases_learner_expires",
        "rahat_ai_review_cases",
        ["learner_id", "expires_at"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        "ix_rahat_ai_review_cases_learner_expires",
        table_name="rahat_ai_review_cases",
    )
    op.drop_index(
        "ix_rahat_ai_review_cases_org_status_created",
        table_name="rahat_ai_review_cases",
    )
    op.drop_index(
        "ix_rahat_ai_review_cases_organization_id",
        table_name="rahat_ai_review_cases",
    )
    op.drop_index(
        "ix_rahat_ai_review_cases_learner_id",
        table_name="rahat_ai_review_cases",
    )
    op.drop_table("rahat_ai_review_cases")
    op.drop_column("rahat_ai_quality_records", "context_hmac")
    op.drop_column("rahat_ai_quality_records", "answer_hmac")
    op.drop_column("rahat_ai_quality_records", "question_hmac")
    op.drop_column("rahat_ai_quality_records", "topic_id")
