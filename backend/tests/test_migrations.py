import os
from pathlib import Path
import subprocess
import sys
import uuid

import pytest
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.engine import make_url

from app.db import normalize_database_url


EXPECTED_TABLES = {
    "users",
    "classes",
    "class_members",
    "assignments",
    "submissions",
    "organizations",
    "organization_memberships",
    "audit_logs",
    "meeting_rooms",
    "meeting_room_participants",
    "organization_documents",
    "rahat_ai_learning_memories",
    "rahat_ai_learning_events",
    "rahat_ai_quality_records",
    "rahat_ai_usage_counters",
    "rahat_ai_chat_sessions",
    "rahat_ai_guardian_consents",
    "auth_rate_limit_buckets",
    "question_bank_items",
    "assignment_question_snapshots",
    "answer_attempts",
    "recall_reviews",
}


@pytest.fixture(scope="module")
def migration_test_db_url() -> str:
    base_url = os.getenv("DATABASE_URL")
    if not base_url:
        pytest.skip("DATABASE_URL təyin edilməyib")

    if os.getenv("ALLOW_DESTRUCTIVE_TEST_DB_RESET") != "1":
        pytest.fail(
            "Migration test bazasını sıfırlamaq üçün "
            "ALLOW_DESTRUCTIVE_TEST_DB_RESET=1 tələb olunur."
        )

    url = make_url(normalize_database_url(base_url))

    allowed_hosts = {"localhost", "127.0.0.1", "::1"}
    if (url.host or "").lower() not in allowed_hosts:
        pytest.fail(
            "Təhlükəsizlik: migration testləri yalnız lokal PostgreSQL "
            "serverində işləyə bilər."
        )

    test_db_name = "rahat_oyren_test"
    admin_url = url.set(database="postgres")
    target_url = url.set(database=test_db_name)

    admin_engine = create_engine(
        admin_url,
        isolation_level="AUTOCOMMIT",
    )

    try:
        with admin_engine.connect() as conn:
            exists = conn.execute(
                text("SELECT 1 FROM pg_database WHERE datname = :name"),
                {"name": test_db_name},
            ).scalar()

            if not exists:
                conn.execute(
                    text(f'CREATE DATABASE "{test_db_name}"')
                )
    finally:
        admin_engine.dispose()

    target_engine = create_engine(
        target_url,
        isolation_level="AUTOCOMMIT",
    )

    try:
        with target_engine.connect() as conn:
            conn.execute(
                text("DROP SCHEMA public CASCADE; CREATE SCHEMA public;")
            )
    finally:
        target_engine.dispose()

    return target_url.render_as_string(hide_password=False)


def _run_alembic(
    args: list[str],
    db_url: str,
) -> subprocess.CompletedProcess[str]:
    backend_dir = Path(__file__).resolve().parents[1]
    env = os.environ.copy()
    env["DATABASE_URL"] = db_url

    return subprocess.run(
        [sys.executable, "-m", "alembic", *args],
        cwd=backend_dir,
        env=env,
        capture_output=True,
        text=True,
    )


def test_alembic_upgrade_and_downgrade_cycle(
    migration_test_db_url: str,
) -> None:
    upgrade_res = _run_alembic(
        ["upgrade", "head"],
        migration_test_db_url,
    )
    assert upgrade_res.returncode == 0, (
        upgrade_res.stderr or upgrade_res.stdout
    )

    engine = create_engine(migration_test_db_url)

    try:
        inspector = inspect(engine)
        tables_after_upgrade = set(inspector.get_table_names())
        assert EXPECTED_TABLES.issubset(tables_after_upgrade)
        user_columns = {column["name"] for column in inspector.get_columns("users")}
        assert "auth_version" in user_columns
        class_columns = {
            column["name"] for column in inspector.get_columns("classes")
        }
        assert "grade_level" in class_columns
        class_checks = {
            item["name"] for item in inspector.get_check_constraints("classes")
        }
        assert "ck_classes_grade_level" in class_checks

        question_columns = {
            column["name"]
            for column in inspector.get_columns("question_bank_items")
        }
        assert {
            "pedagogical_reviewed_by",
            "pedagogical_reviewed_at",
            "rights_verified_by",
            "rights_verified_at",
        }.issubset(question_columns)
        question_checks = {
            item["name"]
            for item in inspector.get_check_constraints("question_bank_items")
        }
        assert "ck_question_bank_items_rights_status" in question_checks

        recall_columns = {
            column["name"] for column in inspector.get_columns("recall_reviews")
        }
        assert {"evidence_attempt_id", "previous_review_id"}.issubset(recall_columns)
        recall_checks = {
            item["name"]
            for item in inspector.get_check_constraints("recall_reviews")
        }
        assert "ck_recall_reviews_single_evidence_source" in recall_checks

        chat_session_columns = {
            column["name"] for column in inspector.get_columns("rahat_ai_chat_sessions")
        }
        assert "organization_id" in chat_session_columns

        # Exercise the pilot-consent migration in isolation with pre-existing
        # organization, user and audit rows. The downgrade intentionally drops
        # consent evidence but must preserve rows that predate this revision.
        pilot_parent = "l5a6b7c8d9e0"
        pilot_downgrade = _run_alembic(["downgrade", pilot_parent], migration_test_db_url)
        assert pilot_downgrade.returncode == 0, (
            pilot_downgrade.stderr or pilot_downgrade.stdout
        )

        admin_id = uuid.uuid4()
        learner_id = uuid.uuid4()
        organization_id = uuid.uuid4()
        with engine.begin() as conn:
            for user_id, email, display_name, role in (
                (admin_id, f"migration-admin-{admin_id.hex}@example.test", "Migration admin", "admin"),
                (learner_id, f"migration-learner-{learner_id.hex}@example.test", "Migration learner", "student"),
            ):
                conn.execute(
                    text(
                        "INSERT INTO users (id, email, display_name, role, password_hash) "
                        "VALUES (:id, :email, :display_name, :role, :password_hash)"
                    ),
                    {
                        "id": user_id,
                        "email": email,
                        "display_name": display_name,
                        "role": role,
                        "password_hash": "migration-test-hash",
                    },
                )
            conn.execute(
                text(
                    "INSERT INTO organizations (id, name, slug, organization_type) "
                    "VALUES (:id, :name, :slug, :organization_type)"
                ),
                {
                    "id": organization_id,
                    "name": "Migration pilot school",
                    "slug": f"migration-pilot-{organization_id.hex}",
                    "organization_type": "school",
                },
            )
            conn.execute(
                text(
                    "INSERT INTO audit_logs "
                    "(id, organization_id, actor_id, action, target_type, target_id, details) "
                    "VALUES (:id, :organization_id, :actor_id, :action, :target_type, :target_id, NULL)"
                ),
                {
                    "id": uuid.uuid4(),
                    "organization_id": organization_id,
                    "actor_id": admin_id,
                    "action": "migration.preexisting_audit",
                    "target_type": "organization",
                    "target_id": organization_id,
                },
            )

        pilot_upgrade = _run_alembic(["upgrade", "head"], migration_test_db_url)
        assert pilot_upgrade.returncode == 0, (
            pilot_upgrade.stderr or pilot_upgrade.stdout
        )
        consent_id = uuid.uuid4()
        with engine.begin() as conn:
            conn.execute(
                text(
                    "INSERT INTO rahat_ai_guardian_consents "
                    "(id, organization_id, learner_id, status, evidence_reference, verified_by) "
                    "VALUES (:id, :organization_id, :learner_id, 'active', :evidence_reference, :verified_by)"
                ),
                {
                    "id": consent_id,
                    "organization_id": organization_id,
                    "learner_id": learner_id,
                    "evidence_reference": "migration-test:guardian-consent",
                    "verified_by": admin_id,
                },
            )
            assert conn.execute(
                text("SELECT count(*) FROM rahat_ai_guardian_consents WHERE id = :id"),
                {"id": consent_id},
            ).scalar_one() == 1

        pilot_rollback = _run_alembic(["downgrade", pilot_parent], migration_test_db_url)
        assert pilot_rollback.returncode == 0, (
            pilot_rollback.stderr or pilot_rollback.stdout
        )
        with engine.connect() as conn:
            assert conn.execute(
                text("SELECT count(*) FROM audit_logs WHERE action = 'migration.preexisting_audit'")
            ).scalar_one() == 1
            assert conn.execute(
                text("SELECT count(*) FROM users WHERE id IN (:admin_id, :learner_id)"),
                {"admin_id": admin_id, "learner_id": learner_id},
            ).scalar_one() == 2
            assert conn.execute(
                text("SELECT count(*) FROM organizations WHERE id = :id"),
                {"id": organization_id},
            ).scalar_one() == 1
            assert "rahat_ai_guardian_consents" not in inspect(conn).get_table_names()

        pilot_reupgrade = _run_alembic(["upgrade", "head"], migration_test_db_url)
        assert pilot_reupgrade.returncode == 0, (
            pilot_reupgrade.stderr or pilot_reupgrade.stdout
        )
        with engine.connect() as conn:
            assert conn.execute(
                text("SELECT count(*) FROM audit_logs WHERE action = 'migration.preexisting_audit'")
            ).scalar_one() == 1
            assert conn.execute(
                text("SELECT count(*) FROM rahat_ai_guardian_consents")
            ).scalar_one() == 0
            assert "organization_id" in {
                column["name"] for column in inspect(conn).get_columns("rahat_ai_chat_sessions")
            }

        # Remove the test fixtures only after proving that the earlier
        # audit row survived the pilot migration downgrade/re-upgrade cycle.
        # The repository's legacy audit-log migration intentionally refuses
        # a full downgrade while any audit records remain.
        with engine.begin() as conn:
            conn.execute(
                text("DELETE FROM audit_logs WHERE action = 'migration.preexisting_audit'")
            )
            conn.execute(
                text("DELETE FROM organizations WHERE id = :id"),
                {"id": organization_id},
            )
            conn.execute(
                text("DELETE FROM users WHERE id IN (:admin_id, :learner_id)"),
                {"admin_id": admin_id, "learner_id": learner_id},
            )

        downgrade_res = _run_alembic(
            ["downgrade", "base"],
            migration_test_db_url,
        )
        assert downgrade_res.returncode == 0, (
            downgrade_res.stderr or downgrade_res.stdout
        )

        inspector_after_down = inspect(engine)
        remaining_tables = (
            set(inspector_after_down.get_table_names())
            - {"alembic_version"}
        )
        assert remaining_tables.isdisjoint(EXPECTED_TABLES)

        re_upgrade_res = _run_alembic(
            ["upgrade", "head"],
            migration_test_db_url,
        )
        assert re_upgrade_res.returncode == 0, (
            re_upgrade_res.stderr or re_upgrade_res.stdout
        )
    finally:
        engine.dispose()
