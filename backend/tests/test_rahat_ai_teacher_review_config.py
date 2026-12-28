import pytest

from app.config import Settings


def test_teacher_review_is_disabled_by_default():
    settings = Settings()
    assert settings.rahat_ai_teacher_review_enabled is False


def test_teacher_review_flag_can_be_enabled_explicitly_from_environment(monkeypatch):
    monkeypatch.setenv("RAHAT_AI_TEACHER_REVIEW_ENABLED", "true")
    settings = Settings.from_env()
    assert settings.rahat_ai_teacher_review_enabled is True


def test_teacher_review_flag_rejects_ambiguous_environment_values(monkeypatch):
    monkeypatch.setenv("RAHAT_AI_TEACHER_REVIEW_ENABLED", "sometimes")
    with pytest.raises(ValueError, match="RAHAT_AI_TEACHER_REVIEW_ENABLED"):
        Settings.from_env()
