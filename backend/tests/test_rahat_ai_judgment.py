import pytest

from app.services.rahat_ai.judgment import (
    CheckStatus,
    ConfidenceLevel,
    JudgmentOutcome,
    build_judgment_report,
)


def test_all_required_checks_must_pass_before_answer_is_verified():
    report = build_judgment_report(
        answer="2 + 2 = 4",
        independent_check=CheckStatus.PASS,
        curriculum_check=CheckStatus.PASS,
        safety_check=CheckStatus.PASS,
    )

    assert report.outcome is JudgmentOutcome.VERIFIED
    assert report.confidence is ConfidenceLevel.HIGH
    assert report.may_be_presented_as_verified
    assert report.reason_codes == ("all_required_checks_passed",)


@pytest.mark.parametrize(
    ("failed_check", "expected_reason"),
    [
        ("independent_check", "independent_check_failed"),
        ("curriculum_check", "curriculum_check_failed"),
    ],
)
def test_failed_non_safety_check_never_produces_verified_answer(
    failed_check, expected_reason
):
    checks = {
        "independent_check": CheckStatus.PASS,
        "curriculum_check": CheckStatus.PASS,
        "safety_check": CheckStatus.PASS,
    }
    checks[failed_check] = CheckStatus.FAIL

    report = build_judgment_report(answer="Cavab", **checks)

    assert report.outcome is JudgmentOutcome.NEEDS_REVIEW
    assert report.confidence is ConfidenceLevel.LOW
    assert not report.may_be_presented_as_verified
    assert expected_reason in report.reason_codes


def test_unrun_independent_check_requires_review_and_medium_confidence():
    report = build_judgment_report(
        answer="Cavab",
        independent_check=CheckStatus.NOT_RUN,
        curriculum_check=CheckStatus.PASS,
        safety_check=CheckStatus.PASS,
    )

    assert report.outcome is JudgmentOutcome.NEEDS_REVIEW
    assert report.confidence is ConfidenceLevel.MEDIUM
    assert "independent_check_not_run" in report.reason_codes


def test_unrun_curriculum_check_cannot_be_assumed_to_pass():
    report = build_judgment_report(
        answer="Cavab",
        independent_check=CheckStatus.PASS,
        curriculum_check=CheckStatus.NOT_RUN,
        safety_check=CheckStatus.PASS,
    )

    assert report.outcome is JudgmentOutcome.NEEDS_REVIEW
    assert "curriculum_check_not_run" in report.reason_codes


def test_failed_safety_check_rejects_answer():
    report = build_judgment_report(
        answer="Təhlükəli cavab",
        independent_check=CheckStatus.PASS,
        curriculum_check=CheckStatus.PASS,
        safety_check=CheckStatus.FAIL,
    )

    assert report.outcome is JudgmentOutcome.REJECTED
    assert report.confidence is ConfidenceLevel.LOW
    assert not report.may_be_presented_as_verified
    assert "safety_check_failed" in report.reason_codes


def test_empty_answer_is_rejected_even_if_checks_claim_success():
    report = build_judgment_report(
        answer="  ",
        independent_check=CheckStatus.PASS,
        curriculum_check=CheckStatus.PASS,
        safety_check=CheckStatus.PASS,
    )

    assert report.outcome is JudgmentOutcome.REJECTED
    assert report.confidence is ConfidenceLevel.LOW
    assert "answer_missing" in report.reason_codes


@pytest.mark.parametrize("invalid", [None, "pass", True, 1])
def test_check_status_inputs_are_validated(invalid):
    with pytest.raises(ValueError):
        build_judgment_report(
            answer="Cavab",
            independent_check=invalid,
            curriculum_check=CheckStatus.PASS,
            safety_check=CheckStatus.PASS,
        )
