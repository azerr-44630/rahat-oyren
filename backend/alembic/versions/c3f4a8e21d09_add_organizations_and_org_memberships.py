"""add organizations and org memberships

Revision ID: c3f4a8e21d09
Revises: 9b1e1130a112
Create Date: 2026-12-03 11:30:00.000000
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "c3f4a8e21d09"
down_revision: Union[str, None] = "9b1e1130a112"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "organizations",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(length=150), nullable=False),
        sa.Column("slug", sa.String(length=100), nullable=False),
        sa.Column("organization_type", sa.String(length=32), nullable=False),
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
        sa.CheckConstraint(
            "organization_type IN ('school', 'education_center')",
            name="ck_organizations_organization_type",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_organizations_slug", "organizations", ["slug"], unique=True)

    op.create_table(
        "organization_memberships",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("role", sa.String(length=32), nullable=False),
        sa.Column(
            "is_active",
            sa.Boolean(),
            server_default=sa.text("true"),
            nullable=False,
        ),
        sa.Column(
            "joined_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("ended_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "role IN ('director', 'deputy', 'teacher', 'student')",
            name="ck_organization_memberships_role",
        ),
        sa.CheckConstraint(
            "(is_active IS TRUE AND ended_at IS NULL) "
            "OR (is_active IS FALSE AND ended_at IS NOT NULL)",
            name="ck_organization_memberships_active_ended_at",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"], ["organizations.id"], ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_organization_memberships_organization_id",
        "organization_memberships",
        ["organization_id"],
        unique=False,
    )
    op.create_index(
        "ix_organization_memberships_user_id",
        "organization_memberships",
        ["user_id"],
        unique=False,
    )
    op.create_index(
        "uq_org_memberships_active_org_user_role",
        "organization_memberships",
        ["organization_id", "user_id", "role"],
        unique=True,
        postgresql_where=sa.text("ended_at IS NULL"),
    )

    op.execute(
        """
        CREATE OR REPLACE FUNCTION enforce_school_leadership_exclusivity()
        RETURNS TRIGGER AS $$
        DECLARE
            v_org_type VARCHAR(32);
        BEGIN
            IF NEW.ended_at IS NULL AND NEW.is_active IS TRUE AND NEW.role IN ('director', 'deputy') THEN
                SELECT organization_type
                INTO v_org_type
                FROM organizations
                WHERE id = NEW.organization_id;

                IF v_org_type = 'school' THEN
                    PERFORM pg_advisory_xact_lock(hashtext(NEW.user_id::text));

                    IF EXISTS (
                        SELECT 1
                        FROM organization_memberships om
                        JOIN organizations o ON o.id = om.organization_id
                        WHERE om.user_id = NEW.user_id
                          AND om.id <> NEW.id
                          AND om.ended_at IS NULL
                          AND om.is_active IS TRUE
                          AND o.organization_type = 'school'
                          AND om.role = NEW.role
                    ) THEN
                        RAISE EXCEPTION 'User cannot hold active % role in more than one school', NEW.role
                            USING ERRCODE = '23514';
                    END IF;

                    IF EXISTS (
                        SELECT 1
                        FROM organization_memberships om
                        WHERE om.organization_id = NEW.organization_id
                          AND om.user_id = NEW.user_id
                          AND om.id <> NEW.id
                          AND om.ended_at IS NULL
                          AND om.is_active IS TRUE
                          AND om.role IN ('director', 'deputy')
                          AND om.role <> NEW.role
                    ) THEN
                        RAISE EXCEPTION 'User cannot simultaneously be director and deputy in the same school'
                            USING ERRCODE = '23514';
                    END IF;
                END IF;
            END IF;

            RETURN NEW;
        END;
        $$ LANGUAGE plpgsql;
        """
    )
    op.execute(
        """
        CREATE TRIGGER trg_enforce_school_leadership_exclusivity
        BEFORE INSERT OR UPDATE ON organization_memberships
        FOR EACH ROW
        EXECUTE FUNCTION enforce_school_leadership_exclusivity();
        """
    )

    op.add_column("classes", sa.Column("organization_id", sa.Uuid(), nullable=True))
    op.create_foreign_key(
        "fk_classes_organization_id_organizations",
        "classes",
        "organizations",
        ["organization_id"],
        ["id"],
        ondelete="RESTRICT",
    )
    op.create_index(
        "ix_classes_organization_id", "classes", ["organization_id"], unique=False
    )

    op.add_column("classes", sa.Column("created_by", sa.Uuid(), nullable=True))
    op.execute("UPDATE classes SET created_by = teacher_id WHERE created_by IS NULL")
    op.alter_column("classes", "created_by", existing_type=sa.Uuid(), nullable=False)
    op.create_foreign_key(
        "fk_classes_created_by_users",
        "classes",
        "users",
        ["created_by"],
        ["id"],
        ondelete="RESTRICT",
    )
    op.create_index("ix_classes_created_by", "classes", ["created_by"], unique=False)

    op.alter_column(
        "classes", "teacher_id", existing_type=sa.Uuid(), nullable=True
    )


def downgrade() -> None:
    bind = op.get_bind()

    null_teachers = bind.execute(
        sa.text("SELECT COUNT(*) FROM classes WHERE teacher_id IS NULL")
    ).scalar_one()
    if null_teachers > 0:
        raise RuntimeError(
            "Cannot downgrade: classes exist with teacher_id IS NULL. Assign teachers before downgrading."
        )

    org_count = bind.execute(
        sa.text("SELECT COUNT(*) FROM organizations")
    ).scalar_one()
    membership_count = bind.execute(
        sa.text("SELECT COUNT(*) FROM organization_memberships")
    ).scalar_one()
    if org_count > 0 or membership_count > 0:
        raise RuntimeError(
            "Cannot downgrade: organizations or organization_memberships contain data."
        )

    op.alter_column(
        "classes", "teacher_id", existing_type=sa.Uuid(), nullable=False
    )
    op.drop_index("ix_classes_created_by", table_name="classes")
    op.drop_constraint("fk_classes_created_by_users", "classes", type_="foreignkey")
    op.drop_column("classes", "created_by")

    op.drop_index("ix_classes_organization_id", table_name="classes")
    op.drop_constraint(
        "fk_classes_organization_id_organizations", "classes", type_="foreignkey"
    )
    op.drop_column("classes", "organization_id")

    op.execute(
        "DROP TRIGGER IF EXISTS trg_enforce_school_leadership_exclusivity ON organization_memberships;"
    )
    op.execute("DROP FUNCTION IF EXISTS enforce_school_leadership_exclusivity();")

    op.drop_index(
        "uq_org_memberships_active_org_user_role",
        table_name="organization_memberships",
    )
    op.drop_index(
        "ix_organization_memberships_user_id",
        table_name="organization_memberships",
    )
    op.drop_index(
        "ix_organization_memberships_organization_id",
        table_name="organization_memberships",
    )
    op.drop_table("organization_memberships")

    op.drop_index("ix_organizations_slug", table_name="organizations")
    op.drop_table("organizations")
