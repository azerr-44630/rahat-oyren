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



def test_provider_circuit_is_scoped_by_tenant_and_provider(monkeypatch):
    provider_manager._reset_circuits_for_tests()
    calls = []

    monkeypatch.setattr(
        provider_manager,
        "create_openai_client",
        lambda settings, *, provider: object(),
    )

    def fake_generate(**kwargs):
        provider = "primary" if kwargs["model"] == "primary-model" else "secondary"
        calls.append(provider)
        if provider == "primary":
            raise AIProviderError("primary down")
        return "secondary answer"

    monkeypatch.setattr(provider_manager, "generate_tutor_answer", fake_generate)
    settings = _settings()
    settings.rahat_ai_circuit_failure_threshold = 1
    settings.rahat_ai_circuit_reset_seconds = 60

    for tenant in ("school-a", "school-a", "school-b"):
        assert provider_manager.generate_with_provider_fallback(
            settings=settings,
            tenant_key=tenant,
            memory=object(),
            plan=object(),
            topic_id="fractions",
            message="2+2?",
            recent_messages=[],
        ) == "secondary answer"

    assert calls.count("primary") == 2  # school-a opens; school-b remains isolated
    assert ("school-a", "primary") in provider_manager._CIRCUITS
    assert ("school-b", "primary") in provider_manager._CIRCUITS


def test_non_retryable_client_error_does_not_open_provider_circuit(monkeypatch):
    provider_manager._reset_circuits_for_tests()
    calls = []
    monkeypatch.setattr(
        provider_manager,
        "create_openai_client",
        lambda settings, *, provider: object(),
    )

    def fake_generate(**kwargs):
        calls.append(kwargs["model"])
        raise AIProviderError("invalid request", retryable=False)

    monkeypatch.setattr(provider_manager, "generate_tutor_answer", fake_generate)
    settings = SimpleNamespace(
        openai_api_key="primary-key",
        openai_model="primary-model",
        rahat_ai_secondary_api_key=None,
        rahat_ai_secondary_model=None,
        rahat_ai_total_timeout_seconds=5,
        rahat_ai_provider_timeout_seconds=3,
        rahat_ai_circuit_failure_threshold=1,
        rahat_ai_circuit_reset_seconds=60,
    )

    for _ in range(2):
        with pytest.raises(AIProviderError):
            provider_manager.generate_with_provider_fallback(
                settings=settings,
                tenant_key="school-client-error",
                memory=object(),
                plan=object(),
                topic_id="fractions",
                message="2+2?",
                recent_messages=[],
            )

    assert calls == ["primary-model", "primary-model"]



def test_provider_circuit_half_open_allows_only_one_probe():
    provider_manager._reset_circuits_for_tests()
    provider_manager._CIRCUITS[("school-half-open", "primary")] = (
        provider_manager._Circuit(failures=3, opened_at=10.0)
    )

    first = provider_manager._circuit_allows(
        "school-half-open", "primary", now=31.0, reset_seconds=20.0
    )
    second = provider_manager._circuit_allows(
        "school-half-open", "primary", now=31.1, reset_seconds=20.0
    )

    assert first is True
    assert second is False
