import pytest

from app.config import Settings


def _enabled_settings(**overrides):
    values = {
        "openai_api_key": "test-openai-key",
        "rahat_ai_local_enabled": True,
        "rahat_ai_verified_corpus_path": "/srv/rahat/verified.jsonl",
        "rahat_ai_tokenizer_path": "/srv/rahat/tokenizer.json",
        "rahat_ai_model_dir": "/srv/rahat/model-v1",
        "rahat_ai_local_exact_match_lr": 100.0,
    }
    values.update(overrides)
    return Settings(**values)


def test_local_inference_is_disabled_by_default():
    settings = Settings()
    assert settings.rahat_ai_local_enabled is False
    assert settings.rahat_ai_local_exact_match_lr is None


def test_local_inference_requires_artifacts_key_and_calibrated_likelihood_ratio():
    with pytest.raises(RuntimeError, match="AI provider API açarı"):
        Settings(
            rahat_ai_local_enabled=True,
            rahat_ai_verified_corpus_path="/srv/verified.jsonl",
            rahat_ai_tokenizer_path="/srv/tokenizer.json",
            rahat_ai_model_dir="/srv/model",
            rahat_ai_local_exact_match_lr=100.0,
        )
    with pytest.raises(RuntimeError, match="likelihood ratio"):
        Settings(
            openai_api_key="test-key",
            rahat_ai_local_enabled=True,
            rahat_ai_verified_corpus_path="/srv/verified.jsonl",
            rahat_ai_tokenizer_path="/srv/tokenizer.json",
            rahat_ai_model_dir="/srv/model",
        )


def test_local_likelihood_ratio_must_be_explicit_and_greater_than_one():
    with pytest.raises(ValueError, match="kalibrə edilmiş"):
        _enabled_settings(rahat_ai_local_exact_match_lr=1.0)
    with pytest.raises(ValueError, match="kalibrə edilmiş"):
        _enabled_settings(rahat_ai_local_exact_match_lr=float("nan"))


def test_local_thresholds_and_runtime_limits_are_validated():
    with pytest.raises(ValueError, match="hədləri"):
        _enabled_settings(
            rahat_ai_local_supported_threshold=0.4,
            rahat_ai_local_refuted_threshold=0.6,
        )
    with pytest.raises(ValueError, match="TOP_K"):
        _enabled_settings(rahat_ai_local_top_k=21)
    with pytest.raises(ValueError, match="MAX_NEW_TOKENS"):
        _enabled_settings(rahat_ai_local_max_new_tokens=0)
    with pytest.raises(ValueError, match="DEVICE"):
        _enabled_settings(rahat_ai_local_device="mps")


def test_local_settings_can_be_loaded_from_environment(monkeypatch):
    monkeypatch.setenv("APP_ENV", "development")
    monkeypatch.setenv("JWT_SECRET_KEY", "test-only-local-ai-secret")
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.setenv("RAHAT_AI_LOCAL_ENABLED", "true")
    monkeypatch.setenv("RAHAT_AI_VERIFIED_CORPUS_PATH", "/srv/verified.jsonl")
    monkeypatch.setenv("RAHAT_AI_TOKENIZER_PATH", "/srv/tokenizer.json")
    monkeypatch.setenv("RAHAT_AI_MODEL_DIR", "/srv/model-v1")
    monkeypatch.setenv("RAHAT_AI_LOCAL_EXACT_MATCH_LR", "75")
    monkeypatch.setenv("RAHAT_AI_LOCAL_SUPPORTED_THRESHOLD", "0.97")
    monkeypatch.setenv("RAHAT_AI_LOCAL_REFUTED_THRESHOLD", "0.03")
    monkeypatch.setenv("RAHAT_AI_LOCAL_PRIOR", "0.5")
    monkeypatch.setenv("RAHAT_AI_LOCAL_MAX_NEW_TOKENS", "80")
    monkeypatch.setenv("RAHAT_AI_LOCAL_TOP_K", "4")
    monkeypatch.setenv("RAHAT_AI_LOCAL_DEVICE", "cpu")

    settings = Settings.from_env()
    assert settings.rahat_ai_local_enabled is True
    assert settings.rahat_ai_local_exact_match_lr == 75.0
    assert settings.rahat_ai_local_supported_threshold == 0.97
    assert settings.rahat_ai_local_top_k == 4
    assert settings.rahat_ai_local_max_new_tokens == 80


def test_secondary_provider_can_supply_local_moderation_when_primary_is_absent():
    settings = _enabled_settings(
        openai_api_key=None,
        rahat_ai_secondary_api_key="secondary-key",
        rahat_ai_secondary_base_url="https://secondary.example/v1",
        rahat_ai_secondary_model="secondary-model",
    )
    assert settings.rahat_ai_secondary_api_key == "secondary-key"


def test_secondary_provider_configuration_must_be_complete_and_https_in_production():
    with pytest.raises(RuntimeError, match="birlikdə təyin edilməlidir"):
        Settings(rahat_ai_secondary_api_key="secondary-key")
    with pytest.raises(RuntimeError, match="HTTPS"):
        Settings(
            app_env="production",
            jwt_secret_key="test-secret",
            rahat_ai_secondary_api_key="secondary-key",
            rahat_ai_secondary_base_url="http://secondary.example/v1",
            rahat_ai_secondary_model="secondary-model",
        )
