"""allow admin user role

Revision ID: 9b1e1130a112
Revises: 2579639df612
Create Date: 2026-12-01 23:36:03.229089

"""
from typing import Sequence, Union

from alembic import op


# revision identifiers, used by Alembic.
revision: str = '9b1e1130a112'
down_revision: Union[str, Sequence[str], None] = '2579639df612'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Allow admin role for platform users."""
    op.drop_constraint("ck_users_role", "users", type_="check")
    op.create_check_constraint(
        "ck_users_role",
        "users",
        "role IN ('admin', 'teacher', 'student')",
    )


def downgrade() -> None:
    """Disallow downgrade while admin accounts exist."""
    op.execute("""
        DO $$
        BEGIN
            IF EXISTS (SELECT 1 FROM users WHERE role = 'admin') THEN
                RAISE EXCEPTION
                    'Cannot downgrade: admin users still exist';
            END IF;
        END $$;
    """)

    op.drop_constraint("ck_users_role", "users", type_="check")
    op.create_check_constraint(
        "ck_users_role",
        "users",
        "role IN ('teacher', 'student')",
    )
