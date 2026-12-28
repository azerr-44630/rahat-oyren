"""Strict, bounded JSONL ingestion for the Rahat AI corpus contract."""
from __future__ import annotations

import json
import math
from datetime import datetime
from pathlib import Path
from typing import BinaryIO, Iterator, Any

from app.services.rahat_ai.corpus.schema import (
    CorpusRecord,
    LicenseRef,
    ReviewAudit,
    ReviewStatus,
    SourceType,
    OriginType,
    SourceRightsStatus,
)


class CorpusJSONLError(ValueError):
    """A JSONL row violates the corpus ingestion contract."""


_RECORD_KEYS = {
    "record_id", "prompt", "target", "source_id", "topic_id", "lesson_id",
    "group_id", "split", "source_type", "license", "review", "language",
    "context", "metadata", "origin_type", "curriculum_ref", "source_rights_status",
    "source_url", "source_hash", "license_note", "rights_evidence_ref",
    "authorship_note", "reviewed_by", "reviewed_at",
}
_LICENSE_KEYS = {"spdx_id", "version"}
_REVIEW_KEYS = {
    "status", "audited_by", "audited_at", "audit_method",
    "audit_reference", "notes",
}
_AUDIT_REQUIRED = ("audited_by", "audited_at", "audit_method", "audit_reference")


def _object_without_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"təkrarlanan JSON açarı: {key}")
        result[key] = value
    return result


def _reject_non_finite(value: str) -> None:
    raise ValueError(f"JSON-da qeyri-sonlu rəqəm qadağandır: {value}")


def _parse_finite_float(value: str) -> float:
    parsed = float(value)
    if not math.isfinite(parsed):
        raise ValueError(f"JSON-da qeyri-sonlu rəqəm qadağandır: {value}")
    return parsed


def _object(value: Any, field: str, line_number: int) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise CorpusJSONLError(f"sətir {line_number}: {field} JSON obyekti olmalıdır")
    return value


def _required_string(data: dict[str, Any], key: str, line_number: int) -> str:
    value = data.get(key)
    if not isinstance(value, str) or not value.strip():
        raise CorpusJSONLError(f"sətir {line_number}: {key} boş olmayan mətn olmalıdır")
    return value


def _optional_string(data: dict[str, Any], key: str, line_number: int) -> str | None:
    value = data.get(key)
    if value is None:
        return None
    if not isinstance(value, str) or not value.strip():
        raise CorpusJSONLError(f"sətir {line_number}: {key} mətn və ya null olmalıdır")
    return value


def _reject_unknown_keys(data: dict[str, Any], allowed: set[str], field: str, line_number: int) -> None:
    unknown = sorted(set(data) - allowed)
    if unknown:
        raise CorpusJSONLError(
            f"sətir {line_number}: {field} üçün naməlum sahələr: {', '.join(unknown)}"
        )


def _parse_record(data: dict[str, Any], line_number: int) -> CorpusRecord:
    _reject_unknown_keys(data, _RECORD_KEYS, "record", line_number)

    license_data = _object(data.get("license"), "license", line_number)
    _reject_unknown_keys(license_data, _LICENSE_KEYS, "license", line_number)
    spdx_id = _required_string(license_data, "spdx_id", line_number)
    version = license_data.get("version")
    if version is not None and (not isinstance(version, str) or not version.strip()):
        raise CorpusJSONLError(f"sətir {line_number}: license.version mətn və ya null olmalıdır")
    license_ref = LicenseRef(spdx_id=spdx_id, version=version)
    if not license_ref.is_allowed():
        raise CorpusJSONLError(
            f"sətir {line_number}: icazə siyahısında olmayan lisenziya cütü: "
            f"{spdx_id}/{version}"
        )

    review_data = data.get("review", {})
    review_data = _object(review_data, "review", line_number)
    _reject_unknown_keys(review_data, _REVIEW_KEYS, "review", line_number)
    try:
        review_status = ReviewStatus(review_data.get("status", ReviewStatus.PENDING_REVIEW.value))
    except ValueError as exc:
        raise CorpusJSONLError(f"sətir {line_number}: review.status tanınmır") from exc

    audit_values = {
        key: _optional_string(review_data, key, line_number)
        for key in _AUDIT_REQUIRED
    }
    notes = _optional_string(review_data, "notes", line_number)
    if review_status in (ReviewStatus.VERIFIED, ReviewStatus.REJECTED):
        missing = [key for key, value in audit_values.items() if value is None]
        if missing:
            raise CorpusJSONLError(
                f"sətir {line_number}: {review_status.value} üçün audit sahələri tələb olunur: "
                f"{', '.join(missing)}"
            )
        try:
            audited_at = datetime.fromisoformat(audit_values["audited_at"].replace("Z", "+00:00"))
        except ValueError as exc:
            raise CorpusJSONLError(f"sətir {line_number}: audited_at ISO-8601 olmalıdır") from exc
        if audited_at.tzinfo is None or audited_at.utcoffset() is None:
            raise CorpusJSONLError(f"sətir {line_number}: audited_at saat qurşağı daşımalıdır")

    review = ReviewAudit(
        status=review_status,
        audited_by=audit_values["audited_by"],
        audited_at=audit_values["audited_at"],
        audit_method=audit_values["audit_method"],
        audit_reference=audit_values["audit_reference"],
        notes=notes,
    )

    try:
        source_type = SourceType(_required_string(data, "source_type", line_number))
    except ValueError as exc:
        raise CorpusJSONLError(f"sətir {line_number}: source_type tanınmır") from exc

    context = _optional_string(data, "context", line_number)
    language = data.get("language", "az")
    if not isinstance(language, str) or not language.strip():
        raise CorpusJSONLError(f"sətir {line_number}: language boş olmayan mətn olmalıdır")
    metadata = data.get("metadata", {})
    if not isinstance(metadata, dict):
        raise CorpusJSONLError(f"sətir {line_number}: metadata JSON obyekti olmalıdır")

    try:
        origin_type = OriginType(data.get("origin_type", OriginType.EXTERNAL_UNVERIFIED.value))
        source_rights_status = SourceRightsStatus(
            data.get("source_rights_status", SourceRightsStatus.HOLD.value)
        )
    except ValueError as exc:
        raise CorpusJSONLError(f"sətir {line_number}: hüquq mənşəyi/status dəyəri tanınmır") from exc

    curriculum_ref = data.get("curriculum_ref")
    if curriculum_ref is not None and not isinstance(curriculum_ref, dict):
        raise CorpusJSONLError(f"sətir {line_number}: curriculum_ref JSON obyekti və ya null olmalıdır")
    provenance = {
        key: _optional_string(data, key, line_number)
        for key in (
            "source_url", "source_hash", "license_note", "rights_evidence_ref",
            "authorship_note", "reviewed_by", "reviewed_at",
        )
    }
    if provenance["reviewed_at"] is not None:
        try:
            reviewed_at = datetime.fromisoformat(provenance["reviewed_at"].replace("Z", "+00:00"))
        except ValueError as exc:
            raise CorpusJSONLError(f"sətir {line_number}: reviewed_at ISO-8601 olmalıdır") from exc
        if reviewed_at.tzinfo is None or reviewed_at.utcoffset() is None:
            raise CorpusJSONLError(f"sətir {line_number}: reviewed_at saat qurşağı daşımalıdır")

    return CorpusRecord(
        record_id=_required_string(data, "record_id", line_number),
        prompt=_required_string(data, "prompt", line_number),
        target=_required_string(data, "target", line_number),
        source_id=_required_string(data, "source_id", line_number),
        topic_id=_required_string(data, "topic_id", line_number),
        lesson_id=_required_string(data, "lesson_id", line_number),
        group_id=_required_string(data, "group_id", line_number),
        split=_required_string(data, "split", line_number),
        source_type=source_type,
        license=license_ref,
        review=review,
        language=language,
        context=context,
        metadata=metadata,
        origin_type=origin_type,
        curriculum_ref=curriculum_ref,
        source_rights_status=source_rights_status,
        source_url=provenance["source_url"],
        source_hash=provenance["source_hash"],
        license_note=provenance["license_note"],
        rights_evidence_ref=provenance["rights_evidence_ref"],
        authorship_note=provenance["authorship_note"],
        reviewed_by=provenance["reviewed_by"],
        reviewed_at=provenance["reviewed_at"],
    )


def iter_jsonl(stream: BinaryIO, *, max_line_bytes: int = 1_048_576) -> Iterator[CorpusRecord]:
    """Yield validated records from a binary stream with a per-line size cap.

    Duplicate object keys, non-standard NaN/Infinity values, invalid UTF-8,
    unknown fields, and malformed records are rejected with line numbers.
    Blank lines are ignored. The caller retains ownership of the stream.
    """
    if isinstance(max_line_bytes, bool) or not isinstance(max_line_bytes, int) or max_line_bytes <= 0:
        raise ValueError("max_line_bytes müsbət tam ədəd olmalıdır")

    line_number = 0
    while True:
        raw_line = stream.readline(max_line_bytes + 1)
        if not raw_line:
            break
        line_number += 1
        if len(raw_line) > max_line_bytes:
            raise CorpusJSONLError(
                f"sətir {line_number}: ölçü limiti keçildi ({max_line_bytes} bayt)"
            )
        try:
            line = raw_line.decode("utf-8", errors="strict")
        except UnicodeDecodeError as exc:
            raise CorpusJSONLError(f"sətir {line_number}: UTF-8 kodlaşdırması yanlışdır") from exc
        if not line.strip():
            continue
        try:
            payload = json.loads(
                line,
                object_pairs_hook=_object_without_duplicate_keys,
                parse_constant=_reject_non_finite,
                parse_float=_parse_finite_float,
            )
        except (json.JSONDecodeError, ValueError, RecursionError) as exc:
            raise CorpusJSONLError(f"sətir {line_number}: etibarsız JSON: {exc}") from exc
        if not isinstance(payload, dict):
            raise CorpusJSONLError(f"sətir {line_number}: kök JSON obyekti olmalıdır")
        yield _parse_record(payload, line_number)


def read_jsonl(path: str | Path, *, max_line_bytes: int = 1_048_576) -> Iterator[CorpusRecord]:
    """Stream records from a UTF-8 JSONL file; does not load the file into memory."""
    with Path(path).open("rb") as stream:
        yield from iter_jsonl(stream, max_line_bytes=max_line_bytes)
