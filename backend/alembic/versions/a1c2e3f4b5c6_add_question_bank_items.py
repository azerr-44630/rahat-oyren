"""add organization-scoped draft question bank

Revision ID: a1c2e3f4b5c6
Revises: f7a8b9c0d1e2
Create Date: 2026-12-12
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "a1c2e3f4b5c6"
down_revision: Union[str, None] = "f7a8b9c0d1e2"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "question_bank_items",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("created_by", sa.Uuid(), nullable=False),
        sa.Column("subject_code", sa.String(length=50), server_default="az-math", nullable=False),
        sa.Column("grade_level", sa.Integer(), nullable=False),
        sa.Column("topic_code", sa.String(length=100), nullable=True),
        sa.Column("learning_outcome_code", sa.String(length=100), nullable=True),
        sa.Column("question_type", sa.String(length=32), nullable=False),
        sa.Column("prompt", sa.Text(), nullable=False),
        sa.Column("options", sa.JSON(), nullable=True),
        sa.Column("answer_key", sa.JSON(), nullable=False),
        sa.Column("source_reference", sa.String(length=500), nullable=True),
        sa.Column("license_reference", sa.String(length=500), nullable=True),
        sa.Column(
            "rights_status",
            sa.String(length=32),
            server_default="review_required",
            nullable=False,
        ),
        sa.Column(
            "review_status",
            sa.String(length=32),
            server_default="draft",
            nullable=False,
        ),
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
        sa.CheckConstraint(
            "grade_level BETWEEN 1 AND 4",
            name="ck_question_bank_items_grade_level",
        ),
        sa.CheckConstraint(
            "question_type IN ('multiple_choice', 'true_false', 'numeric', 'short_text')",
            name="ck_question_bank_items_question_type",
        ),
        sa.CheckConstraint(
            "review_status IN ('draft', 'teacher_reviewed', 'approved', 'retired')",
            name="ck_question_bank_items_review_status",
        ),
        sa.CheckConstraint(
            "rights_status IN ('review_required', 'unknown')",
            name="ck_question_bank_items_rights_status",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"], ["organizations.id"], ondelete="RESTRICT"
        ),
        sa.ForeignKeyConstraint(["created_by"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_question_bank_items_organization_id",
        "question_bank_items",
        ["organization_id"],
        unique=False,
    )
    op.create_index(
        "ix_question_bank_items_created_by",
        "question_bank_items",
        ["created_by"],
        unique=False,
    )
    op.create_index(
        "ix_question_bank_items_org_grade_topic",
        "question_bank_items",
        ["organization_id", "grade_level", "topic_code"],
        unique=False,
    )


def downgrade() -> None:
    bind = op.get_bind()
    count = bind.execute(sa.text("SELECT COUNT(*) FROM question_bank_items")).scalar_one()
    if count:
        raise RuntimeError(
            "Cannot downgrade: question_bank_items contains teacher-authored content."
        )
    op.drop_index("ix_question_bank_items_org_grade_topic", table_name="question_bank_items")
    op.drop_index("ix_question_bank_items_created_by", table_name="question_bank_items")
    op.drop_index(
        "ix_question_bank_items_organization_id",
        table_name="question_bank_items",
    )
    op.drop_table("question_bank_items")
