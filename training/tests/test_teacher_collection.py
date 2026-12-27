import hashlib

import pytest

from app.services.rahat_ai.corpus import (
    LicenseRef,
    ReviewStatus,
    SourceType,
)
from training.rahat_ai.teacher.collection import (
    QualityScores,
    ReviewDecision,
    TeacherCollectionError,
    apply_human_review,
    apply_license_review,
    apply_rule_audit,
    build_pending_record,
    read_pending_queue,
    write_pending_queue,
)


def _pending(**overrides):
    args = {
        "record_id": "teacher-001",
        "prompt": "Kəsrləri necə toplayırıq?",
        "target": "Məxrəclər eynidirsə surətlər toplanır.",
        "source_id": "teacher-run-001",
        "topic_id": "fractions",
        "lesson_id": "fractions-01",
        "group_id": "fractions-lesson-01",
        "split": "train",
        "license_ref": LicenseRef("CC-BY-4.0", "4.0"),
        "provider": "openai",
        "model": "teacher-model",
        "model_version": "2026-12",
        "generation_id": "generation-001",
        "generated_at": "2026-12-27T12:00:00+04:00",
        "prompt_template_sha256": hashlib.sha256(b"teacher-prompt-v1").hexdigest(),
        "license_evidence_reference": "provider-terms-review-001",
        "metadata": {"teacher_self_confidence": 0.91},
    }
    args.update(overrides)
    return build_pending_record(**args)


def _license_approved(record):
    return apply_license_review(
        record,
        decision="approve",
        reviewer="license-reviewer",
        audit_reference="license-review-001",
        evidence_reference="provider-terms-review-001",
        audited_at="2026-12-27T13:30:00+04:00",
    )


def _scores(**overrides):
    values = {
        "correctness": 5,
        "completeness": 4,
        "explanation": 4,
        "curriculum_alignment": 5,
    }
    values.update(overrides)
    return QualityScores(**values)


def test_teacher_llm_intake_always_starts_pending_and_keeps_provenance():
    record = _pending()
    assert record.source_type is SourceType.TEACHER_LLM
    assert record.review.status is ReviewStatus.PENDING_REVIEW
    assert record.metadata["teacher_llm"]["provider"] == "openai"
    assert record.metadata["teacher_llm"]["model_version"] == "2026-12"
    assert record.metadata["teacher_llm"]["prompt_template_sha256"] == hashlib.sha256(b"teacher-prompt-v1").hexdigest()
    assert record.metadata["teacher_llm"]["license_evidence_reference"] == "provider-terms-review-001"
    assert record.metadata["teacher_self_confidence"] == 0.91


def test_teacher_llm_intake_requires_explicit_commercial_license_and_provenance():
    with pytest.raises(TeacherCollectionError, match="lisenziya"):
        _pending(license_ref=LicenseRef("MIT", "N/A"))
    with pytest.raises(TeacherCollectionError, match="prompt_template_sha256"):
        _pending(prompt_template_sha256="not-a-hash")
    with pytest.raises(TeacherCollectionError, match="generated_at"):
        _pending(generated_at="2026-12-27T12:00:00")


def test_teacher_self_confidence_is_validated_but_not_used_as_evidence():
    with pytest.raises(ValueError):
        _pending(metadata={"teacher_self_confidence": 1.5})


def test_rule_audit_never_auto_verifies_a_record():
    record = apply_rule_audit(_pending(), checked_at="2026-12-27T13:00:00+04:00")
    assert record.review.status is ReviewStatus.PENDING_REVIEW
    assert record.metadata["rule_audit"]["passed"] is True
    assert record.metadata["rule_audit"]["issues"] == []


def test_human_approval_requires_a_passing_rule_audit():
    licensed = _license_approved(_pending())
    with pytest.raises(TeacherCollectionError, match="uğurlu qayda auditi"):
        apply_human_review(
            licensed,
            decision=ReviewDecision.APPROVE,
            reviewer="teacher-1",
            audit_reference="human-review-1",
            scores=_scores(),
        )


def test_human_approval_requires_all_quality_scores_above_threshold():
    audited = apply_rule_audit(_license_approved(_pending()))
    audited = apply_rule_audit(audited)
    with pytest.raises(TeacherCollectionError, match="correctness"):
        apply_human_review(
            audited,
            decision="approve",
            reviewer="teacher-1",
            audit_reference="human-review-2",
            scores=_scores(correctness=2.0),
            minimum_approval_score=3.0,
        )


def test_explicit_human_approval_marks_verified_with_complete_audit():
    audited = apply_rule_audit(_license_approved(_pending()))
    audited = apply_rule_audit(audited)
    reviewed = apply_human_review(
        audited,
        decision="approve",
        reviewer="teacher-1",
        audit_reference="human-review-3",
        scores=_scores(),
        audited_at="2026-12-27T14:00:00+04:00",
    )
    assert reviewed.review.status is ReviewStatus.VERIFIED
    assert reviewed.review.audited_by == "teacher-1"
    assert reviewed.review.audit_method == "human+rule"
    assert reviewed.review.audit_reference == "human-review-3"
    assert reviewed.metadata["quality_review"]["scores"]["correctness"] == 5
    assert len(reviewed.metadata["human_review_history"]) == 1


def test_explicit_human_rejection_is_audited():
    reviewed = apply_human_review(
        _pending(),
        decision="reject",
        reviewer="teacher-2",
        audit_reference="human-review-4",
        scores=_scores(correctness=1, completeness=2, explanation=1, curriculum_alignment=1),
        notes="Cavabın əsaslandırması yanlışdır.",
    )
    assert reviewed.review.status is ReviewStatus.REJECTED
    assert reviewed.review.audit_method == "human"
    assert reviewed.review.notes


def test_pending_queue_writes_only_pending_teacher_llm_records(tmp_path):
    path = tmp_path / "pending_review.jsonl"
    written = write_pending_queue([_pending()], path)
    rows = list(read_pending_queue(written))
    assert len(rows) == 1
    assert rows[0].record_id == "teacher-001"
    assert rows[0].review.status is ReviewStatus.PENDING_REVIEW
    assert rows[0].metadata["rule_audit"]["passed"] is True


def test_pending_queue_rejects_verified_records_and_does_not_publish(tmp_path):
    audited = apply_rule_audit(_license_approved(_pending()))
    audited = apply_rule_audit(audited)
    verified = apply_human_review(
        audited,
        decision="approve",
        reviewer="teacher-1",
        audit_reference="review-5",
        scores=_scores(),
    )
    path = tmp_path / "should-not-exist.jsonl"
    with pytest.raises(TeacherCollectionError, match="yalnız pending_review"):
        write_pending_queue([verified], path)
    assert not path.exists()


def test_pending_queue_rejects_overwrite(tmp_path):
    path = tmp_path / "pending.jsonl"
    path.write_text("existing", encoding="utf-8")
    with pytest.raises(TeacherCollectionError, match="artıq mövcuddur"):
        write_pending_queue([_pending()], path)
    assert path.read_text(encoding="utf-8") == "existing"


def test_review_rejects_naive_audit_timestamp():
    audited = apply_rule_audit(_license_approved(_pending()))
    audited = apply_rule_audit(audited)
    with pytest.raises(TeacherCollectionError, match="saat qurşağı"):
        apply_human_review(
            audited,
            decision="approve",
            reviewer="teacher-1",
            audit_reference="review-6",
            scores=_scores(),
            audited_at="2026-12-27T15:00:00",
        )


def test_quality_scores_reject_out_of_range_and_boolean_values():
    with pytest.raises(ValueError):
        QualityScores(6, 4, 4, 4)
    with pytest.raises(ValueError):
        QualityScores(True, 4, 4, 4)



def test_failed_rule_audit_cannot_be_overridden_by_human_approval():
    invalid = _pending(target="Kəsrləri necə toplayırıq?")
    audited = apply_rule_audit(invalid)
    assert audited.review.status is ReviewStatus.PENDING_REVIEW
    assert audited.metadata["rule_audit"]["passed"] is False
    licensed = _license_approved(audited)
    with pytest.raises(TeacherCollectionError, match="uğurlu qayda auditi"):
        apply_human_review(
            licensed,
            decision="approve",
            reviewer="teacher-1",
            audit_reference="review-failed-rule",
            scores=_scores(),
        )


def test_rule_audit_history_is_append_only_across_rechecks():
    record = apply_rule_audit(_pending(), checked_at="2026-12-27T13:00:00+04:00")
    rechecked = apply_rule_audit(record, checked_at="2026-12-27T13:30:00+04:00")
    assert len(rechecked.metadata["rule_audit_history"]) == 2
    assert rechecked.metadata["rule_audit_history"][0]["checked_at"] == "2026-12-27T13:00:00+04:00"
    assert rechecked.metadata["rule_audit_history"][1]["checked_at"] == "2026-12-27T13:30:00+04:00"



def test_license_approval_is_required_before_content_verification():
    audited = apply_rule_audit(_pending())
    with pytest.raises(TeacherCollectionError, match="lisenziya auditi"):
        apply_human_review(
            audited,
            decision="approve",
            reviewer="teacher-1",
            audit_reference="content-review-7",
            scores=_scores(),
        )


def test_license_evidence_reference_must_match_intake_provenance():
    record = _pending()
    with pytest.raises(TeacherCollectionError, match="uyğun gəlmir"):
        apply_license_review(
            record,
            decision="approve",
            reviewer="license-reviewer",
            audit_reference="license-review-2",
            evidence_reference="different-terms-reference",
        )


def test_rejected_license_cannot_be_followed_by_content_approval():
    audited = apply_rule_audit(_pending())
    rejected_license = apply_license_review(
        audited,
        decision="reject",
        reviewer="license-reviewer",
        audit_reference="license-review-reject",
        evidence_reference="provider-terms-review-001",
    )
    with pytest.raises(TeacherCollectionError, match="lisenziya auditi"):
        apply_human_review(
            rejected_license,
            decision="approve",
            reviewer="teacher-1",
            audit_reference="content-review-8",
            scores=_scores(),
        )
