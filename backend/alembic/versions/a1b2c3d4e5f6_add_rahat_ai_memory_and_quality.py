"""Add privacy-conscious Rahat AI learner memory and quality records.

Revision ID: a1b2c3d4e5f6
Revises: f7a8b9c0d1e2
Create Date: 2026-12-09 00:00:00
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "a1b2c3d4e5f6"
down_revision: Union[str, Sequence[str], None] = "f7a8b9c0d1e2"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "rahat_ai_learning_memories",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("learner_id", sa.Uuid(), nullable=False),
        sa.Column("topics", sa.JSON(), nullable=False),
        sa.Column("helpful_explanation_styles", sa.JSON(), nullable=False),
        sa.Column("learner_stated_interests", sa.JSON(), nullable=False),
        sa.Column("humor_preference", sa.String(length=16), server_default="unknown", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("humor_preference IN ('unknown', 'welcome', 'avoid')", name="ck_rahat_ai_memory_humor_preference"),
        sa.ForeignKeyConstraint(["learner_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_rahat_ai_learning_memories_learner_id", "rahat_ai_learning_memories", ["learner_id"], unique=True)

    op.create_table(
        "rahat_ai_learning_events",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("learner_id", sa.Uuid(), nullable=False),
        sa.Column("topic_id", sa.String(length=120), nullable=True),
        sa.Column("event_type", sa.String(length=48), nullable=False),
        sa.Column("source", sa.String(length=24), server_default="learner_action", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint(
            "event_type IN ('asked_for_reexplanation', 'requested_simpler_example', "
            "'learner_requested_break', 'learner_opted_out_of_humor', "
            "'learner_welcomed_humor', 'learner_self_reported_understood')",
            name="ck_rahat_ai_learning_events_type",
        ),
        sa.CheckConstraint("source = 'learner_action'", name="ck_rahat_ai_learning_events_source"),
        sa.CheckConstraint("source = 'learner_action'", name="ck_rahat_ai_learning_events_source"),
        sa.ForeignKeyConstraint(["learner_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_rahat_ai_learning_events_learner_id", "rahat_ai_learning_events", ["learner_id"], unique=False)
    op.create_index("ix_rahat_ai_events_learner_created", "rahat_ai_learning_events", ["learner_id", "created_at"], unique=False)

    op.create_table(
        "rahat_ai_quality_records",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("learner_id", sa.Uuid(), nullable=False),
        sa.Column("score", sa.Integer(), nullable=False),
        sa.Column("event_codes", sa.JSON(), nullable=False),
        sa.Column("safety_violation", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["learner_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_rahat_ai_quality_records_learner_id", "rahat_ai_quality_records", ["learner_id"], unique=False)
    op.create_index("ix_rahat_ai_quality_learner_created", "rahat_ai_quality_records", ["learner_id", "created_at"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_rahat_ai_quality_learner_created", table_name="rahat_ai_quality_records")
    op.drop_index("ix_rahat_ai_quality_records_learner_id", table_name="rahat_ai_quality_records")
    op.drop_table("rahat_ai_quality_records")
    op.drop_index("ix_rahat_ai_events_learner_created", table_name="rahat_ai_learning_events")
    op.drop_index("ix_rahat_ai_learning_events_learner_id", table_name="rahat_ai_learning_events")
    op.drop_table("rahat_ai_learning_events")
    op.drop_index("ix_rahat_ai_learning_memories_learner_id", table_name="rahat_ai_learning_memories")
    op.drop_table("rahat_ai_learning_memories")
