"""Add optional grade level to school classes.

Revision ID: g1b2c3d4e5f6
Revises: f8a9b0c1d2e3
Create Date: 2026-12-28
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "g1b2c3d4e5f6"
down_revision: Union[str, Sequence[str], None] = "f8a9b0c1d2e3"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("classes", sa.Column("grade_level", sa.Integer(), nullable=True))
    op.create_check_constraint(
        "ck_classes_grade_level",
        "classes",
        "grade_level IS NULL OR grade_level BETWEEN 1 AND 11",
    )


def downgrade() -> None:
    op.drop_constraint("ck_classes_grade_level", "classes", type_="check")
    op.drop_column("classes", "grade_level")
