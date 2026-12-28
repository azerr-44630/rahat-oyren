"""Add independent pedagogical and commercial-rights review gates.

Revision ID: h1c2d3e4f5a6
Revises: g1b2c3d4e5f6
Create Date: 2026-12-28
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "h1c2d3e4f5a6"
down_revision: Union[str, Sequence[str], None] = "g1b2c3d4e5f6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_constraint(
        "ck_question_bank_items_rights_status",
        "question_bank_items",
        type_="check",
    )
    op.create_check_constraint(
        "ck_question_bank_items_rights_status",
        "question_bank_items",
        "rights_status IN ('review_required', 'unknown', 'verified_commercial', 'verified_noncommercial')",
    )
    op.add_column(
        "question_bank_items",
        sa.Column("pedagogical_reviewed_by", sa.Uuid(), nullable=True),
    )
    op.add_column(
        "question_bank_items",
        sa.Column("pedagogical_reviewed_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "question_bank_items",
        sa.Column("rights_verified_by", sa.Uuid(), nullable=True),
    )
    op.add_column(
        "question_bank_items",
        sa.Column("rights_verified_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_foreign_key(
        "fk_question_bank_items_pedagogical_reviewed_by_users",
        "question_bank_items",
        "users",
        ["pedagogical_reviewed_by"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_foreign_key(
        "fk_question_bank_items_rights_verified_by_users",
        "question_bank_items",
        "users",
        ["rights_verified_by"],
        ["id"],
        ondelete="SET NULL",
    )


def downgrade() -> None:
    op.drop_constraint(
        "fk_question_bank_items_rights_verified_by_users",
        "question_bank_items",
        type_="foreignkey",
    )
    op.drop_constraint(
        "fk_question_bank_items_pedagogical_reviewed_by_users",
        "question_bank_items",
        type_="foreignkey",
    )
    op.drop_column("question_bank_items", "rights_verified_at")
    op.drop_column("question_bank_items", "rights_verified_by")
    op.drop_column("question_bank_items", "pedagogical_reviewed_at")
    op.drop_column("question_bank_items", "pedagogical_reviewed_by")
    op.drop_constraint(
        "ck_question_bank_items_rights_status",
        "question_bank_items",
        type_="check",
    )
    op.create_check_constraint(
        "ck_question_bank_items_rights_status",
        "question_bank_items",
        "rights_status IN ('review_required', 'unknown')",
    )
