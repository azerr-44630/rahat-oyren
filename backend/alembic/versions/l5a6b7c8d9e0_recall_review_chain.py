"""Add append-only due-review completion chain.

Revision ID: l5a6b7c8d9e0
Revises: k4f5a6b7c8d9
Create Date: 2026-12-28
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "l5a6b7c8d9e0"
down_revision: Union[str, Sequence[str], None] = "k4f5a6b7c8d9"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.alter_column(
        "recall_reviews",
        "evidence_attempt_id",
        existing_type=sa.Uuid(),
        nullable=True,
    )
    op.add_column("recall_reviews", sa.Column("previous_review_id", sa.Uuid(), nullable=True))
    op.create_foreign_key(
        "fk_recall_reviews_previous_review",
        "recall_reviews",
        "recall_reviews",
        ["previous_review_id"],
        ["id"],
        ondelete="CASCADE",
    )
    op.create_unique_constraint(
        "uq_recall_reviews_previous_review",
        "recall_reviews",
        ["previous_review_id"],
    )
    op.create_check_constraint(
        "ck_recall_reviews_single_evidence_source",
        "recall_reviews",
        "(evidence_attempt_id IS NOT NULL AND previous_review_id IS NULL) OR "
        "(evidence_attempt_id IS NULL AND previous_review_id IS NOT NULL)",
    )
    op.create_index(
        "ix_recall_reviews_previous_review_id",
        "recall_reviews",
        ["previous_review_id"],
    )


def downgrade() -> None:
    # Follow-up schedule events have no original AnswerAttempt reference.
    # Drop those feature-specific rows before restoring the original NOT NULL rule.
    op.execute("DELETE FROM recall_reviews WHERE previous_review_id IS NOT NULL")
    op.drop_index("ix_recall_reviews_previous_review_id", table_name="recall_reviews")
    op.drop_constraint(
        "ck_recall_reviews_single_evidence_source",
        "recall_reviews",
        type_="check",
    )
    op.drop_constraint(
        "uq_recall_reviews_previous_review",
        "recall_reviews",
        type_="unique",
    )
    op.drop_constraint(
        "fk_recall_reviews_previous_review",
        "recall_reviews",
        type_="foreignkey",
    )
    op.drop_column("recall_reviews", "previous_review_id")
    op.alter_column(
        "recall_reviews",
        "evidence_attempt_id",
        existing_type=sa.Uuid(),
        nullable=False,
    )
