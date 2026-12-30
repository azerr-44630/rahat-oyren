import os
from pathlib import Path
import subprocess
import sys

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
        quota_columns = {
            column["name"] for column in inspector.get_columns("rahat_ai_quota_ledger")
        }
        assert {
            "learner_id", "request_id", "idempotency_key", "quota_date",
            "status", "reserved_at", "committed_at", "refunded_at",
        }.issubset(quota_columns)
        quota_uniques = {
            item["name"]
            for item in inspector.get_unique_constraints("rahat_ai_quota_ledger")
        }
        assert {
            "uq_rahat_ai_quota_learner_idempotency_key",
            "uq_rahat_ai_quota_request_id",
        }.issubset(quota_uniques)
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
