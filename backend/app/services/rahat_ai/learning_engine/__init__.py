"""Rahat AI's first evidence-based learning and decision kernel.

This package stores auditable conclusions; it does not expose or claim to expose
a model's private chain-of-thought.
"""
from app.services.rahat_ai.learning_engine.decision import (
    ActionOption,
    DecisionResult,
    choose_action,
)
from app.services.rahat_ai.learning_engine.knowledge import (
    KnowledgeRecord,
    KnowledgeStatus,
    apply_evaluation,
)
from app.services.rahat_ai.learning_engine.probability import (
    Evidence,
    EvidenceStatus,
    EvaluationThresholds,
    PosteriorEstimate,
    estimate_posterior,
)

__all__ = [
    "ActionOption",
    "DecisionResult",
    "choose_action",
    "KnowledgeRecord",
    "KnowledgeStatus",
    "apply_evaluation",
    "Evidence",
    "EvidenceStatus",
    "EvaluationThresholds",
    "PosteriorEstimate",
    "estimate_posterior",
]
