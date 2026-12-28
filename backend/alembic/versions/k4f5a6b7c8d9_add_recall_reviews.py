"""Add evidence-linked active-recall review events.

Revision ID: k4f5a6b7c8d9
Revises: j3e4f5a6b7c8
Create Date: 2026-12-28
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "k4f5a6b7c8d9"
down_revision: Union[str, Sequence[str], None] = "j3e4f5a6b7c8"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "recall_reviews",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("student_id", sa.Uuid(), nullable=False),
        sa.Column("snapshot_id", sa.Uuid(), nullable=False),
        sa.Column("evidence_attempt_id", sa.Uuid(), nullable=False),
        sa.Column("self_rating", sa.String(length=16), nullable=False),
        sa.Column("applied_rating", sa.String(length=16), nullable=False),
        sa.Column("evidence_result", sa.String(length=16), nullable=False),
        sa.Column("interval_days", sa.Integer(), nullable=False),
        sa.Column("consecutive_successes", sa.Integer(), nullable=False),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("due_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("self_rating IN ('again', 'hard', 'good', 'easy')", name="ck_recall_reviews_self_rating"),
        sa.CheckConstraint("applied_rating IN ('again', 'hard', 'good', 'easy')", name="ck_recall_reviews_applied_rating"),
        sa.CheckConstraint("evidence_result IN ('correct', 'incorrect')", name="ck_recall_reviews_evidence_result"),
        sa.CheckConstraint("interval_days BETWEEN 1 AND 3650", name="ck_recall_reviews_interval_days"),
        sa.CheckConstraint("consecutive_successes BETWEEN 0 AND 10000", name="ck_recall_reviews_successes"),
        sa.ForeignKeyConstraint(["student_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["snapshot_id"], ["assignment_question_snapshots.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["evidence_attempt_id"], ["answer_attempts.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("evidence_attempt_id", name="uq_recall_reviews_evidence_attempt"),
    )
    op.create_index("ix_recall_reviews_student_id", "recall_reviews", ["student_id"])
    op.create_index("ix_recall_reviews_snapshot_id", "recall_reviews", ["snapshot_id"])
    op.create_index("ix_recall_reviews_evidence_attempt_id", "recall_reviews", ["evidence_attempt_id"])
    op.create_index("ix_recall_reviews_expires_at", "recall_reviews", ["expires_at"])
    op.create_index("ix_recall_reviews_student_due", "recall_reviews", ["student_id", "due_at"])


def downgrade() -> None:
    op.drop_index("ix_recall_reviews_student_due", table_name="recall_reviews")
    op.drop_index("ix_recall_reviews_expires_at", table_name="recall_reviews")
    op.drop_index("ix_recall_reviews_evidence_attempt_id", table_name="recall_reviews")
    op.drop_index("ix_recall_reviews_snapshot_id", table_name="recall_reviews")
    op.drop_index("ix_recall_reviews_student_id", table_name="recall_reviews")
    op.drop_table("recall_reviews")
