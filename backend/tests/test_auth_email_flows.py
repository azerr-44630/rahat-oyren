import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.db import Base
from app.main import create_app
import app.models  # noqa: F401


@pytest.fixture()
def auth_client(tmp_path):
    database_url = f"sqlite+pysqlite:///{tmp_path / 'auth-flows.sqlite'}"
    app = create_app(
        Settings(
            database_url=database_url,
            jwt_secret_key="test-only-auth-secret",
        )
    )
    Base.metadata.create_all(bind=app.state.db_engine)
    sent_emails = []
    app.state.email_sender = (
        lambda kind, email, display_name, token: sent_emails.append(
            (kind, email, display_name, token)
        )
    )
    with TestClient(app) as client:
        yield client, sent_emails
    app.state.db_engine.dispose()


def test_registration_requires_email_verification_and_token_is_single_use(auth_client):
    client, sent_emails = auth_client
    registration = client.post(
        "/api/v1/auth/register",
        json={
            "email": "new.student@example.com",
            "password": "AttackerChosenPass123!",
            "display_name": "Yeni Şagird",
        },
    )
    assert registration.status_code == 201
    assert registration.json()["email_verified"] is False
    assert sent_emails[0][0] == "email_verification"

    login_before_verification = client.post(
        "/api/v1/auth/login",
        json={"email": "new.student@example.com", "password": "AttackerChosenPass123!"},
    )
    assert login_before_verification.status_code == 401

    raw_token = sent_emails[0][3]
    missing_password = client.post("/api/v1/auth/verify-email", json={"token": raw_token})
    assert missing_password.status_code == 422
    verified = client.post(
        "/api/v1/auth/verify-email",
        json={"token": raw_token, "new_password": "MailboxOwnerPass456!"},
    )
    assert verified.status_code == 200
    assert client.post(
        "/api/v1/auth/verify-email",
        json={"token": raw_token, "new_password": "AnotherPass789!"},
    ).status_code == 400

    attacker_password_login = client.post(
        "/api/v1/auth/login",
        json={"email": "new.student@example.com", "password": "AttackerChosenPass123!"},
    )
    owner_password_login = client.post(
        "/api/v1/auth/login",
        json={"email": "new.student@example.com", "password": "MailboxOwnerPass456!"},
    )
    assert attacker_password_login.status_code == 401
    assert owner_password_login.status_code == 200


def test_password_reset_token_is_single_use_and_changes_password(auth_client):
    client, sent_emails = auth_client
    registration = client.post(
        "/api/v1/auth/register",
        json={
            "email": "reset.student@example.com",
            "password": "InitialPass123!",
            "display_name": "Şifrə Sınağı",
        },
    )
    assert registration.status_code == 201
    verification_token = sent_emails[-1][3]
    assert client.post(
        "/api/v1/auth/verify-email",
        json={"token": verification_token, "new_password": "InitialPass123!"},
    ).status_code == 200

    old_login = client.post(
        "/api/v1/auth/login",
        json={"email": "reset.student@example.com", "password": "InitialPass123!"},
    )
    assert old_login.status_code == 200
    old_access_token = old_login.json()["access_token"]

    request_reset = client.post(
        "/api/v1/auth/forgot-password",
        json={"email": "reset.student@example.com"},
    )
    assert request_reset.status_code == 202
    assert sent_emails[-1][0] == "password_reset"
    reset_token = sent_emails[-1][3]

    reset = client.post(
        "/api/v1/auth/reset-password",
        json={"token": reset_token, "new_password": "ChangedPass456!"},
    )
    assert reset.status_code == 200
    old_session = client.get(
        "/api/v1/users/me",
        headers={"Authorization": f"Bearer {old_access_token}"},
    )
    assert old_session.status_code == 401

    assert client.post(
        "/api/v1/auth/reset-password",
        json={"token": reset_token, "new_password": "AnotherPass789!"},
    ).status_code == 400

    old_password_login = client.post(
        "/api/v1/auth/login",
        json={"email": "reset.student@example.com", "password": "InitialPass123!"},
    )
    new_password_login = client.post(
        "/api/v1/auth/login",
        json={"email": "reset.student@example.com", "password": "ChangedPass456!"},
    )
    assert old_password_login.status_code == 401
    assert new_password_login.status_code == 200


def test_forgot_password_response_does_not_disclose_unknown_email(auth_client):
    client, _ = auth_client
    response = client.post(
        "/api/v1/auth/forgot-password",
        json={"email": "not-registered@example.com"},
    )
    assert response.status_code == 202
    assert "Əgər təsdiqlənmiş hesab" in response.json()["message"]



def test_resend_verification_is_rate_limited_without_disclosing_account_state(auth_client):
    client, sent_emails = auth_client
    registration = client.post(
        "/api/v1/auth/register",
        json={
            "email": "resend.student@example.com",
            "password": "InitialPass123!",
            "display_name": "Təsdiq Sınağı",
        },
    )
    assert registration.status_code == 201
    assert len(sent_emails) == 1

    responses = [
        client.post(
            "/api/v1/auth/resend-verification",
            json={"email": "resend.student@example.com"},
        )
        for _ in range(4)
    ]

    assert all(response.status_code == 202 for response in responses)
    assert len(sent_emails) == 4  # initial message + 3 limited resends
    assert all("Əgər təsdiqlənməmiş hesab" in response.json()["message"] for response in responses)


def test_login_is_rate_limited_per_normalized_email(auth_client):
    client, _ = auth_client
    responses = [
        client.post(
            "/api/v1/auth/login",
            json={"email": "  unknown@rahat.test ", "password": "WrongPass123!"},
        )
        for _ in range(13)
    ]

    assert all(response.status_code == 401 for response in responses[:12])
    assert responses[-1].status_code == 429
    assert responses[-1].headers.get("retry-after") == "900"
