"""Deterministic corpus validation, exact-duplicate detection, and split leakage checks."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from hashlib import sha256
from itertools import combinations
import json
import re
from collections.abc import Mapping
from typing import Iterable
from urllib.parse import urlparse

from app.services.rahat_ai.corpus.normalization import normalized_text
from app.services.rahat_ai.corpus.schema import (
    ALLOWED_SPLITS,
    CorpusRecord,
    ReviewStatus,
    teacher_self_confidence,
)


@dataclass(frozen=True, slots=True)
class ValidationIssue:
    code: str
    message: str
    record_ids: tuple[str, ...] = ()
    split_pair: tuple[str, str] | None = None


@dataclass(frozen=True, slots=True)
class ValidationReport:
    records_checked: int
    issues: tuple[ValidationIssue, ...]

    @property
    def is_valid(self) -> bool:
        return not self.issues


def _content_fingerprint(record: CorpusRecord) -> str:
    canonical = [
        normalized_text(record.prompt),
        normalized_text(record.target),
        normalized_text(record.context or ""),
    ]
    payload = json.dumps(canonical, ensure_ascii=False, separators=(",", ":"))
    return sha256(payload.encode("utf-8")).hexdigest()


def _audit_timestamp_is_aware(value: str | None) -> bool:
    if value is None:
        return False
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return False
    return parsed.tzinfo is not None and parsed.utcoffset() is not None


def validate_records(records: Iterable[CorpusRecord]) -> ValidationReport:
    """Validate record invariants and detect duplicates/leakage across all splits.

    group_id is an indivisible split boundary. Exact content duplicates are
    detected using normalization-contract-v1 text, including glyph variants.
    No fuzzy or paraphrase matching is attempted.
    """
    issues: list[ValidationIssue] = []
    records_checked = 0
    ids: dict[str, list[str]] = {}
    groups: dict[str, dict[str, list[str]]] = {}
    fingerprints: dict[str, list[tuple[str, str]]] = {}

    for record in records:
        records_checked += 1
        ids.setdefault(record.record_id, []).append(record.record_id)

        if record.split not in ALLOWED_SPLITS:
            issues.append(ValidationIssue(
                "invalid_split", f"İcazəsiz split: {record.split}",
                (record.record_id,),
            ))
        if not record.group_id.strip():
            issues.append(ValidationIssue(
                "missing_group_id", "group_id boş ola bilməz", (record.record_id,),
            ))
        else:
            groups.setdefault(record.group_id, {}).setdefault(record.split, []).append(record.record_id)

        if not record.license.is_allowed():
            issues.append(ValidationIssue(
                "license_not_allowed",
                f"İcazə siyahısında olmayan lisenziya: {record.license.spdx_id}/{record.license.version}",
                (record.record_id,),
            ))

        if record.review.status in (ReviewStatus.VERIFIED, ReviewStatus.REJECTED):
            audit_fields = (
                record.review.audited_by,
                record.review.audited_at,
                record.review.audit_method,
                record.review.audit_reference,
            )
            if any(not value for value in audit_fields) or not _audit_timestamp_is_aware(record.review.audited_at):
                issues.append(ValidationIssue(
                    "incomplete_review_audit",
                    "verified/rejected qeyd tam və saat qurşaqlı audit məlumatı daşımalıdır",
                    (record.record_id,),
                ))

        if record.curriculum_ref is not None:
            if not isinstance(record.curriculum_ref, Mapping):
                issues.append(ValidationIssue(
                    "invalid_curriculum_ref",
                    "curriculum_ref obyekt olmalıdır",
                    (record.record_id,),
                ))
            else:
                curriculum_grade = record.curriculum_ref.get("grade_level")
                if curriculum_grade is not None and (
                    isinstance(curriculum_grade, bool)
                    or not isinstance(curriculum_grade, int)
                    or not 1 <= curriculum_grade <= 11
                ):
                    issues.append(ValidationIssue(
                        "invalid_curriculum_grade_level",
                        "curriculum_ref.grade_level 1–11 aralığında tam ədəd olmalıdır",
                        (record.record_id,),
                    ))
                curriculum_status = record.curriculum_ref.get("status", "hold")
                if (
                    not isinstance(curriculum_status, str)
                    or curriculum_status not in {"verified", "hold", "excluded"}
                ):
                    issues.append(ValidationIssue(
                        "invalid_curriculum_status",
                        "curriculum_ref.status verified/hold/excluded olmalıdır",
                        (record.record_id,),
                    ))
                if curriculum_status == "verified":
                    curriculum_subject = record.curriculum_ref.get("subject_code")
                    if (
                        not isinstance(curriculum_subject, str)
                        or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", curriculum_subject)
                    ):
                        issues.append(ValidationIssue(
                            "invalid_curriculum_subject_code",
                            "verified curriculum_ref.subject_code formatı yanlışdır",
                            (record.record_id,),
                        ))
                    required_curriculum_fields = (
                        "subject_code",
                        "standard_code",
                        "source_reference",
                        "source_revision",
                        "reviewed_by",
                        "reviewed_at",
                    )
                    missing_curriculum_fields = [
                        field_name
                        for field_name in required_curriculum_fields
                        if (
                            not isinstance(record.curriculum_ref.get(field_name), str)
                            or not record.curriculum_ref.get(field_name).strip()
                        )
                    ]
                    if curriculum_grade is None:
                        missing_curriculum_fields.append("grade_level")
                    reviewed_at = record.curriculum_ref.get("reviewed_at")
                    source_reference = record.curriculum_ref.get("source_reference")
                    parsed_source_reference = (
                        urlparse(source_reference)
                        if isinstance(source_reference, str)
                        else None
                    )
                    if (
                        missing_curriculum_fields
                        or not isinstance(reviewed_at, str)
                        or not _audit_timestamp_is_aware(reviewed_at)
                        or parsed_source_reference is None
                        or parsed_source_reference.scheme != "https"
                        or not parsed_source_reference.netloc
                    ):
                        issues.append(ValidationIssue(
                            "incomplete_curriculum_ref",
                            "verified curriculum_ref tam standart, HTTPS mənbə, versiya və müəllim audit məlumatı daşımalıdır",
                            (record.record_id,),
                        ))

        try:
            teacher_self_confidence(record.metadata)
        except (TypeError, ValueError) as exc:
            issues.append(ValidationIssue(
                "invalid_teacher_self_confidence", str(exc), (record.record_id,),
            ))

        fingerprints.setdefault(_content_fingerprint(record), []).append((record.record_id, record.split))

    for record_id, duplicates in ids.items():
        if len(duplicates) > 1:
            issues.append(ValidationIssue(
                "duplicate_record_id",
                f"record_id təkrarlanır: {record_id}",
                tuple(sorted(duplicates)),
            ))

    for group_id, split_records in groups.items():
        split_names = sorted(split_records)
        for left, right in combinations(split_names, 2):
            issues.append(ValidationIssue(
                "group_split_leakage",
                f"group_id {group_id} həm {left}, həm {right} split-indədir",
                tuple(sorted(split_records[left] + split_records[right])),
                (left, right),
            ))

    for duplicates in fingerprints.values():
        if len(duplicates) > 1:
            ordered = sorted(duplicates)
            for (first_id, first_split), (duplicate_id, duplicate_split) in combinations(ordered, 2):
                issues.append(ValidationIssue(
                    "duplicate_content",
                    f"{duplicate_id} məzmun baxımından {first_id} ilə eynidir",
                    (first_id, duplicate_id),
                    tuple(sorted((first_split, duplicate_split))) if first_split != duplicate_split else None,
                ))

    issues.sort(key=lambda issue: (
        issue.code,
        issue.record_ids,
        issue.split_pair or ("", ""),
        issue.message,
    ))
    return ValidationReport(records_checked=records_checked, issues=tuple(issues))
