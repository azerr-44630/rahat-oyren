"""add topic code to assignments

Revision ID: b3d4e5f6a7c8
Revises: a1c2e3f4b5c6
Create Date: 2026-12-12
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "b3d4e5f6a7c8"
down_revision: Union[str, None] = "a1c2e3f4b5c6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "assignments",
        sa.Column("topic_code", sa.String(length=100), nullable=True),
    )
    op.create_index(
        "ix_assignments_class_topic",
        "assignments",
        ["class_id", "topic_code"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_assignments_class_topic", table_name="assignments")
    op.drop_column("assignments", "topic_code")
