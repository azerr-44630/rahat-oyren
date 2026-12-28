"""Expand the teacher question bank grade range to grades 1–11.

Revision ID: f8a9b0c1d2e3
Revises: e8f9a0b1c2d3
Create Date: 2026-12-28
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "f8a9b0c1d2e3"
down_revision: Union[str, Sequence[str], None] = "e8f9a0b1c2d3"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_constraint(
        "ck_question_bank_items_grade_level",
        "question_bank_items",
        type_="check",
    )
    op.create_check_constraint(
        "ck_question_bank_items_grade_level",
        "question_bank_items",
        "grade_level BETWEEN 1 AND 11",
    )


def downgrade() -> None:
    bind = op.get_bind()
    higher_grade_count = bind.execute(
        sa.text("SELECT COUNT(*) FROM question_bank_items WHERE grade_level > 4")
    ).scalar_one()
    if higher_grade_count:
        raise RuntimeError(
            "Cannot downgrade: question_bank_items contains grade 5–11 content."
        )
    op.drop_constraint(
        "ck_question_bank_items_grade_level",
        "question_bank_items",
        type_="check",
    )
    op.create_check_constraint(
        "ck_question_bank_items_grade_level",
        "question_bank_items",
        "grade_level BETWEEN 1 AND 4",
    )
