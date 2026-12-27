"""Canonical training/inference text view; stored corpus text stays unchanged."""
from __future__ import annotations


def format_training_text(prompt: str, target: str, context: str | None = None) -> str:
    pieces = [context] if context else []
    pieces.extend((f"Sual: {prompt}", f"Cavab: {target}"))
    return "\n".join(pieces)
