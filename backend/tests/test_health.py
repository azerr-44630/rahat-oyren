from fastapi.testclient import TestClient

from app.config import Settings
from app.main import app, create_app


client = TestClient(app)


def test_root_endpoint():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {
        "service": "rahat-oyren-api",
        "version": "0.1.0",
    }


def test_health_endpoint():
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "service": "rahat-oyren-api",
    }


def test_settings_from_env_overrides(monkeypatch):
    monkeypatch.setenv("APP_ENV", "staging")
    monkeypatch.setenv("LOG_LEVEL", "debug")
    monkeypatch.setenv("CORS_ORIGINS", "https://app.example.com, http://localhost:3000 ")

    test_app = create_app()

    assert test_app.state.settings.app_env == "staging"
    assert test_app.state.settings.log_level == "DEBUG"
    assert test_app.state.settings.cors_origins == (
        "https://app.example.com",
        "http://localhost:3000",
    )


def test_settings_invalid_log_level_falls_back_to_info(monkeypatch):
    monkeypatch.setenv("LOG_LEVEL", "NOT_A_LEVEL")

    settings = Settings.from_env()

    assert settings.log_level == "INFO"


def test_cors_allows_configured_origin():
    test_app = create_app(Settings(cors_origins=("http://localhost:5173",)))
    local_client = TestClient(test_app)

    preflight = local_client.options(
        "/api/v1/health",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert preflight.status_code == 200
    assert preflight.headers.get("access-control-allow-origin") == "http://localhost:5173"

    disallowed = local_client.get(
        "/api/v1/health",
        headers={"Origin": "https://evil.example.com"},
    )
    assert disallowed.status_code == 200
    assert "access-control-allow-origin" not in disallowed.headers
