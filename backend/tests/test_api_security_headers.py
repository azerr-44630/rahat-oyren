import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app


def test_production_rejects_missing_or_non_https_cors_origins():
    with pytest.raises(RuntimeError, match="CORS_ORIGINS"):
        create_app(
            Settings(
                app_env="production",
                jwt_secret_key="production-test-secret",
                cors_origins=("http://localhost:5173",),
            )
        )


def test_production_cors_allows_only_exact_https_origin_and_bearer_headers():
    app = create_app(
        Settings(
            app_env="production",
            jwt_secret_key="production-test-secret",
            cors_origins=("https://app.rahat.example",),
        )
    )
    with TestClient(app) as client:
        preflight = client.options(
            "/api/v1/auth/login",
            headers={
                "Origin": "https://app.rahat.example",
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "authorization,content-type",
            },
        )
        assert preflight.status_code == 200
        assert preflight.headers["access-control-allow-origin"] == "https://app.rahat.example"
        assert "access-control-allow-credentials" not in preflight.headers
        allowed_methods = preflight.headers["access-control-allow-methods"]
        assert "*" not in allowed_methods
        assert "POST" in allowed_methods
        assert "authorization" in preflight.headers["access-control-allow-headers"].lower()

        rejected = client.get(
            "/health",
            headers={"Origin": "https://untrusted.example"},
        )
        assert "access-control-allow-origin" not in rejected.headers


def test_api_responses_have_security_and_no_store_headers():
    app = create_app(Settings())
    with TestClient(app) as client:
        response = client.get("/api/v1/health")
        assert response.status_code == 200
        assert response.headers["x-content-type-options"] == "nosniff"
        assert response.headers["x-frame-options"] == "DENY"
        assert response.headers["referrer-policy"] == "strict-origin-when-cross-origin"
        assert response.headers["cache-control"] == "no-store"
