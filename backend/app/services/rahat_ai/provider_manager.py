"""Tenant-scoped provider failover with bounded deadlines and circuit breaking.

Circuit state is process-local. Multi-worker deployments must not treat it as a
shared/distributed breaker; see the release notes and deployment gate.
"""
from __future__ import annotations

import logging
import threading
import time
from dataclasses import dataclass
from typing import Any

from app.services.rahat_ai.openai_service import (
    AIConfigurationError,
    AIContentSafetyError,
    AIProviderError,
    create_openai_client,
    generate_tutor_answer,
)

logger = logging.getLogger("rahat_oyren.rahat_ai.providers")


@dataclass
class _Circuit:
    failures: int = 0
    opened_at: float | None = None
    probe_in_flight: bool = False


_CIRCUITS: dict[tuple[str, str], _Circuit] = {}
_CIRCUITS_LOCK = threading.Lock()


def _circuit_allows(tenant_key: str, provider: str, *, now: float, reset_seconds: float) -> bool:
    key = (tenant_key, provider)
    with _CIRCUITS_LOCK:
        circuit = _CIRCUITS.get(key)
        if circuit is None or circuit.opened_at is None:
            return True
        if now - circuit.opened_at < reset_seconds:
            return False
        if circuit.probe_in_flight:
            return False
        circuit.probe_in_flight = True
        return True


def _circuit_success(tenant_key: str, provider: str) -> None:
    with _CIRCUITS_LOCK:
        _CIRCUITS[(tenant_key, provider)] = _Circuit()


def _circuit_neutral(tenant_key: str, provider: str) -> None:
    # A permanent client/configuration error is not evidence of provider outage.
    with _CIRCUITS_LOCK:
        circuit = _CIRCUITS.get((tenant_key, provider))
        if circuit is not None and circuit.probe_in_flight:
            circuit.probe_in_flight = False


def _circuit_failure(
    tenant_key: str,
    provider: str,
    *,
    now: float,
    threshold: int,
) -> None:
    with _CIRCUITS_LOCK:
        circuit = _CIRCUITS.setdefault((tenant_key, provider), _Circuit())
        circuit.failures += 1
        circuit.probe_in_flight = False
        if circuit.failures >= threshold:
            circuit.opened_at = now


def _reset_circuits_for_tests() -> None:
    with _CIRCUITS_LOCK:
        _CIRCUITS.clear()


def generate_with_provider_fallback(**kwargs: Any) -> str:
    """Try configured providers within one total deadline; never bypass safety refusals."""
    settings = kwargs["settings"]
    supplied_client = kwargs.pop("client", None)
    tenant_key = str(kwargs.pop("tenant_key", "unscoped"))
    request_id = str(kwargs.pop("request_id", "not-provided"))
    total_timeout = float(getattr(settings, "rahat_ai_total_timeout_seconds", 22))
    provider_timeout = float(getattr(settings, "rahat_ai_provider_timeout_seconds", 10))
    threshold = int(getattr(settings, "rahat_ai_circuit_failure_threshold", 3))
    reset_seconds = float(getattr(settings, "rahat_ai_circuit_reset_seconds", 20))
    if total_timeout <= 0 or provider_timeout <= 0 or threshold <= 0 or reset_seconds <= 0:
        raise AIConfigurationError("AI provider resilience konfiqurasiyası etibarsızdır")

    total_deadline = time.monotonic() + total_timeout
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
    attempted = 0
    for provider, model in configured:
        now = time.monotonic()
        remaining = total_deadline - now
        if remaining <= 0:
            last_error = AIProviderError("AI sorğusunun ümumi vaxt büdcəsi bitdi")
            break
        if not _circuit_allows(
            tenant_key, provider, now=now, reset_seconds=reset_seconds
        ):
            logger.warning(
                "Rahat AI provider circuit open (provider=%s, request_id=%s)",
                provider, request_id,
            )
            last_error = AIProviderError("AI provider circuit açıqdır")
            continue

        attempted += 1
        attempt_deadline = min(total_deadline, now + provider_timeout)
        try:
            client = (
                supplied_client
                if provider == "primary" and supplied_client is not None
                else create_openai_client(settings, provider=provider)
            )
            answer = generate_tutor_answer(
                **kwargs,
                client=client,
                model=model,
                deadline_at=attempt_deadline,
            )
            _circuit_success(tenant_key, provider)
            logger.info(
                "Rahat AI provider succeeded (provider=%s, request_id=%s)",
                provider, request_id,
            )
            return answer
        except AIContentSafetyError:
            _circuit_neutral(tenant_key, provider)
            # Never bypass a refusal or moderation failure by asking another model.
            raise
        except AIConfigurationError as exc:
            _circuit_neutral(tenant_key, provider)
            last_error = exc
            logger.warning(
                "Rahat AI provider configuration failed (provider=%s, request_id=%s)",
                provider, request_id,
            )
        except AIProviderError as exc:
            last_error = exc
            if exc.retryable:
                _circuit_failure(
                    tenant_key, provider, now=time.monotonic(), threshold=threshold
                )
            else:
                _circuit_neutral(tenant_key, provider)
            logger.warning(
                "Rahat AI provider attempt failed (provider=%s, retryable=%s, request_id=%s)",
                provider, exc.retryable, request_id,
            )
            if not exc.retryable:
                raise

    if attempted == 0 and last_error is None:
        last_error = AIProviderError("Bütün AI provider dövrələri açıqdır")
    raise AIProviderError(
        "Rahat AI təhlükəsiz cavabı ümumi vaxt büdcəsində hazırlaya bilmədi; "
        "bütün konfiqurasiya edilmiş provider cəhdləri uğursuz oldu."
    ) from last_error
