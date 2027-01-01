from types import SimpleNamespace

import pytest

from app.services.rahat_ai import provider_manager
from app.services.rahat_ai.openai_service import (
    AIContentSafetyError,
    AIProviderError,
)


def _settings():
    return SimpleNamespace(
        openai_api_key="primary-key",
        openai_model="primary-model",
        rahat_ai_secondary_api_key="secondary-key",
        rahat_ai_secondary_base_url="https://secondary.example/v1",
        rahat_ai_secondary_model="secondary-model",
    )


def test_provider_manager_uses_secondary_after_primary_provider_error(monkeypatch):
    clients = {"primary": object(), "secondary": object()}
    calls = []

    def fake_create_client(settings, *, provider):
        calls.append(("client", provider))
        return clients[provider]

    def fake_generate(**kwargs):
        calls.append(("generate", kwargs["model"], kwargs["client"]))
        if kwargs["model"] == "primary-model":
            raise AIProviderError("primary unavailable")
        return "Təsdiqlənmiş test cavabı"

    monkeypatch.setattr(provider_manager, "create_openai_client", fake_create_client)
    monkeypatch.setattr(provider_manager, "generate_tutor_answer", fake_generate)

    result = provider_manager.generate_with_provider_fallback(
        settings=_settings(),
        memory=object(),
        plan=object(),
        topic_id="riyaziyyat",
        message="2+2 neçədir?",
        recent_messages=[],
    )

    assert result == "Təsdiqlənmiş test cavabı"
    assert ("client", "primary") in calls
    assert ("client", "secondary") in calls
    assert [item[1] for item in calls if item[0] == "generate"] == [
        "primary-model", "secondary-model"
    ]


def test_provider_manager_does_not_bypass_safety_refusal(monkeypatch):
    monkeypatch.setattr(
        provider_manager,
        "create_openai_client",
        lambda settings, *, provider: object(),
    )
    calls = []

    def fake_generate(**kwargs):
        calls.append(kwargs["model"])
        raise AIContentSafetyError("blocked", stage="input")

    monkeypatch.setattr(provider_manager, "generate_tutor_answer", fake_generate)

    with pytest.raises(AIContentSafetyError):
        provider_manager.generate_with_provider_fallback(
            settings=_settings(),
            memory=object(),
            plan=object(),
            topic_id="riyaziyyat",
            message="təhlükəli sorğu",
            recent_messages=[],
        )

    assert calls == ["primary-model"]


def test_provider_manager_reports_failure_when_all_providers_fail(monkeypatch):
    monkeypatch.setattr(
        provider_manager,
        "create_openai_client",
        lambda settings, *, provider: object(),
    )
    monkeypatch.setattr(
        provider_manager,
        "generate_tutor_answer",
        lambda **kwargs: (_ for _ in ()).throw(AIProviderError("offline")),
    )

    with pytest.raises(AIProviderError, match="bütün konfiqurasiya"):
        provider_manager.generate_with_provider_fallback(
            settings=_settings(),
            memory=object(),
            plan=object(),
            topic_id="riyaziyyat",
            message="2+2 neçədir?",
            recent_messages=[],
        )


def test_provider_manager_does_not_fail_over_on_permanent_provider_error(monkeypatch):
    calls = []
    monkeypatch.setattr(
        provider_manager,
        "create_openai_client",
        lambda settings, *, provider: object(),
    )

    def fake_generate(**kwargs):
        calls.append(kwargs["model"])
        raise AIProviderError("invalid credentials", retryable=False)

    monkeypatch.setattr(provider_manager, "generate_tutor_answer", fake_generate)

    with pytest.raises(AIProviderError) as exc:
        provider_manager.generate_with_provider_fallback(
            settings=_settings(),
            memory=object(),
            plan=object(),
            topic_id="riyaziyyat",
            message="2+2 neçədir?",
            recent_messages=[],
        )

    assert exc.value.retryable is False
    assert calls == ["primary-model"]


def test_secondary_provider_works_when_primary_is_not_configured(monkeypatch):
    settings = SimpleNamespace(
        openai_api_key=None,
        openai_model="primary-model",
        rahat_ai_secondary_api_key="secondary-key",
        rahat_ai_secondary_base_url="https://secondary.example/v1",
        rahat_ai_secondary_model="secondary-model",
    )
    created = []
    monkeypatch.setattr(
        provider_manager,
        "create_openai_client",
        lambda settings, *, provider: created.append(provider) or object(),
    )
    monkeypatch.setattr(
        provider_manager,
        "generate_tutor_answer",
        lambda **kwargs: kwargs["model"],
    )

    result = provider_manager.generate_with_provider_fallback(
        settings=settings,
        memory=object(),
        plan=object(),
        topic_id="riyaziyyat",
        message="2+2 neçədir?",
        recent_messages=[],
    )

    assert result == "secondary-model"
    assert created == ["secondary"]
