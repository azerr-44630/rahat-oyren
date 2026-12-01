import uuid

import pytest
from fastapi import HTTPException

from app.config import Settings
from app.deps import create_access_token, decode_access_token


def test_token_creation_and_decoding():
    settings = Settings(jwt_secret_key="test-secret-key")
    user_id = uuid.uuid4()

    token = create_access_token(user_id, "student", settings)
    payload = decode_access_token(token, settings)

    assert payload["sub"] == str(user_id)
    assert payload["role"] == "student"


def test_token_rejected_with_wrong_secret():
    settings_a = Settings(jwt_secret_key="secret-a")
    settings_b = Settings(jwt_secret_key="secret-b")

    token = create_access_token(uuid.uuid4(), "student", settings_a)

    with pytest.raises(HTTPException) as exc:
        decode_access_token(token, settings_b)

    assert exc.value.status_code == 401


def test_expired_token_is_rejected(monkeypatch):
    settings = Settings(
        jwt_secret_key="test-secret-key",
        access_token_expire_minutes=1,
    )

    monkeypatch.setattr("app.deps.time.time", lambda: 1000)
    token = create_access_token(uuid.uuid4(), "student", settings)

    monkeypatch.setattr("app.deps.time.time", lambda: 1060)

    with pytest.raises(HTTPException) as exc:
        decode_access_token(token, settings)

    assert exc.value.status_code == 401


def test_token_creation_requires_secret():
    settings = Settings(jwt_secret_key=None)

    with pytest.raises(RuntimeError):
        create_access_token(uuid.uuid4(), "student", settings)


def _sign_payload(payload: str, secret: str) -> str:
    import base64
    import hashlib
    import hmac

    payload_b64 = base64.urlsafe_b64encode(
        payload.encode("utf-8")
    ).decode("ascii").rstrip("=")

    signature = hmac.new(
        secret.encode("utf-8"),
        payload_b64.encode("ascii"),
        hashlib.sha256,
    ).hexdigest()

    return f"{payload_b64}.{signature}"


@pytest.mark.parametrize(
    "payload",
    [
        "[]",
        "null",
        '{"sub":"not-a-uuid","exp":2000}',
        '{"sub":"123e4567-e89b-12d3-a456-426614174000","exp":"invalid"}',
        '{"sub":"123e4567-e89b-12d3-a456-426614174000"}',
    ],
)
def test_malformed_token_payload_is_rejected(payload, monkeypatch):
    settings = Settings(jwt_secret_key="test-secret-key")
    monkeypatch.setattr("app.deps.time.time", lambda: 1000)
    token = _sign_payload(payload, "test-secret-key")

    with pytest.raises(HTTPException) as exc:
        decode_access_token(token, settings)

    assert exc.value.status_code == 401
