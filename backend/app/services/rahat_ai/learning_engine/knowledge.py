"""Versionable knowledge-claim lifecycle with an append-only transition audit."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import StrEnum

from app.services.rahat_ai.learning_engine.probability import (
    EvidenceStatus,
    PosteriorEstimate,
)


class KnowledgeStatus(StrEnum):
    PROPOSED = "proposed"
    ACTIVE = "active"
    DISPUTED = "disputed"
    REJECTED = "rejected"
    SUPERSEDED = "superseded"


@dataclass(frozen=True, slots=True)
class KnowledgeTransition:
    """Immutable audit event for a knowledge status change."""

    from_status: KnowledgeStatus
    to_status: KnowledgeStatus
    posterior: float
    evidence_ids: tuple[str, ...]
    recorded_at: str


@dataclass(frozen=True, slots=True)
class KnowledgeRecord:
    claim_id: str
    statement: str
    status: KnowledgeStatus = KnowledgeStatus.PROPOSED
    last_posterior: float | None = None
    evaluation_evidence_ids: tuple[str, ...] = ()
    transition_history: tuple[KnowledgeTransition, ...] = ()

    def __post_init__(self) -> None:
        if not self.claim_id.strip():
            raise ValueError("claim_id boş ola bilməz")
        if not self.statement.strip():
            raise ValueError("statement boş ola bilməz")
        if self.last_posterior is not None and not 0 <= self.last_posterior <= 1:
            raise ValueError("last_posterior 0–1 aralığında olmalıdır")


def apply_evaluation(
    record: KnowledgeRecord,
    estimate: PosteriorEstimate,
) -> KnowledgeRecord:
    """Apply an evaluation and append an audit event when status changes.

    A rejected claim may become active again after new, strongly supporting
    verified evidence. The prior rejection is retained in transition_history.
    Reapplying an evaluation that leaves the status unchanged is idempotent.
    """
    if estimate.status == EvidenceStatus.SUPPORTED:
        status = KnowledgeStatus.ACTIVE
    elif estimate.status == EvidenceStatus.REFUTED:
        status = KnowledgeStatus.REJECTED
    elif estimate.status == EvidenceStatus.UNCERTAIN:
        status = KnowledgeStatus.DISPUTED
    else:
        status = record.status if record.status == KnowledgeStatus.ACTIVE else KnowledgeStatus.PROPOSED

    history = record.transition_history
    if status != record.status:
        event = KnowledgeTransition(
            from_status=record.status,
            to_status=status,
            posterior=estimate.posterior,
            evidence_ids=estimate.used_evidence_ids,
            recorded_at=datetime.now(timezone.utc).isoformat(),
        )
        history = (*history, event)

    return KnowledgeRecord(
        claim_id=record.claim_id,
        statement=record.statement,
        status=status,
        last_posterior=estimate.posterior,
        evaluation_evidence_ids=estimate.used_evidence_ids,
        transition_history=history,
    )
