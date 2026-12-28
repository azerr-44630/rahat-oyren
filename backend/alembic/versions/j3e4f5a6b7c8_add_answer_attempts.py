"""Add append-only server-graded question attempts.

Revision ID: j3e4f5a6b7c8
Revises: i2d3e4f5a6b7
Create Date: 2026-12-28
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "j3e4f5a6b7c8"
down_revision: Union[str, Sequence[str], None] = "i2d3e4f5a6b7"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "answer_attempts",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("assignment_id", sa.Uuid(), nullable=False),
        sa.Column("snapshot_id", sa.Uuid(), nullable=False),
        sa.Column("student_id", sa.Uuid(), nullable=False),
        sa.Column("attempt_number", sa.Integer(), nullable=False),
        sa.Column("submitted_answer", sa.JSON(), nullable=False),
        sa.Column("result_status", sa.String(length=24), nullable=False),
        sa.Column("reason_code", sa.String(length=80), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("attempt_number BETWEEN 1 AND 3", name="ck_answer_attempt_number"),
        sa.CheckConstraint(
            "result_status IN ('correct', 'incorrect', 'manual_review')",
            name="ck_answer_attempt_result_status",
        ),
        sa.ForeignKeyConstraint(["assignment_id"], ["assignments.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["snapshot_id"], ["assignment_question_snapshots.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["student_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "snapshot_id", "student_id", "attempt_number",
            name="uq_answer_attempt_snapshot_student_number",
        ),
    )
    op.create_index("ix_answer_attempts_assignment_id", "answer_attempts", ["assignment_id"])
    op.create_index("ix_answer_attempts_snapshot_id", "answer_attempts", ["snapshot_id"])
    op.create_index("ix_answer_attempts_student_id", "answer_attempts", ["student_id"])
    op.create_index(
        "ix_answer_attempts_student_snapshot",
        "answer_attempts",
        ["student_id", "snapshot_id"],
    )


def downgrade() -> None:
    op.drop_index("ix_answer_attempts_student_snapshot", table_name="answer_attempts")
    op.drop_index("ix_answer_attempts_student_id", table_name="answer_attempts")
    op.drop_index("ix_answer_attempts_snapshot_id", table_name="answer_attempts")
    op.drop_index("ix_answer_attempts_assignment_id", table_name="answer_attempts")
    op.drop_table("answer_attempts")
