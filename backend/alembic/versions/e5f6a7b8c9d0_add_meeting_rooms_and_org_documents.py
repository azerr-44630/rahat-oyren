"""add meeting rooms and org documents

Revision ID: e5f6a7b8c9d0
Revises: d4e5f6a7b8c9
Create Date: 2026-12-03 12:45:00.000000
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "e5f6a7b8c9d0"
down_revision: Union[str, None] = "d4e5f6a7b8c9"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "meeting_rooms",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("created_by", sa.Uuid(), nullable=False),
        sa.Column("title", sa.String(length=150), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("meeting_url", sa.String(length=500), nullable=True),
        sa.Column("scheduled_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "is_active",
            sa.Boolean(),
            server_default=sa.text("true"),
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
        sa.ForeignKeyConstraint(["created_by"], ["users.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(
            ["organization_id"], ["organizations.id"], ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_meeting_rooms_created_by", "meeting_rooms", ["created_by"], unique=False
    )
    op.create_index(
        "ix_meeting_rooms_organization_id",
        "meeting_rooms",
        ["organization_id"],
        unique=False,
    )

    op.create_table(
        "meeting_room_participants",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("meeting_room_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("invited_by", sa.Uuid(), nullable=False),
        sa.Column(
            "status",
            sa.String(length=32),
            server_default="invited",
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "status IN ('invited', 'accepted', 'declined')",
            name="ck_meeting_room_participants_status",
        ),
        sa.ForeignKeyConstraint(["invited_by"], ["users.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(
            ["meeting_room_id"], ["meeting_rooms.id"], ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "meeting_room_id", "user_id", name="uq_meeting_participants_room_user"
        ),
    )
    op.create_index(
        "ix_meeting_room_participants_meeting_room_id",
        "meeting_room_participants",
        ["meeting_room_id"],
        unique=False,
    )
    op.create_index(
        "ix_meeting_room_participants_user_id",
        "meeting_room_participants",
        ["user_id"],
        unique=False,
    )

    op.create_table(
        "organization_documents",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("created_by", sa.Uuid(), nullable=False),
        sa.Column("doc_type", sa.String(length=32), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("content", sa.Text(), nullable=True),
        sa.Column("file_url", sa.String(length=500), nullable=True),
        sa.Column(
            "audience",
            sa.String(length=32),
            server_default="all",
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
            "audience IN ('all', 'teachers', 'leadership')",
            name="ck_organization_documents_audience",
        ),
        sa.CheckConstraint(
            "doc_type IN ('document', 'summative', 'other')",
            name="ck_organization_documents_doc_type",
        ),
        sa.ForeignKeyConstraint(["created_by"], ["users.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(
            ["organization_id"], ["organizations.id"], ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_organization_documents_created_by",
        "organization_documents",
        ["created_by"],
        unique=False,
    )
    op.create_index(
        "ix_organization_documents_organization_id",
        "organization_documents",
        ["organization_id"],
        unique=False,
    )


def downgrade() -> None:
    bind = op.get_bind()
    meetings_count = bind.execute(sa.text("SELECT COUNT(*) FROM meeting_rooms")).scalar_one()
    docs_count = bind.execute(
        sa.text("SELECT COUNT(*) FROM organization_documents")
    ).scalar_one()
    if meetings_count > 0 or docs_count > 0:
        raise RuntimeError(
            "Cannot downgrade: meeting_rooms or organization_documents contain data."
        )

    op.drop_index(
        "ix_organization_documents_organization_id", table_name="organization_documents"
    )
    op.drop_index(
        "ix_organization_documents_created_by", table_name="organization_documents"
    )
    op.drop_table("organization_documents")

    op.drop_index(
        "ix_meeting_room_participants_user_id", table_name="meeting_room_participants"
    )
    op.drop_index(
        "ix_meeting_room_participants_meeting_room_id",
        table_name="meeting_room_participants",
    )
    op.drop_table("meeting_room_participants")

    op.drop_index("ix_meeting_rooms_organization_id", table_name="meeting_rooms")
    op.drop_index("ix_meeting_rooms_created_by", table_name="meeting_rooms")
    op.drop_table("meeting_rooms")
