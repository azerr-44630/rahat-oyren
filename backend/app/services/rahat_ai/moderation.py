"""Provider-scoped moderation adapters.

Each generation provider owns its moderation adapter. A provider must never
silently fall back to another provider's moderation API: doing so couples
availability, policy semantics, and billing across otherwise independent
providers.
"""
from __future__ import annotations

from typing import Any, Protocol


class ModerationAdapter(Protocol):
    """Contract implemented by the moderation system paired with a model."""

    provider: str

    def flags(self, text: str | list[str]) -> list[bool]:
        """Return one moderation decision for each non-empty supplied text."""

    def is_flagged(self, text: str | list[str]) -> bool:
        """Return whether any supplied text is flagged."""


class OpenAIModerationAdapter:
    """Default moderation adapter for OpenAI-generated answers."""

    provider = "openai"
    model = "omni-moderation-latest"

    def __init__(self, client: Any) -> None:
        self._client = client

    def flags(self, text: str | list[str]) -> list[bool]:
        values = [text] if isinstance(text, str) else text
        bounded_values = [
            value[:4000]
            for value in values
            if isinstance(value, str) and value.strip()
        ]
        if not bounded_values:
            raise ValueError("Moderasiya üçün mətn təqdim edilməyib")

        moderation_input: str | list[str] = (
            bounded_values[0] if len(bounded_values) == 1 else bounded_values
        )
        result = self._client.moderations.create(
            model=self.model,
            input=moderation_input,
        )
        results = getattr(result, "results", None)
        if not results or len(results) != len(bounded_values):
            raise RuntimeError(
                "Moderasiya xidməti bütün mətnlər üçün nəticə qaytarmadı"
            )
        flags: list[bool] = []
        for item in results:
            flagged = getattr(item, "flagged", None)
            if not isinstance(flagged, bool):
                raise RuntimeError(
                    "Moderasiya xidməti etibarlı flagged nəticəsi qaytarmadı"
                )
            flags.append(flagged)
        return flags

    def is_flagged(self, text: str | list[str]) -> bool:
        return any(self.flags(text))


class ModerationAdapterUnavailable(RuntimeError):
    """Raised instead of silently borrowing another provider's moderation API."""


def get_moderation_adapter(
    provider: str,
    adapters: dict[str, ModerationAdapter],
) -> ModerationAdapter:
    """Resolve an exact provider adapter; never fall back across providers."""
    adapter = adapters.get(provider)
    if adapter is None:
        raise ModerationAdapterUnavailable(
            f"{provider} üçün ayrıca moderasiya adapteri qeydiyyatdan keçməyib"
        )
    if adapter.provider != provider:
        raise ValueError(
            f"Moderasiya adapterinin provider identifikatoru uyğun deyil: {provider}"
        )
    return adapter
