"""Auditable Bayesian evidence aggregation for candidate knowledge claims.

Likelihood ratios must be supplied by trusted, calibrated validators. Raw LLM
confidence, similarity scores, or repeated copies of one source are not proof.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
import math


class EvidenceStatus(StrEnum):
    INSUFFICIENT = "insufficient_evidence"
    SUPPORTED = "supported"
    UNCERTAIN = "uncertain"
    REFUTED = "refuted"


@dataclass(frozen=True, slots=True)
class Evidence:
    evidence_id: str
    independence_group: str
    likelihood_ratio: float
    verified: bool
    note: str = ""

    def __post_init__(self) -> None:
        if not self.evidence_id.strip():
            raise ValueError("evidence_id boş ola bilməz")
        if not self.independence_group.strip():
            raise ValueError("independence_group boş ola bilməz")
        if not math.isfinite(self.likelihood_ratio) or self.likelihood_ratio <= 0:
            raise ValueError("likelihood_ratio sonlu və sıfırdan böyük olmalıdır")


@dataclass(frozen=True, slots=True)
class EvaluationThresholds:
    supported: float = 0.95
    refuted: float = 0.05

    def __post_init__(self) -> None:
        if not (0 < self.refuted < self.supported < 1):
            raise ValueError("Hədlər 0 < refuted < supported < 1 şərtini ödəməlidir")


@dataclass(frozen=True, slots=True)
class PosteriorEstimate:
    prior: float
    posterior: float
    status: EvidenceStatus
    used_evidence_ids: tuple[str, ...]
    ignored_evidence_ids: tuple[str, ...]


def _logit(probability: float) -> float:
    return math.log(probability) - math.log1p(-probability)


def _sigmoid(value: float) -> float:
    if value >= 0:
        z = math.exp(-value)
        return 1.0 / (1.0 + z)
    z = math.exp(value)
    return z / (1.0 + z)


def estimate_posterior(
    prior: float,
    evidence: list[Evidence] | tuple[Evidence, ...],
    thresholds: EvaluationThresholds | None = None,
) -> PosteriorEstimate:
    """Combine independent, verified evidence using Bayes' odds form.

    Only the first verified item in each independence_group is counted.
    Unverified model outputs and correlated duplicates are retained in the
    ignored ID list so callers can audit why they did not affect the result.
    """
    if not math.isfinite(prior) or not 0 < prior < 1:
        raise ValueError("prior 0 ilə 1 arasında olmalıdır")
    policy = thresholds or EvaluationThresholds()
    log_odds = _logit(prior)
    used: list[str] = []
    ignored: list[str] = []
    seen_groups: set[str] = set()

    for item in evidence:
        if not item.verified:
            ignored.append(item.evidence_id)
            continue
        if item.independence_group in seen_groups:
            ignored.append(item.evidence_id)
            continue
        seen_groups.add(item.independence_group)
        log_odds += math.log(item.likelihood_ratio)
        used.append(item.evidence_id)

    posterior = _sigmoid(log_odds)
    if not used:
        status = EvidenceStatus.INSUFFICIENT
    elif posterior >= policy.supported:
        status = EvidenceStatus.SUPPORTED
    elif posterior <= policy.refuted:
        status = EvidenceStatus.REFUTED
    else:
        status = EvidenceStatus.UNCERTAIN

    return PosteriorEstimate(
        prior=prior,
        posterior=posterior,
        status=status,
        used_evidence_ids=tuple(used),
        ignored_evidence_ids=tuple(ignored),
    )
