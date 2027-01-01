"""Fail-closed provider selection for Rahat AI.

A secondary endpoint is eligible only when it implements both the OpenAI-compatible
Responses API and Moderations API. Safety refusals never trigger provider failover.
"""
from __future__ import annotations

import logging
from typing import Any

from app.services.rahat_ai.openai_service import (
    AIConfigurationError,
    AIContentSafetyError,
    AIProviderError,
    create_openai_client,
    generate_tutor_answer,
)

logger = logging.getLogger("rahat_oyren.rahat_ai.providers")


def generate_with_provider_fallback(**kwargs: Any) -> str:
    """Try configured providers in order; fail closed if moderation or generation fails."""
    settings = kwargs["settings"]
    supplied_client = kwargs.pop("client", None)
    providers = [
        ("primary", getattr(settings, "openai_api_key", None),
         getattr(settings, "openai_model", "gpt-6-luna")),
        ("secondary", getattr(settings, "rahat_ai_secondary_api_key", None),
         getattr(settings, "rahat_ai_secondary_model", None)),
    ]
    configured = [(name, model) for name, key, model in providers if key and model]
    if not configured:
        raise AIConfigurationError("Heç bir AI provider konfiqurasiya edilməyib")

    last_error: Exception | None = None
    for index, (provider, model) in enumerate(configured):
        try:
            client = supplied_client if index == 0 and supplied_client is not None else create_openai_client(
                settings, provider=provider
            )
            return generate_tutor_answer(
                **kwargs,
                client=client,
                model=model,
            )
        except AIContentSafetyError:
            # Never bypass a refusal or moderation failure by asking another model.
            raise
        except AIConfigurationError as exc:
            last_error = exc
            logger.warning(
                "Rahat AI provider attempt failed (provider=%s, error_type=%s)",
                provider,
                type(exc).__name__,
            )
        except AIProviderError as exc:
            last_error = exc
            logger.warning(
                "Rahat AI provider attempt failed (provider=%s, retryable=%s, error_type=%s)",
                provider,
                exc.retryable,
                type(exc).__name__,
            )
            if not exc.retryable:
                raise

    raise AIProviderError(
        "Rahat AI hazırda təhlükəsiz cavab hazırlaya bilmir; bütün konfiqurasiya edilmiş provider cəhdləri uğursuz oldu."
    ) from last_error
