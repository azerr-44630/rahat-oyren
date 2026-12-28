"""Add immutable assignment question snapshots.

Revision ID: i2d3e4f5a6b7
Revises: h1c2d3e4f5a6
Create Date: 2026-12-28
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "i2d3e4f5a6b7"
down_revision: Union[str, Sequence[str], None] = "h1c2d3e4f5a6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "assignment_question_snapshots",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("assignment_id", sa.Uuid(), nullable=False),
        sa.Column("question_id", sa.Uuid(), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("source_updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("snapshot", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("position >= 0", name="ck_assignment_question_position_non_negative"),
        sa.ForeignKeyConstraint(["assignment_id"], ["assignments.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["question_id"], ["question_bank_items.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("assignment_id", "position", name="uq_assignment_question_position"),
        sa.UniqueConstraint("assignment_id", "question_id", name="uq_assignment_question_source"),
    )
    op.create_index(
        "ix_assignment_question_snapshots_assignment_id",
        "assignment_question_snapshots",
        ["assignment_id"],
    )
    op.create_index(
        "ix_assignment_question_snapshots_question_id",
        "assignment_question_snapshots",
        ["question_id"],
    )


def downgrade() -> None:
    op.drop_index("ix_assignment_question_snapshots_question_id", table_name="assignment_question_snapshots")
    op.drop_index("ix_assignment_question_snapshots_assignment_id", table_name="assignment_question_snapshots")
    op.drop_table("assignment_question_snapshots")
