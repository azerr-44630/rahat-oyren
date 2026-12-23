from fastapi.testclient import TestClient
import pytest

from app.config import Settings
from app.db import Base, normalize_database_url
from app.main import create_app
import app.models  # noqa: F401


def test_settings_database_url_from_env(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "  postgresql://user:pass@localhost:5432/rahat  ")
    settings = Settings.from_env()
    assert settings.database_url == "postgresql://user:pass@localhost:5432/rahat"

    monkeypatch.setenv("DATABASE_URL", "   ")
    empty_settings = Settings.from_env()
    assert empty_settings.database_url is None


def test_normalize_database_url():
    assert (
        normalize_database_url("postgres://u:p@db:5432/app")
        == "postgresql+psycopg://u:p@db:5432/app"
    )
    assert (
        normalize_database_url("postgresql://u:p@db:5432/app")
        == "postgresql+psycopg://u:p@db:5432/app"
    )
    assert (
        normalize_database_url("postgresql+psycopg://u:p@db:5432/app")
        == "postgresql+psycopg://u:p@db:5432/app"
    )
    with pytest.raises(ValueError):
        normalize_database_url("   ")


def test_lifespan_disposes_engine_on_shutdown(monkeypatch):
    disposed = {"called": False}
    test_app = create_app(
        Settings(database_url="postgresql://user:pass@localhost:5432/rahat_test")
    )
    assert test_app.state.db_engine is not None
    assert test_app.state.session_factory is not None

    original_dispose = test_app.state.db_engine.dispose

    def tracked_dispose():
        disposed["called"] = True
        return original_dispose()

    monkeypatch.setattr(test_app.state.db_engine, "dispose", tracked_dispose)

    with TestClient(test_app) as client:
        response = client.get("/api/v1/health")
        assert response.status_code == 200

    assert disposed["called"] is True


def test_metadata_registers_initial_tables():
    expected_tables = {
        "users",
        "classes",
        "class_members",
        "assignments",
        "submissions",
        "rahat_ai_learning_memories",
        "rahat_ai_learning_events",
        "rahat_ai_quality_records",
        "rahat_ai_usage_counters",
        "rahat_ai_recall_attempts",
    }
    assert expected_tables.issubset(set(Base.metadata.tables.keys()))


def test_recall_attempt_metadata_has_minimal_non_answer_fields_and_db_bounds():
    recall_table = Base.metadata.tables["rahat_ai_recall_attempts"]
    assert {
        "learner_id", "subject_code", "topic_code", "rating",
        "interval_days", "consecutive_successes", "reviewed_at", "due_at",
    }.issubset(set(recall_table.columns.keys()))
    assert "verified_correct" not in recall_table.columns
    assert "raw_answer" not in recall_table.columns
    assert "answer_text" not in recall_table.columns

    constraints = {constraint.name for constraint in recall_table.constraints}
    assert "ck_rahat_ai_recall_subject_non_empty" in constraints
    assert "ck_rahat_ai_recall_interval_bounds" in constraints
    assert "ck_rahat_ai_recall_successes_bounds" in constraints
    assert "ck_rahat_ai_recall_due_after_review" in constraints
