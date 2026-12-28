import uuid

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.db import Base
from app.deps import hash_password
from app.main import create_app
from app.models import User
import app.models  # noqa: F401


@pytest.fixture()
def login_client(tmp_path):
    database_url = f"sqlite+pysqlite:///{tmp_path / 'login-limit.sqlite'}"
    app = create_app(
        Settings(database_url=database_url, jwt_secret_key="test-only-login-limit-secret")
    )
    Base.metadata.create_all(bind=app.state.db_engine)
    email = f"login-{uuid.uuid4().hex[:8]}@example.test"
    with app.state.session_factory.begin() as db:
        db.add(
            User(
                email=email,
                display_name="Login test",
                role="student",
                password_hash=hash_password("CorrectPass123!"),
                email_verified=True,
                is_active=True,
            )
        )
    with TestClient(app) as client:
        yield client, email
    app.state.db_engine.dispose()


def test_exhausted_global_login_limit_does_not_block_correct_credentials(
    login_client, monkeypatch
):
    client, email = login_client
    calls = []

    def exhausted_global(db, *, scope, identity, limit, window_seconds):
        calls.append((scope, identity))
        return scope != "login:global"

    monkeypatch.setattr("app.routers.auth.consume_rate_limit", exhausted_global)
    response = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "CorrectPass123!"},
    )

    assert response.status_code == 200
    assert ("login:global", "all") in calls
    assert ("login:email", email) in calls


def test_exhausted_global_login_limit_still_throttles_invalid_credentials(
    login_client, monkeypatch
):
    client, email = login_client

    def exhausted_global(db, *, scope, identity, limit, window_seconds):
        return scope != "login:global"

    monkeypatch.setattr("app.routers.auth.consume_rate_limit", exhausted_global)
    response = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "WrongPass123!"},
    )

    assert response.status_code == 429
    assert response.headers.get("retry-after") == "600"


def test_exhausted_email_login_limit_does_not_block_correct_credentials(
    login_client, monkeypatch
):
    client, email = login_client

    def exhausted_email(db, *, scope, identity, limit, window_seconds):
        return scope != "login:email"

    monkeypatch.setattr("app.routers.auth.consume_rate_limit", exhausted_email)
    response = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "CorrectPass123!"},
    )

    assert response.status_code == 200


def test_exhausted_email_login_limit_throttles_invalid_credentials(
    login_client, monkeypatch
):
    client, email = login_client

    def exhausted_email(db, *, scope, identity, limit, window_seconds):
        return scope != "login:email"

    monkeypatch.setattr("app.routers.auth.consume_rate_limit", exhausted_email)
    response = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "WrongPass123!"},
    )

    assert response.status_code == 429
    assert response.headers.get("retry-after") == "900"
