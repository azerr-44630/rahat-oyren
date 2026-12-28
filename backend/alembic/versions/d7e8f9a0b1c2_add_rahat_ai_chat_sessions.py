"""Add opt-in persistent Rahat AI chat sessions with expiry.

Revision ID: d7e8f9a0b1c2
Revises: f7a8b9c0d1e2
Create Date: 2026-12-28
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "d7e8f9a0b1c2"
down_revision: Union[str, Sequence[str], None] = "f7a8b9c0d1e2"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "rahat_ai_chat_sessions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("learner_id", sa.Uuid(), nullable=False),
        sa.Column("topic_id", sa.String(length=120), nullable=False),
        sa.Column("messages", sa.JSON(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "last_activity_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["learner_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_rahat_ai_chat_sessions_learner_id",
        "rahat_ai_chat_sessions",
        ["learner_id"],
        unique=False,
    )
    op.create_index(
        "ix_rahat_ai_chat_sessions_expires_at",
        "rahat_ai_chat_sessions",
        ["expires_at"],
        unique=False,
    )
    op.create_index(
        "ix_rahat_ai_chat_sessions_learner_expires",
        "rahat_ai_chat_sessions",
        ["learner_id", "expires_at"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        "ix_rahat_ai_chat_sessions_learner_expires",
        table_name="rahat_ai_chat_sessions",
    )
    op.drop_index(
        "ix_rahat_ai_chat_sessions_expires_at",
        table_name="rahat_ai_chat_sessions",
    )
    op.drop_index(
        "ix_rahat_ai_chat_sessions_learner_id",
        table_name="rahat_ai_chat_sessions",
    )
    op.drop_table("rahat_ai_chat_sessions")
