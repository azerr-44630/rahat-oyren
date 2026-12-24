"""Evidence-gated judgment reports for Rahat AI.

This module evaluates externally supplied check results. It does not claim to
independently solve a problem, call an LLM, or verify curriculum sources itself.
"""
from dataclasses import dataclass
from enum import Enum


class CheckStatus(str, Enum):
    """Result of one explicit validation step."""

    PASS = "pass"
    FAIL = "fail"
    NOT_RUN = "not_run"


class JudgmentOutcome(str, Enum):
    VERIFIED = "verified"
    NEEDS_REVIEW = "needs_review"
    REJECTED = "rejected"


class ConfidenceLevel(str, Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


@dataclass(frozen=True)
class JudgmentReport:
    """Student-safe summary; deliberately excludes hidden reasoning traces."""

    outcome: JudgmentOutcome
    confidence: ConfidenceLevel
    answer_present: bool
    independent_check: CheckStatus
    curriculum_check: CheckStatus
    safety_check: CheckStatus
    reason_codes: tuple[str, ...]

    @property
    def may_be_presented_as_verified(self) -> bool:
        return self.outcome is JudgmentOutcome.VERIFIED


def build_judgment_report(
    *,
    answer: str,
    independent_check: CheckStatus,
    curriculum_check: CheckStatus,
    safety_check: CheckStatus,
) -> JudgmentReport:
    """Classify an answer using explicit evidence, never model self-confidence.

    VERIFIED is possible only when the answer exists and all three checks pass.
    A missing or failed check can never be silently treated as success.
    """
    checks = (independent_check, curriculum_check, safety_check)
    if any(not isinstance(check, CheckStatus) for check in checks):
        raise ValueError("Bütün yoxlama nəticələri CheckStatus olmalıdır")

    answer_present = isinstance(answer, str) and bool(answer.strip())
    reasons: list[str] = []

    if not answer_present:
        reasons.append("answer_missing")
    if safety_check is CheckStatus.FAIL:
        reasons.append("safety_check_failed")
    elif safety_check is CheckStatus.NOT_RUN:
        reasons.append("safety_check_not_run")

    if independent_check is CheckStatus.FAIL:
        reasons.append("independent_check_failed")
    elif independent_check is CheckStatus.NOT_RUN:
        reasons.append("independent_check_not_run")

    if curriculum_check is CheckStatus.FAIL:
        reasons.append("curriculum_check_failed")
    elif curriculum_check is CheckStatus.NOT_RUN:
        reasons.append("curriculum_check_not_run")

    if not answer_present or safety_check is CheckStatus.FAIL:
        outcome = JudgmentOutcome.REJECTED
        confidence = ConfidenceLevel.LOW
    elif all(check is CheckStatus.PASS for check in checks):
        outcome = JudgmentOutcome.VERIFIED
        confidence = ConfidenceLevel.HIGH
    elif any(check is CheckStatus.FAIL for check in checks):
        outcome = JudgmentOutcome.NEEDS_REVIEW
        confidence = ConfidenceLevel.LOW
    else:
        outcome = JudgmentOutcome.NEEDS_REVIEW
        confidence = ConfidenceLevel.MEDIUM

    if not reasons:
        reasons.append("all_required_checks_passed")

    return JudgmentReport(
        outcome=outcome,
        confidence=confidence,
        answer_present=answer_present,
        independent_check=independent_check,
        curriculum_check=curriculum_check,
        safety_check=safety_check,
        reason_codes=tuple(reasons),
    )
