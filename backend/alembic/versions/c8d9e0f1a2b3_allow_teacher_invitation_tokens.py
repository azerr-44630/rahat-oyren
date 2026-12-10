"""allow teacher invitation authentication tokens

Revision ID: c8d9e0f1a2b3
Revises: f7a8b9c0d1e2
Create Date: 2026-12-10
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "c8d9e0f1a2b3"
down_revision: Union[str, None] = "a8b9c0d1e2f3"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_constraint("ck_auth_tokens_purpose", "auth_tokens", type_="check")
    op.create_check_constraint(
        "ck_auth_tokens_purpose",
        "auth_tokens",
        "purpose IN ('email_verification', 'password_reset', 'teacher_invitation')",
    )


def downgrade() -> None:
    bind = op.get_bind()
    invitation_count = bind.execute(
        sa.text("SELECT COUNT(*) FROM auth_tokens WHERE purpose = 'teacher_invitation'")
    ).scalar_one()
    if invitation_count:
        raise RuntimeError(
            "Cannot downgrade while teacher invitation tokens exist."
        )
    op.drop_constraint("ck_auth_tokens_purpose", "auth_tokens", type_="check")
    op.create_check_constraint(
        "ck_auth_tokens_purpose",
        "auth_tokens",
        "purpose IN ('email_verification', 'password_reset')",
    )
