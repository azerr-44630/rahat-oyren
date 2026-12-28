"""Fail-closed validation for consented real teacher–student dialogue records.

This module validates metadata and readiness only. It does not collect data,
verify the external consent ledger, or replace legal/pedagogical approval.
"""
from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass
from hashlib import sha256
from typing import Any, BinaryIO, Iterable, Iterator, Mapping
from uuid import UUID

DIALOGUE_SCHEMA_VERSION = "rahat-human-dialogue-v0.1"
_ALLOWED_KEYS = {
    "record_id", "dialogue_id", "turn_index", "speaker_role", "speaker_ref",
    "text", "source_kind", "subject_code", "grade_band", "topic_code",
    "learning_outcome_code", "turn_type", "consent_ref_student",
    "consent_ref_teacher", "school_authorization_ref", "student_rights_ref",
    "teacher_rights_ref", "consent_scope_version", "consent_status",
    "consent_verified_by", "consent_verified_at", "rights_reviewed_by",
    "rights_reviewed_at", "redaction_reviewed_by", "redaction_reviewed_at",
    "pedagogical_reviewed_by", "pedagogical_reviewed_at", "redaction_status",
    "pedagogical_review_status", "rights_status", "withdrawal_status", "split",
    "provenance_ref", "content_hash", "schema_version", "language",
}
_SUBJECT_CODE_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
_EMAIL_RE = re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.IGNORECASE)
_AZ_PHONE_RE = re.compile(
    r"(?<!\d)(?:\+994[\s().-]*|0)(?:50|51|55|70|77|99|10)(?:[\s().-]*\d){7}(?!\d)"
)
_GRADE_BANDS = {"1-4", "5-7", "8-11"}
_LANGUAGES = {"az", "ru", "en"}
_SOURCE_KINDS = {"in_platform_supervised_lesson", "in_platform_assignment"}
_TURN_TYPES = {
    "student_question", "student_attempt", "teacher_hint",
    "teacher_explanation", "teacher_correction", "student_revision",
    "teacher_feedback", "other",
}
_SPEAKER_ROLES = {"student", "teacher"}
_SPLITS = {"train", "validation", "test"}
_CONSENT_STATUSES = {"hold", "verified", "rejected"}
_REDACTION_STATUSES = {"pending", "passed", "rejected"}
_PEDAGOGICAL_STATUSES = {"pending", "approved", "rejected"}
_RIGHTS_STATUSES = {"hold", "verified", "rejected"}
_WITHDRAWAL_STATUSES = {"active", "withdrawn", "expired"}


class DialogueJSONLError(ValueError):
    """A JSONL dialogue row violates the strict ingestion contract."""


@dataclass(frozen=True, slots=True)
class HumanDialogueRecord:
    record_id: str
    dialogue_id: str
    turn_index: int
    speaker_role: str
    speaker_ref: str
    text: str
    source_kind: str
    subject_code: str
    grade_band: str
    turn_type: str
    consent_ref_student: str
    consent_ref_teacher: str
    school_authorization_ref: str
    student_rights_ref: str
    teacher_rights_ref: str
    consent_scope_version: str
    consent_status: str
    consent_verified_by: str | None
    consent_verified_at: str | None
    rights_reviewed_by: str | None
    rights_reviewed_at: str | None
    redaction_reviewed_by: str | None
    redaction_reviewed_at: str | None
    pedagogical_reviewed_by: str | None
    pedagogical_reviewed_at: str | None
    redaction_status: str
    pedagogical_review_status: str
    rights_status: str
    withdrawal_status: str
    split: str
    provenance_ref: str
    content_hash: str
    schema_version: str = DIALOGUE_SCHEMA_VERSION
    topic_code: str | None = None
    learning_outcome_code: str | None = None
    language: str = "az"


@dataclass(frozen=True, slots=True)
class DialogueValidationIssue:
    code: str
    message: str
    record_ids: tuple[str, ...] = ()
    dialogue_id: str | None = None


@dataclass(frozen=True, slots=True)
class DialogueValidationReport:
    records_checked: int
    dialogues_checked: int
    errors: tuple[DialogueValidationIssue, ...]
    training_blockers: tuple[DialogueValidationIssue, ...]
    dialogue_integrity_checked: bool = False

    @property
    def is_valid(self) -> bool:
        return not self.errors

    @property
    def training_eligible(self) -> bool:
        return (
            self.is_valid
            and not self.training_blockers
            and self.dialogue_integrity_checked
        )


def _required_string(data: Mapping[str, Any], key: str) -> str:
    value = data.get(key)
    if not isinstance(value, str) or not value.strip():
        raise DialogueJSONLError(f"{key} boş olmayan mətn olmalıdır")
    return value


def _optional_string(data: Mapping[str, Any], key: str) -> str | None:
    value = data.get(key)
    if value is None:
        return None
    if not isinstance(value, str) or not value.strip():
        raise DialogueJSONLError(f"{key} mətn və ya null olmalıdır")
    return value


def _uuid4_string(data: Mapping[str, Any], key: str) -> str:
    value = _required_string(data, key)
    try:
        parsed = UUID(value)
    except ValueError as exc:
        raise DialogueJSONLError(f"{key} UUID olmalıdır") from exc
    if parsed.version != 4:
        raise DialogueJSONLError(f"{key} təsadüfi UUID v4 olmalıdır")
    return value


def _optional_opaque_ref(data: Mapping[str, Any], key: str) -> str | None:
    value = _optional_string(data, key)
    if value is not None and (
        len(value) > 128 or _EMAIL_RE.search(value) or _AZ_PHONE_RE.search(value)
    ):
        raise DialogueJSONLError(f"{key} şəxsi məlumat daşıya bilməz")
    return value


def _choice(data: Mapping[str, Any], key: str, allowed: set[str]) -> str:
    value = _required_string(data, key)
    if value not in allowed:
        raise DialogueJSONLError(f"{key} üçün icazəsiz dəyər: {value}")
    return value


def _opaque_ref(data: Mapping[str, Any], key: str) -> str:
    value = _required_string(data, key)
    if len(value) > 128 or _EMAIL_RE.search(value) or _AZ_PHONE_RE.search(value):
        raise DialogueJSONLError(f"{key} şəxsi məlumat daşıya bilməz")
    return value


def parse_human_dialogue_record(data: Mapping[str, Any]) -> HumanDialogueRecord:
    """Parse one strict record. Unknown keys and missing consent references fail closed."""
    if not isinstance(data, Mapping):
        raise DialogueJSONLError("kök JSON obyekti olmalıdır")
    unknown = sorted(set(data) - _ALLOWED_KEYS)
    if unknown:
        raise DialogueJSONLError(f"naməlum sahələr: {', '.join(unknown)}")

    turn_index = data.get("turn_index")
    if isinstance(turn_index, bool) or not isinstance(turn_index, int) or turn_index < 0:
        raise DialogueJSONLError("turn_index mənfi olmayan tam ədəd olmalıdır")

    schema_version = _required_string(data, "schema_version")
    if schema_version != DIALOGUE_SCHEMA_VERSION:
        raise DialogueJSONLError(f"dəstəklənməyən schema_version: {schema_version}")

    language = data.get("language", "az")
    if not isinstance(language, str) or language not in _LANGUAGES:
        raise DialogueJSONLError("language az, ru və ya en olmalıdır")

    subject_code = _required_string(data, "subject_code")
    if not _SUBJECT_CODE_RE.fullmatch(subject_code):
        raise DialogueJSONLError("subject_code kiçik hərfli slug formatında olmalıdır")

    grade_band = _choice(data, "grade_band", _GRADE_BANDS)
    text = _required_string(data, "text")
    if len(text) > 8000:
        raise DialogueJSONLError("text 8000 simvoldan uzun ola bilməz")

    content_hash = _required_string(data, "content_hash")
    if not _SHA256_RE.fullmatch(content_hash):
        raise DialogueJSONLError("content_hash 64 simvolluq SHA-256 hex olmalıdır")

    return HumanDialogueRecord(
        record_id=_uuid4_string(data, "record_id"),
        dialogue_id=_uuid4_string(data, "dialogue_id"),
        turn_index=turn_index,
        speaker_role=_choice(data, "speaker_role", _SPEAKER_ROLES),
        speaker_ref=_uuid4_string(data, "speaker_ref"),
        text=text,
        source_kind=_choice(data, "source_kind", _SOURCE_KINDS),
        subject_code=subject_code,
        grade_band=grade_band,
        turn_type=_choice(data, "turn_type", _TURN_TYPES),
        consent_ref_student=_opaque_ref(data, "consent_ref_student"),
        consent_ref_teacher=_opaque_ref(data, "consent_ref_teacher"),
        school_authorization_ref=_opaque_ref(data, "school_authorization_ref"),
        student_rights_ref=_opaque_ref(data, "student_rights_ref"),
        teacher_rights_ref=_opaque_ref(data, "teacher_rights_ref"),
        consent_scope_version=_required_string(data, "consent_scope_version"),
        consent_status=_choice(data, "consent_status", _CONSENT_STATUSES),
        consent_verified_by=_optional_opaque_ref(data, "consent_verified_by"),
        consent_verified_at=_optional_string(data, "consent_verified_at"),
        rights_reviewed_by=_optional_opaque_ref(data, "rights_reviewed_by"),
        rights_reviewed_at=_optional_string(data, "rights_reviewed_at"),
        redaction_reviewed_by=_optional_opaque_ref(data, "redaction_reviewed_by"),
        redaction_reviewed_at=_optional_string(data, "redaction_reviewed_at"),
        pedagogical_reviewed_by=_optional_opaque_ref(data, "pedagogical_reviewed_by"),
        pedagogical_reviewed_at=_optional_string(data, "pedagogical_reviewed_at"),
        redaction_status=_choice(data, "redaction_status", _REDACTION_STATUSES),
        pedagogical_review_status=_choice(
            data, "pedagogical_review_status", _PEDAGOGICAL_STATUSES
        ),
        rights_status=_choice(data, "rights_status", _RIGHTS_STATUSES),
        withdrawal_status=_choice(data, "withdrawal_status", _WITHDRAWAL_STATUSES),
        split=_choice(data, "split", _SPLITS),
        provenance_ref=_opaque_ref(data, "provenance_ref"),
        content_hash=content_hash,
        schema_version=schema_version,
        topic_code=_optional_string(data, "topic_code"),
        learning_outcome_code=_optional_string(data, "learning_outcome_code"),
        language=language,
    )


def _training_blockers(record: HumanDialogueRecord) -> list[DialogueValidationIssue]:
    blockers: list[DialogueValidationIssue] = []
    if record.consent_status != "verified":
        blockers.append(DialogueValidationIssue(
            "consent_not_verified", "Hər iki spikerin razılıq əhatəsi təsdiqlənməyib",
            (record.record_id,), record.dialogue_id,
        ))
    if record.rights_status != "verified":
        blockers.append(DialogueValidationIssue(
            "rights_not_verified", "Müəlliflik və razılıq hüquqları təsdiqlənməyib",
            (record.record_id,), record.dialogue_id,
        ))
    if record.redaction_status != "passed":
        blockers.append(DialogueValidationIssue(
            "redaction_not_passed", "Şəxsi məlumatların redaktəsi təsdiqlənməyib",
            (record.record_id,), record.dialogue_id,
        ))
    if record.pedagogical_review_status != "approved":
        blockers.append(DialogueValidationIssue(
            "pedagogical_review_not_approved", "Pedaqoji yoxlama təsdiqlənməyib",
            (record.record_id,), record.dialogue_id,
        ))
    if record.withdrawal_status != "active":
        blockers.append(DialogueValidationIssue(
            "consent_not_active", "Razılıq aktiv deyil və ya müddəti bitib",
            (record.record_id,), record.dialogue_id,
        ))
    if record.split != "train":
        blockers.append(DialogueValidationIssue(
            "not_training_split", "validation/test qeydi gradient təliminə daxil edilə bilməz",
            (record.record_id,), record.dialogue_id,
        ))
    return blockers


def _has_aware_timestamp(value: str | None) -> bool:
    if value is None:
        return False
    from datetime import datetime

    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return False
    return parsed.tzinfo is not None and parsed.utcoffset() is not None


def validate_human_dialogue_record(
    record: HumanDialogueRecord,
) -> DialogueValidationReport:
    errors: list[DialogueValidationIssue] = []
    try:
        parse_human_dialogue_record(asdict(record))
    except (DialogueJSONLError, TypeError, ValueError) as exc:
        return DialogueValidationReport(
            records_checked=1,
            dialogues_checked=1,
            errors=(DialogueValidationIssue(
                "invalid_record_shape", str(exc), (getattr(record, "record_id", ""),),
                getattr(record, "dialogue_id", None),
            ),),
            training_blockers=(),
        )
    blockers = _training_blockers(record)
    audit_requirements = (
        ("consent_status", "verified", record.consent_verified_by, record.consent_verified_at),
        ("rights_status", "verified", record.rights_reviewed_by, record.rights_reviewed_at),
        ("redaction_status", "passed", record.redaction_reviewed_by, record.redaction_reviewed_at),
        ("pedagogical_review_status", "approved", record.pedagogical_reviewed_by, record.pedagogical_reviewed_at),
    )
    for status_field, required_status, reviewer, reviewed_at in audit_requirements:
        if getattr(record, status_field) == required_status and (
            not reviewer or not _has_aware_timestamp(reviewed_at)
        ):
            errors.append(DialogueValidationIssue(
                "incomplete_review_audit",
                f"{status_field} təsdiqi reviewer və saat qurşaqlı reviewed_at daşımalıdır",
                (record.record_id,), record.dialogue_id,
            ))
    if not record.text.strip():
        errors.append(DialogueValidationIssue(
            "empty_text", "Dialoq mətni boş ola bilməz", (record.record_id,), record.dialogue_id
        ))
    if len(record.text) > 8000:
        errors.append(DialogueValidationIssue(
            "text_too_long", "Dialoq növbəsi 8000 simvoldan uzun ola bilməz",
            (record.record_id,), record.dialogue_id,
        ))
    if _EMAIL_RE.search(record.text) or _AZ_PHONE_RE.search(record.text):
        errors.append(DialogueValidationIssue(
            "possible_personal_contact_data",
            "Mətndə e-poçt və ya Azərbaycan telefon nömrəsi nümunəsi var",
            (record.record_id,), record.dialogue_id,
        ))
    expected_hash = sha256(record.text.encode("utf-8")).hexdigest()
    if record.content_hash != expected_hash:
        errors.append(DialogueValidationIssue(
            "content_hash_mismatch", "content_hash saxlanılan mətnlə uyğun gəlmir",
            (record.record_id,), record.dialogue_id,
        ))
    if record.rights_status == "rejected":
        blockers.append(DialogueValidationIssue(
            "rights_rejected", "Hüquqları rədd edilmiş qeyd təlimə daxil edilə bilməz",
            (record.record_id,), record.dialogue_id,
        ))
    return DialogueValidationReport(
        records_checked=1,
        dialogues_checked=1,
        errors=tuple(errors),
        training_blockers=tuple(blockers),
    )


def validate_human_dialogue_records(
    records: Iterable[HumanDialogueRecord],
) -> DialogueValidationReport:
    """Validate turns and dialogue-level integrity before any corpus export."""
    materialized = list(records)
    errors: list[DialogueValidationIssue] = []
    blockers: list[DialogueValidationIssue] = []
    by_dialogue: dict[str, list[HumanDialogueRecord]] = {}
    seen_record_ids: dict[str, list[str]] = {}

    for record in materialized:
        report = validate_human_dialogue_record(record)
        errors.extend(report.errors)
        blockers.extend(report.training_blockers)
        by_dialogue.setdefault(record.dialogue_id, []).append(record)
        seen_record_ids.setdefault(record.record_id, []).append(record.record_id)

    for record_id, duplicate_ids in seen_record_ids.items():
        if len(duplicate_ids) > 1:
            errors.append(DialogueValidationIssue(
                "duplicate_record_id", f"record_id təkrarlanır: {record_id}",
                tuple(duplicate_ids),
            ))

    for dialogue_id, turns in by_dialogue.items():
        record_ids = tuple(sorted(turn.record_id for turn in turns))
        student_refs = {turn.speaker_ref for turn in turns if turn.speaker_role == "student"}
        teacher_refs = {turn.speaker_ref for turn in turns if turn.speaker_role == "teacher"}
        if len(student_refs) != 1 or len(teacher_refs) != 1:
            errors.append(DialogueValidationIssue(
                "dialogue_must_have_one_student_and_one_teacher",
                "Hər dialoq v0.1-də bir şagird və bir müəllim spikeri daşımalıdır",
                record_ids, dialogue_id,
            ))
        if student_refs & teacher_refs:
            errors.append(DialogueValidationIssue(
                "speaker_identity_collision", "Şagird və müəllim üçün eyni speaker_ref istifadə edilə bilməz",
                record_ids, dialogue_id,
            ))
        for turn in turns:
            allowed_turn_types = (
                {"student_question", "student_attempt", "student_revision", "other"}
                if turn.speaker_role == "student"
                else {"teacher_hint", "teacher_explanation", "teacher_correction", "teacher_feedback", "other"}
            )
            if turn.turn_type not in allowed_turn_types:
                errors.append(DialogueValidationIssue(
                    "speaker_turn_type_mismatch", "turn_type spikerin roluna uyğun deyil",
                    (turn.record_id,), dialogue_id,
                ))
        indices = [turn.turn_index for turn in turns]
        if len(indices) != len(set(indices)):
            errors.append(DialogueValidationIssue(
                "duplicate_turn_index", "Dialoq daxilində turn_index təkrarlana bilməz",
                record_ids, dialogue_id,
            ))
        elif sorted(indices) != list(range(len(indices))):
            errors.append(DialogueValidationIssue(
                "turn_index_not_contiguous", "turn_index sıfırdan başlayaraq ardıcıl olmalıdır",
                record_ids, dialogue_id,
            ))

        consistent_fields = (
            "source_kind", "subject_code", "grade_band", "consent_ref_student",
            "consent_ref_teacher", "school_authorization_ref", "student_rights_ref",
            "teacher_rights_ref", "consent_scope_version", "consent_status",
        "redaction_status", "pedagogical_review_status", "rights_status",
        "withdrawal_status", "split", "provenance_ref", "language",
        "topic_code", "learning_outcome_code",
        )
        for field_name in consistent_fields:
            if len({getattr(turn, field_name) for turn in turns}) != 1:
                errors.append(DialogueValidationIssue(
                    "dialogue_metadata_mismatch",
                    f"Dialoq növbələrində {field_name} eyni olmalıdır",
                    record_ids, dialogue_id,
                ))
        if not any(turn.speaker_role == "student" for turn in turns):
            errors.append(DialogueValidationIssue(
                "missing_student_turn", "Dialoqda şagird növbəsi yoxdur",
                record_ids, dialogue_id,
            ))
        if not any(turn.speaker_role == "teacher" for turn in turns):
            errors.append(DialogueValidationIssue(
                "missing_teacher_turn", "Dialoqda müəllim növbəsi yoxdur",
                record_ids, dialogue_id,
            ))

    if not materialized:
        errors.append(DialogueValidationIssue(
            "empty_dialogue_corpus", "Dialoq korpusu boşdur"
        ))

    errors.sort(key=lambda issue: (issue.code, issue.dialogue_id or "", issue.record_ids))
    blockers.sort(key=lambda issue: (issue.code, issue.dialogue_id or "", issue.record_ids))
    return DialogueValidationReport(
        records_checked=len(materialized),
        dialogues_checked=len(by_dialogue),
        errors=tuple(errors),
        training_blockers=tuple(blockers),
        dialogue_integrity_checked=True,
    )


def _object_without_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"təkrarlanan JSON açarı: {key}")
        result[key] = value
    return result


def _reject_non_finite(value: str) -> None:
    raise ValueError(f"JSON-da qeyri-sonlu rəqəm qadağandır: {value}")


def iter_human_dialogue_jsonl(
    stream: BinaryIO,
    *,
    max_line_bytes: int = 65_536,
) -> Iterator[HumanDialogueRecord]:
    """Stream strict UTF-8 JSONL dialogue rows; no corpus export is performed."""
    if isinstance(max_line_bytes, bool) or not isinstance(max_line_bytes, int) or max_line_bytes <= 0:
        raise ValueError("max_line_bytes müsbət tam ədəd olmalıdır")
    line_number = 0
    while True:
        raw_line = stream.readline(max_line_bytes + 1)
        if not raw_line:
            break
        line_number += 1
        if len(raw_line) > max_line_bytes:
            raise DialogueJSONLError(
                f"sətir {line_number}: ölçü limiti keçildi ({max_line_bytes} bayt)"
            )
        try:
            line = raw_line.decode("utf-8", errors="strict")
        except UnicodeDecodeError as exc:
            raise DialogueJSONLError(f"sətir {line_number}: UTF-8 kodlaşdırması yanlışdır") from exc
        if not line.strip():
            continue
        try:
            payload = json.loads(
                line,
                object_pairs_hook=_object_without_duplicate_keys,
                parse_constant=_reject_non_finite,
            )
        except (json.JSONDecodeError, ValueError, RecursionError) as exc:
            raise DialogueJSONLError(f"sətir {line_number}: etibarsız JSON: {exc}") from exc
        try:
            record = parse_human_dialogue_record(payload)
            report = validate_human_dialogue_record(record)
            if report.errors:
                raise DialogueJSONLError(
                    "; ".join(issue.message for issue in report.errors)
                )
            yield record
        except DialogueJSONLError as exc:
            raise DialogueJSONLError(f"sətir {line_number}: {exc}") from exc
