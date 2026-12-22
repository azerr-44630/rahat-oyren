"""Persist learner active-recall attempts and next-review dates.

Revision ID: d9e0f1a2b3c4
Revises: a1c2e3f4b5c6
Create Date: 2026-12-22
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "d9e0f1a2b3c4"
down_revision: Union[str, Sequence[str], None] = "a1c2e3f4b5c6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "rahat_ai_recall_attempts",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("learner_id", sa.Uuid(), nullable=False),
        sa.Column("topic_code", sa.String(length=120), nullable=False),
        sa.Column(
            "subject_code",
            sa.String(length=50),
            server_default="az-math",
            nullable=False,
        ),
        sa.Column("source_assignment_id", sa.Uuid(), nullable=True),
        sa.Column("rating", sa.String(length=16), nullable=False),
        sa.Column("interval_days", sa.Integer(), nullable=False),
        sa.Column(
            "consecutive_successes",
            sa.Integer(),
            server_default=sa.text("0"),
            nullable=False,
        ),
        sa.Column("verified_correct", sa.Boolean(), nullable=True),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("due_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "length(trim(topic_code)) > 0",
            name="ck_rahat_ai_recall_topic_non_empty",
        ),
        sa.CheckConstraint(
            "rating IN ('again', 'hard', 'good', 'easy')",
            name="ck_rahat_ai_recall_rating",
        ),
        sa.CheckConstraint(
            "interval_days > 0",
            name="ck_rahat_ai_recall_interval_positive",
        ),
        sa.CheckConstraint(
            "consecutive_successes >= 0",
            name="ck_rahat_ai_recall_successes_non_negative",
        ),
        sa.ForeignKeyConstraint(
            ["learner_id"], ["users.id"], ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["source_assignment_id"], ["assignments.id"], ondelete="SET NULL"
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_rahat_ai_recall_attempts_learner_id",
        "rahat_ai_recall_attempts",
        ["learner_id"],
        unique=False,
    )
    op.create_index(
        "ix_rahat_ai_recall_attempts_source_assignment_id",
        "rahat_ai_recall_attempts",
        ["source_assignment_id"],
        unique=False,
    )
    op.create_index(
        "ix_rahat_ai_recall_learner_due",
        "rahat_ai_recall_attempts",
        ["learner_id", "due_at"],
        unique=False,
    )
    op.create_index(
        "ix_rahat_ai_recall_learner_topic_reviewed",
        "rahat_ai_recall_attempts",
        ["learner_id", "topic_code", "reviewed_at"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        "ix_rahat_ai_recall_learner_topic_reviewed",
        table_name="rahat_ai_recall_attempts",
    )
    op.drop_index(
        "ix_rahat_ai_recall_learner_due",
        table_name="rahat_ai_recall_attempts",
    )
    op.drop_index(
        "ix_rahat_ai_recall_attempts_source_assignment_id",
        table_name="rahat_ai_recall_attempts",
    )
    op.drop_index(
        "ix_rahat_ai_recall_attempts_learner_id",
        table_name="rahat_ai_recall_attempts",
    )
    op.drop_table("rahat_ai_recall_attempts")
