import json

import pytest

from app import email_service


class _FakeResponse:
    status = 200

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, traceback):
        return False


def test_resend_provider_sends_auth_email_over_https(monkeypatch):
    captured = {}

    def fake_urlopen(request, timeout):
        captured["url"] = request.full_url
        captured["authorization"] = request.headers["Authorization"]
        captured["timeout"] = timeout
        captured["payload"] = json.loads(request.data.decode("utf-8"))
        return _FakeResponse()

    monkeypatch.setenv("EMAIL_PROVIDER", "resend")
    monkeypatch.setenv("RESEND_API_KEY", "test-resend-key")
    monkeypatch.setenv("EMAIL_FROM_ADDRESS", "Rahat Öyrən <noreply@example.com>")
    monkeypatch.setenv("FRONTEND_BASE_URL", "https://staging.example.com")
    monkeypatch.delenv("SMTP_HOST", raising=False)
    monkeypatch.setattr(email_service, "urlopen", fake_urlopen)

    email_service.send_auth_email(
        "email_verification",
        "student@example.com",
        "Yeni Şagird",
        "token-value",
    )

    assert captured["url"] == "https://api.resend.com/emails"
    assert captured["authorization"] == "Bearer test-resend-key"
    assert captured["timeout"] == 15
    assert captured["payload"]["from"] == "Rahat Öyrən <noreply@example.com>"
    assert captured["payload"]["to"] == ["student@example.com"]
    assert "verify_token=token-value" in captured["payload"]["text"]
    assert "verify_token=token-value" in captured["payload"]["html"]
    assert "şəxsi şifrə yaratmaq" in captured["payload"]["text"]


def test_resend_provider_uses_its_own_sender_fallback(monkeypatch):
    captured = {}

    def fake_urlopen(request, timeout):
        captured["payload"] = json.loads(request.data.decode("utf-8"))
        return _FakeResponse()

    monkeypatch.setenv("EMAIL_PROVIDER", "resend")
    monkeypatch.setenv("RESEND_API_KEY", "test-resend-key")
    monkeypatch.delenv("EMAIL_FROM_ADDRESS", raising=False)
    monkeypatch.setenv("RESEND_FROM_EMAIL", "resend@example.com")
    monkeypatch.setenv("SMTP_FROM_EMAIL", "smtp@example.com")
    monkeypatch.setenv("FRONTEND_BASE_URL", "https://staging.example.com")
    monkeypatch.setattr(email_service, "urlopen", fake_urlopen)

    email_service.send_auth_email(
        "password_reset",
        "student@example.com",
        "Şagird",
        "reset-token",
    )

    assert captured["payload"]["from"] == "resend@example.com"


def test_smtp_provider_does_not_use_resend_sender_fallback(monkeypatch):
    captured = {}

    class FakeSMTP:
        def __init__(self, host, port, timeout):
            captured["connection"] = (host, port, timeout)

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, traceback):
            return False

        def send_message(self, message):
            captured["from"] = message["From"]

    monkeypatch.setenv("EMAIL_PROVIDER", "smtp")
    monkeypatch.delenv("EMAIL_FROM_ADDRESS", raising=False)
    monkeypatch.setenv("SMTP_FROM_EMAIL", "smtp@example.com")
    monkeypatch.setenv("RESEND_FROM_EMAIL", "resend@example.com")
    monkeypatch.setenv("SMTP_HOST", "smtp.example.com")
    monkeypatch.setenv("SMTP_STARTTLS", "false")
    monkeypatch.setenv("FRONTEND_BASE_URL", "https://staging.example.com")
    monkeypatch.setattr(email_service.smtplib, "SMTP", FakeSMTP)

    email_service.send_auth_email(
        "teacher_invitation",
        "teacher@example.com",
        "Müəllim",
        "invite-token",
    )

    assert captured["from"] == "smtp@example.com"
    assert captured["connection"] == ("smtp.example.com", 587, 15)


def test_resend_provider_requires_api_key(monkeypatch):
    monkeypatch.setenv("EMAIL_PROVIDER", "resend")
    monkeypatch.delenv("RESEND_API_KEY", raising=False)
    monkeypatch.setenv("EMAIL_FROM_ADDRESS", "noreply@example.com")
    monkeypatch.setenv("FRONTEND_BASE_URL", "https://staging.example.com")

    with pytest.raises(RuntimeError, match="RESEND_API_KEY"):
        email_service.send_auth_email(
            "password_reset",
            "student@example.com",
            "Şagird",
            "reset-token",
        )


def test_unknown_email_provider_is_rejected(monkeypatch):
    monkeypatch.setenv("EMAIL_PROVIDER", "unsupported")

    with pytest.raises(ValueError, match="EMAIL_PROVIDER"):
        email_service.send_auth_email(
            "teacher_invitation",
            "teacher@example.com",
            "Müəllim",
            "invite-token",
        )
