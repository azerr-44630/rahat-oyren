"""Canonical text view shared by tokenizer and model training."""
from __future__ import annotations


def format_training_text(prompt: str, target: str, context: str | None = None) -> str:
    """Format a record without modifying its stored original text."""
    pieces = [context] if context else []
    pieces.extend((f"Sual: {prompt}", f"Cavab: {target}"))
    return "\n".join(pieces)
