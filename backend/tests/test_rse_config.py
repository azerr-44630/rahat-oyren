import pytest

from app.config import Settings


def test_rse_integration_is_disabled_by_default(monkeypatch):
    monkeypatch.delenv("RSE_ENABLED", raising=False)
    monkeypatch.delenv("RSE_SERVICE_URL", raising=False)
    monkeypatch.delenv("RSE_SERVICE_TOKEN", raising=False)

    settings = Settings.from_env()

    assert settings.rse_enabled is False
    assert settings.rse_service_url is None
    assert settings.rse_service_token is None
    assert settings.rse_timeout_seconds == 10


def test_rse_enabled_requires_service_url_and_token():
    with pytest.raises(RuntimeError, match="RSE_SERVICE_URL"):
        Settings(rse_enabled=True)


def test_rse_enabled_accepts_valid_development_endpoint():
    settings = Settings(
        rse_enabled=True,
        rse_service_url="http://127.0.0.1:8090",
        rse_service_token="test-only-token",
    )

    assert settings.rse_enabled is True
    assert settings.rse_service_url == "http://127.0.0.1:8090"


def test_rse_production_requires_https():
    with pytest.raises(RuntimeError, match="HTTPS"):
        Settings(
            app_env="production",
            jwt_secret_key="test-jwt-secret",
            rse_enabled=True,
            rse_service_url="http://rse.internal:8090",
            rse_service_token="test-only-token",
        )


def test_rse_production_accepts_https():
    settings = Settings(
        app_env="production",
        jwt_secret_key="test-jwt-secret",
        rse_enabled=True,
        rse_service_url="https://rse.internal",
        rse_service_token="test-only-token",
    )

    assert settings.rse_enabled is True


@pytest.mark.parametrize(
    "url",
    [
        "file:///tmp/rse",
        "https://user:pass@rse.internal",
        "https://rse.internal/path?token=secret",
        "https://rse.internal#fragment",
    ],
)
def test_rse_rejects_unsafe_service_urls(url):
    with pytest.raises(ValueError, match="RSE_SERVICE_URL"):
        Settings(
            rse_enabled=True,
            rse_service_url=url,
            rse_service_token="test-only-token",
        )


def test_rse_timeout_must_be_positive():
    with pytest.raises(ValueError, match="RSE_TIMEOUT_SECONDS"):
        Settings(rse_timeout_seconds=0)


def test_rse_service_token_is_not_in_settings_repr():
    settings = Settings(
        rse_enabled=True,
        rse_service_url="http://127.0.0.1:8090",
        rse_service_token="do-not-print-this",
    )

    assert "do-not-print-this" not in repr(settings)


def test_rse_enabled_flag_is_strict(monkeypatch):
    monkeypatch.setenv("RSE_ENABLED", "sometimes")

    with pytest.raises(ValueError, match="RSE_ENABLED"):
        Settings.from_env()
