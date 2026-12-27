"""Audited intake and human review for teacher-LLM generated corpus records."""
from __future__ import annotations

from dataclasses import asdict, dataclass, replace
from datetime import datetime, timezone
from enum import StrEnum
import json
import os
from pathlib import Path
import re
import tempfile
from typing import Any, Iterable, Iterator

from app.services.rahat_ai.corpus import (
    ALLOWED_SPLITS,
    CorpusRecord,
    LicenseRef,
    ReviewAudit,
    ReviewStatus,
    SourceType,
    normalized_text,
    read_jsonl,
    teacher_self_confidence,
    validate_records,
)


SHA256_PATTERN = re.compile(r"^[0-9a-f]{64}$")


class TeacherCollectionError(ValueError):
    """A teacher-LLM record cannot enter or pass the review workflow."""


class ReviewDecision(StrEnum):
    APPROVE = "approve"
    REJECT = "reject"


@dataclass(frozen=True, slots=True)
class QualityScores:
    correctness: float
    completeness: float
    explanation: float
    curriculum_alignment: float

    def __post_init__(self) -> None:
        for name, value in asdict(self).items():
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise ValueError(f"{name} balı 0–5 aralığında rəqəm olmalıdır")
            if not 0 <= value <= 5:
                raise ValueError(f"{name} balı 0–5 aralığında olmalıdır")


def _aware_timestamp(value: str, field: str) -> str:
    if not isinstance(value, str):
        raise TeacherCollectionError(f"{field} saat qurşaqlı ISO-8601 mətn olmalıdır")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise TeacherCollectionError(f"{field} ISO-8601 formatında olmalıdır") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise TeacherCollectionError(f"{field} saat qurşağı daşımalıdır")
    return value


def _required_text(value: str, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise TeacherCollectionError(f"{field} boş olmayan mətn olmalıdır")
    return value.strip()


def build_pending_record(
    *,
    record_id: str,
    prompt: str,
    target: str,
    source_id: str,
    topic_id: str,
    lesson_id: str,
    group_id: str,
    split: str,
    license_ref: LicenseRef,
    provider: str,
    model: str,
    model_version: str,
    generation_id: str,
    generated_at: str,
    prompt_template_sha256: str,
    license_evidence_reference: str,
    language: str = "az",
    context: str | None = None,
    metadata: dict[str, Any] | None = None,
) -> CorpusRecord:
    """Create a teacher-LLM example in pending_review; never auto-verify it."""
    text_fields = {
        "record_id": record_id,
        "prompt": prompt,
        "target": target,
        "source_id": source_id,
        "topic_id": topic_id,
        "lesson_id": lesson_id,
        "group_id": group_id,
        "provider": provider,
        "model": model,
        "model_version": model_version,
        "generation_id": generation_id,
        "license_evidence_reference": license_evidence_reference,
        "language": language,
    }
    cleaned = {key: _required_text(value, key) for key, value in text_fields.items()}
    if split not in ALLOWED_SPLITS:
        raise TeacherCollectionError(f"split train/validation/test olmalıdır: {split}")
    if not isinstance(license_ref, LicenseRef) or not license_ref.is_allowed():
        raise TeacherCollectionError("kommersiya istifadəsinə uyğun təsdiqlənmiş lisenziya cütü tələb olunur")
    generated_at = _aware_timestamp(generated_at, "generated_at")
    if not isinstance(prompt_template_sha256, str) or not SHA256_PATTERN.fullmatch(prompt_template_sha256):
        raise TeacherCollectionError("prompt_template_sha256 64 simvolluq kiçik hex SHA-256 olmalıdır")
    if context is not None and (not isinstance(context, str) or not context.strip()):
        raise TeacherCollectionError("context boş olmayan mətn və ya null olmalıdır")

    record_metadata = dict(metadata or {})
    reserved = {"teacher_llm", "rule_audit", "rule_audit_history", "quality_review", "human_review_history", "license_review", "license_review_history"}
    collision = sorted(reserved.intersection(record_metadata))
    if collision:
        raise TeacherCollectionError(f"metadata qorunan sahələri birbaşa təyin edilə bilməz: {', '.join(collision)}")
    teacher_self_confidence(record_metadata)
    record_metadata["teacher_llm"] = {
        "provider": cleaned["provider"],
        "model": cleaned["model"],
        "model_version": cleaned["model_version"],
        "generation_id": cleaned["generation_id"],
        "generated_at": generated_at,
        "prompt_template_sha256": prompt_template_sha256,
        "license_evidence_reference": cleaned["license_evidence_reference"],
    }

    return CorpusRecord(
        record_id=cleaned["record_id"],
        prompt=prompt,
        target=target,
        source_id=cleaned["source_id"],
        topic_id=cleaned["topic_id"],
        lesson_id=cleaned["lesson_id"],
        group_id=cleaned["group_id"],
        split=split,
        source_type=SourceType.TEACHER_LLM,
        license=license_ref,
        review=ReviewAudit(status=ReviewStatus.PENDING_REVIEW),
        language=cleaned["language"],
        context=context,
        metadata=record_metadata,
    )


def apply_rule_audit(
    record: CorpusRecord,
    *,
    checked_at: str | None = None,
) -> CorpusRecord:
    """Run structural checks and append an audit event without verifying."""
    if record.source_type is not SourceType.TEACHER_LLM:
        raise TeacherCollectionError("qayda auditi yalnız teacher_llm qeydləri üçündür")
    if record.review.status is not ReviewStatus.PENDING_REVIEW:
        raise TeacherCollectionError("qayda auditi yalnız pending_review qeydlərinə tətbiq olunur")

    issues: list[str] = []
    if not record.license.is_allowed():
        issues.append("license_not_allowed")
    if not record.source_id.strip() or not record.topic_id.strip() or not record.lesson_id.strip() or not record.group_id.strip():
        issues.append("missing_provenance_or_group_id")
    if not record.prompt.strip() or not record.target.strip():
        issues.append("empty_prompt_or_target")
    if normalized_text(record.prompt) == normalized_text(record.target):
        issues.append("prompt_equals_target")

    provenance = record.metadata.get("teacher_llm")
    if not isinstance(provenance, dict):
        issues.append("missing_teacher_llm_provenance")
    else:
        for field in ("provider", "model", "model_version", "generation_id"):
            value = provenance.get(field)
            if not isinstance(value, str) or not value.strip():
                issues.append(f"missing_teacher_llm_{field}")
        license_evidence = provenance.get("license_evidence_reference")
        if not isinstance(license_evidence, str) or not license_evidence.strip():
            issues.append("missing_license_evidence_reference")
        if not isinstance(provenance.get("prompt_template_sha256"), str) or not SHA256_PATTERN.fullmatch(
            provenance.get("prompt_template_sha256", "")
        ):
            issues.append("invalid_prompt_template_sha256")
        try:
            _aware_timestamp(provenance.get("generated_at"), "generated_at")
        except TeacherCollectionError:
            issues.append("invalid_generated_at")

    try:
        teacher_self_confidence(record.metadata)
    except (TypeError, ValueError):
        issues.append("invalid_teacher_self_confidence")

    timestamp = checked_at or datetime.now(timezone.utc).isoformat()
    timestamp = _aware_timestamp(timestamp, "checked_at")
    metadata = dict(record.metadata)
    history = metadata.get("rule_audit_history", [])
    if not isinstance(history, list):
        raise TeacherCollectionError("rule_audit_history siyahı olmalıdır")
    event = {
        "rule_version": "1.0",
        "checked_at": timestamp,
        "passed": not issues,
        "issues": sorted(set(issues)),
    }
    metadata["rule_audit_history"] = [*history, event]
    metadata["rule_audit"] = event
    # Rule checks may reject structure, but can never mark a record verified.
    return replace(record, metadata=metadata)



def apply_license_review(
    record: CorpusRecord,
    *,
    decision: ReviewDecision | str,
    reviewer: str,
    audit_reference: str,
    evidence_reference: str,
    audited_at: str | None = None,
) -> CorpusRecord:
    """Record an explicit human approval/rejection of the declared license basis.

    This step does not change review.status. A later content approval requires
    an approved license review whose evidence reference matches the intake.
    """
    if record.source_type is not SourceType.TEACHER_LLM:
        raise TeacherCollectionError("lisenziya baxışı yalnız teacher_llm qeydləri üçündür")
    if record.review.status is not ReviewStatus.PENDING_REVIEW:
        raise TeacherCollectionError("lisenziya baxışı yalnız pending_review qeydlərinə tətbiq olunur")
    try:
        decision = ReviewDecision(decision)
    except (ValueError, TypeError) as exc:
        raise TeacherCollectionError("license decision approve və ya reject olmalıdır") from exc
    reviewer = _required_text(reviewer, "license_reviewer")
    audit_reference = _required_text(audit_reference, "license_audit_reference")
    evidence_reference = _required_text(evidence_reference, "license_evidence_reference")
    provenance = record.metadata.get("teacher_llm")
    if not isinstance(provenance, dict):
        raise TeacherCollectionError("teacher_llm lisenziya provenance məlumatı yoxdur")
    if evidence_reference != provenance.get("license_evidence_reference"):
        raise TeacherCollectionError("lisenziya sübutu intake provenance ilə uyğun gəlmir")
    timestamp = audited_at or datetime.now(timezone.utc).isoformat()
    timestamp = _aware_timestamp(timestamp, "license_audited_at")

    metadata = dict(record.metadata)
    history = metadata.get("license_review_history", [])
    if not isinstance(history, list):
        raise TeacherCollectionError("license_review_history siyahı olmalıdır")
    event = {
        "decision": decision.value,
        "reviewer": reviewer,
        "audited_at": timestamp,
        "audit_reference": audit_reference,
        "evidence_reference": evidence_reference,
    }
    metadata["license_review_history"] = [*history, event]
    metadata["license_review"] = event
    return replace(record, metadata=metadata)


def apply_human_review(
    record: CorpusRecord,
    *,
    decision: ReviewDecision | str,
    reviewer: str,
    audit_reference: str,
    scores: QualityScores,
    audited_at: str | None = None,
    notes: str | None = None,
    minimum_approval_score: float = 3.0,
) -> CorpusRecord:
    """Apply an explicit human decision after the rule audit.

    Approval requires a passing rule audit and all four quality scores at or
    above the configurable threshold. A rule audit alone never verifies data.
    """
    if record.source_type is not SourceType.TEACHER_LLM:
        raise TeacherCollectionError("insan baxışı yalnız teacher_llm qeydləri üçündür")
    if record.review.status is not ReviewStatus.PENDING_REVIEW:
        raise TeacherCollectionError("yalnız pending_review qeydi nəzərdən keçirilə bilər")
    try:
        decision = ReviewDecision(decision)
    except (ValueError, TypeError) as exc:
        raise TeacherCollectionError("decision approve və ya reject olmalıdır") from exc
    reviewer = _required_text(reviewer, "reviewer")
    audit_reference = _required_text(audit_reference, "audit_reference")
    if not isinstance(scores, QualityScores):
        raise TeacherCollectionError("dörd keyfiyyət balı tələb olunur")
    if isinstance(minimum_approval_score, bool) or not isinstance(minimum_approval_score, (int, float)):
        raise TeacherCollectionError("minimum_approval_score rəqəm olmalıdır")
    if not 0 <= minimum_approval_score <= 5:
        raise TeacherCollectionError("minimum_approval_score 0–5 aralığında olmalıdır")
    if notes is not None and not isinstance(notes, str):
        raise TeacherCollectionError("notes mətn və ya null olmalıdır")
    notes = notes.strip() or None if notes is not None else None

    rule_audit = record.metadata.get("rule_audit")
    if decision is ReviewDecision.APPROVE:
        license_review = record.metadata.get("license_review")
        license_history = record.metadata.get("license_review_history")
        provenance = record.metadata.get("teacher_llm")
        if (
            not isinstance(license_review, dict)
            or license_review.get("decision") != "approve"
            or not isinstance(license_history, list)
            or not license_history
            or license_history[-1] != license_review
            or not isinstance(provenance, dict)
            or license_review.get("evidence_reference") != provenance.get("license_evidence_reference")
            or not isinstance(license_review.get("reviewer"), str)
            or not license_review.get("reviewer").strip()
            or not isinstance(license_review.get("audit_reference"), str)
            or not license_review.get("audit_reference").strip()
            or not _aware_timestamp(license_review.get("audited_at"), "license_review.audited_at")
        ):
            raise TeacherCollectionError("verified üçün ayrıca təsdiqlənmiş lisenziya auditi tələb olunur")
        rule_history = record.metadata.get("rule_audit_history")
        if (
            not isinstance(rule_audit, dict)
            or rule_audit.get("passed") is not True
            or not isinstance(rule_history, list)
            or not rule_history
            or rule_history[-1] != rule_audit
            or rule_audit.get("rule_version") != "1.0"
            or rule_audit.get("issues") != []
            or not _aware_timestamp(rule_audit.get("checked_at"), "rule_audit.checked_at")
        ):
            raise TeacherCollectionError("verified üçün əvvəlcə uğurlu qayda auditi tələb olunur")
        low_scores = [
            name for name, score in asdict(scores).items()
            if score < minimum_approval_score
        ]
        if low_scores:
            raise TeacherCollectionError(
                f"keyfiyyət balı həddən aşağıdır: {', '.join(low_scores)}"
            )

    timestamp = audited_at or datetime.now(timezone.utc).isoformat()
    timestamp = _aware_timestamp(timestamp, "audited_at")
    status = ReviewStatus.VERIFIED if decision is ReviewDecision.APPROVE else ReviewStatus.REJECTED
    audit_method = "human+rule" if isinstance(rule_audit, dict) else "human"

    metadata = dict(record.metadata)
    review_history = metadata.get("human_review_history", [])
    if not isinstance(review_history, list):
        raise TeacherCollectionError("human_review_history siyahı olmalıdır")
    event = {
        "decision": decision.value,
        "reviewer": reviewer,
        "audited_at": timestamp,
        "audit_reference": audit_reference,
        "audit_method": audit_method,
        "scores": asdict(scores),
        "minimum_approval_score": float(minimum_approval_score),
        "notes": notes,
    }
    metadata["human_review_history"] = [*review_history, event]
    metadata["quality_review"] = event

    review = ReviewAudit(
        status=status,
        audited_by=reviewer,
        audited_at=timestamp,
        audit_method=audit_method,
        audit_reference=audit_reference,
        notes=notes,
    )
    return replace(record, review=review, metadata=metadata)


def _record_payload(record: CorpusRecord) -> dict[str, Any]:
    return {
        "record_id": record.record_id,
        "prompt": record.prompt,
        "target": record.target,
        "source_id": record.source_id,
        "topic_id": record.topic_id,
        "lesson_id": record.lesson_id,
        "group_id": record.group_id,
        "split": record.split,
        "source_type": record.source_type.value,
        "license": {"spdx_id": record.license.spdx_id, "version": record.license.version},
        "review": {
            "status": record.review.status.value,
            "audited_by": record.review.audited_by,
            "audited_at": record.review.audited_at,
            "audit_method": record.review.audit_method,
            "audit_reference": record.review.audit_reference,
            "notes": record.review.notes,
        },
        "language": record.language,
        "context": record.context,
        "metadata": dict(record.metadata),
    }


def write_pending_queue(records: Iterable[CorpusRecord], destination: str | Path) -> Path:
    """Write a new pending-review queue atomically; never overwrite an existing queue."""
    path = Path(destination)
    if path.exists():
        raise TeacherCollectionError("pending queue faylı artıq mövcuddur")
    path.parent.mkdir(parents=True, exist_ok=True)
    staged_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="wb", prefix=f".{path.name}.", suffix=".tmp",
            dir=path.parent, delete=False,
        ) as staged:
            staged_path = Path(staged.name)
            for record in records:
                if record.source_type is not SourceType.TEACHER_LLM:
                    raise TeacherCollectionError("pending queue yalnız teacher_llm qeydlərini qəbul edir")
                if record.review.status is not ReviewStatus.PENDING_REVIEW:
                    raise TeacherCollectionError("pending queue yalnız pending_review qeydlərini qəbul edir")
                record = apply_rule_audit(record)
                try:
                    line = (
                        json.dumps(
                            _record_payload(record),
                            ensure_ascii=False,
                            sort_keys=True,
                            separators=(",", ":"),
                            allow_nan=False,
                        ) + "\n"
                    ).encode("utf-8")
                except (TypeError, ValueError) as exc:
                    raise TeacherCollectionError(f"{record.record_id}: JSONL kodlaşdırma xətası: {exc}") from exc
                staged.write(line)
            staged.flush()
            os.fsync(staged.fileno())

        report = validate_records(read_pending_queue(staged_path))
        if report.records_checked == 0:
            raise TeacherCollectionError("boş pending queue yaradıla bilməz")
        if not report.is_valid:
            codes = ", ".join(sorted({issue.code for issue in report.issues}))
            raise TeacherCollectionError(f"pending queue validasiyadan keçmədi: {codes}")
        os.replace(staged_path, path)
        staged_path = None
        return path
    finally:
        if staged_path is not None:
            staged_path.unlink(missing_ok=True)


def read_pending_queue(path: str | Path) -> Iterator[CorpusRecord]:
    """Read a pending queue and reject any row that is not awaiting review."""
    for record in read_jsonl(path):
        if record.source_type is not SourceType.TEACHER_LLM:
            raise TeacherCollectionError("queue daxilində teacher_llm olmayan qeyd var")
        if record.review.status is not ReviewStatus.PENDING_REVIEW:
            raise TeacherCollectionError("queue daxilində pending_review olmayan qeyd var")
        if not isinstance(record.metadata.get("teacher_llm"), dict):
            raise TeacherCollectionError("queue daxilində teacher_llm provenance yoxdur")
        yield record
