"""Verified-only corpus export with a hash-linked audit manifest."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import tempfile
from typing import Any, Iterable

from app.services.rahat_ai.corpus.jsonl import read_jsonl
from app.services.rahat_ai.corpus.schema import (
    CORPUS_SCHEMA_VERSION,
    NORMALIZATION_CONTRACT_VERSION,
    CorpusRecord,
    ReviewStatus,
    OriginType,
    SourceRightsStatus,
)
from app.services.rahat_ai.corpus.validation import validate_records


MANIFEST_VERSION = "1.1"


class CorpusExportError(ValueError):
    """A verified-only corpus export could not be safely completed."""


@dataclass(frozen=True, slots=True)
class AuditManifest:
    manifest_version: str
    corpus_schema_version: str
    normalization_contract_version: str
    dataset_sha256: str
    record_count: int
    created_at: str
    created_by: str
    license_refs: tuple[str, ...]
    source_ids: tuple[str, ...]
    exported_count: int
    blocked_hold_count: int
    blocked_excluded_count: int

    def to_dict(self) -> dict[str, Any]:
        return {
            "manifest_version": self.manifest_version,
            "corpus_schema_version": self.corpus_schema_version,
            "normalization_contract_version": self.normalization_contract_version,
            "dataset_sha256": self.dataset_sha256,
            "record_count": self.record_count,
            "created_at": self.created_at,
            "created_by": self.created_by,
            "license_refs": list(self.license_refs),
            "source_ids": list(self.source_ids),
            "exported_count": self.exported_count,
            "blocked_hold_count": self.blocked_hold_count,
            "blocked_excluded_count": self.blocked_excluded_count,
        }


def manifest_path_for(dataset_path: str | Path) -> Path:
    path = Path(dataset_path)
    return path.with_suffix(path.suffix + ".manifest.json")


def _license_ref(record: CorpusRecord) -> str:
    if record.license.version is None:
        return record.license.spdx_id
    return f"{record.license.spdx_id}@{record.license.version}"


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
        "license": {
            "spdx_id": record.license.spdx_id,
            "version": record.license.version,
        },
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
        "origin_type": record.origin_type.value,
        "curriculum_ref": dict(record.curriculum_ref) if record.curriculum_ref is not None else None,
        "source_rights_status": record.source_rights_status.value,
        "source_url": record.source_url,
        "source_hash": record.source_hash,
        "license_note": record.license_note,
        "rights_evidence_ref": record.rights_evidence_ref,
        "authorship_note": record.authorship_note,
        "reviewed_by": record.reviewed_by,
        "reviewed_at": record.reviewed_at,
    }


def _record_line(record: CorpusRecord) -> bytes:
    try:
        encoded = json.dumps(
            _record_payload(record),
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        ).encode("utf-8")
    except (TypeError, ValueError) as exc:
        raise CorpusExportError(
            f"{record.record_id}: qeyd JSONL kimi kodlaşdırıla bilmir: {exc}"
        ) from exc
    return encoded + b"\n"


def _aware_timestamp(value: str) -> bool:
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return False
    return parsed.tzinfo is not None and parsed.utcoffset() is not None


def _hash_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _has_rights_evidence(record: CorpusRecord) -> bool:
    """Check evidence metadata completeness; this is not a legal determination."""
    if not record.license_note or not record.reviewed_by or not _aware_timestamp(record.reviewed_at or ""):
        return False
    if record.origin_type is OriginType.ORIGINAL_AUTHORED:
        return bool(record.authorship_note)
    return bool(record.rights_evidence_ref and (record.source_url or record.source_hash))


def export_verified_jsonl(
    records: Iterable[CorpusRecord],
    dataset_path: str | Path,
    *,
    auditor: str,
    created_at: str | None = None,
    strict_mode: bool = False,
) -> AuditManifest:
    """Write only verified, fully audited, globally valid records.

    Data and manifest are staged in the destination directory. The staging
    dataset is re-read and validated before either final file is published.
    Existing outputs are never overwritten.
    """
    destination = Path(dataset_path)
    manifest_path = manifest_path_for(destination)
    if not isinstance(auditor, str) or not auditor.strip():
        raise CorpusExportError("auditor boş olmayan mətn olmalıdır")
    timestamp = created_at or datetime.now(timezone.utc).isoformat()
    if not _aware_timestamp(timestamp):
        raise CorpusExportError("created_at saat qurşaqlı ISO-8601 olmalıdır")
    if destination.exists() or manifest_path.exists():
        raise CorpusExportError("çıxış faylı və ya manifest artıq mövcuddur")

    destination.parent.mkdir(parents=True, exist_ok=True)
    staged_dataset: Path | None = None
    staged_manifest: Path | None = None
    dataset_published = False

    try:
        with tempfile.NamedTemporaryFile(
            mode="wb",
            prefix=f".{destination.name}.",
            suffix=".tmp",
            dir=destination.parent,
            delete=False,
        ) as staged:
            staged_dataset = Path(staged.name)
            digest = hashlib.sha256()
            record_count = 0
            blocked_hold_count = 0
            blocked_excluded_count = 0
            license_refs: set[str] = set()
            source_ids: set[str] = set()

            for record in records:
                if record.source_rights_status is SourceRightsStatus.HOLD:
                    blocked_hold_count += 1
                    if strict_mode:
                        raise CorpusExportError(f"{record.record_id}: source_rights_status=hold")
                    continue
                if record.source_rights_status is SourceRightsStatus.EXCLUDED:
                    blocked_excluded_count += 1
                    if strict_mode:
                        raise CorpusExportError(f"{record.record_id}: source_rights_status=excluded")
                    continue
                if record.review.status is not ReviewStatus.VERIFIED:
                    raise CorpusExportError(
                        f"{record.record_id}: yalnız verified qeydlər ixrac edilə bilər"
                    )
                if not _has_rights_evidence(record):
                    raise CorpusExportError(
                        f"{record.record_id}: verified hüquq statusu üçün sübut sahələri natamamdır"
                    )
                line = _record_line(record)
                staged.write(line)
                digest.update(line)
                record_count += 1
                license_refs.add(_license_ref(record))
                source_ids.add(record.source_id)

            staged.flush()
            os.fsync(staged.fileno())

        if record_count == 0:
            raise CorpusExportError("boş korpus ixrac edilə bilməz")

        report = validate_records(read_jsonl(staged_dataset))
        if not report.is_valid:
            codes = ", ".join(sorted({issue.code for issue in report.issues}))
            raise CorpusExportError(f"korpus validasiyadan keçmədi: {codes}")

        manifest = AuditManifest(
            manifest_version=MANIFEST_VERSION,
            corpus_schema_version=CORPUS_SCHEMA_VERSION,
            normalization_contract_version=NORMALIZATION_CONTRACT_VERSION,
            dataset_sha256=digest.hexdigest(),
            record_count=record_count,
            created_at=timestamp,
            created_by=auditor.strip(),
            license_refs=tuple(sorted(license_refs)),
            source_ids=tuple(sorted(source_ids)),
            exported_count=record_count,
            blocked_hold_count=blocked_hold_count,
            blocked_excluded_count=blocked_excluded_count,
        )
        manifest_bytes = (
            json.dumps(manifest.to_dict(), ensure_ascii=False, sort_keys=True, indent=2)
            + "\n"
        ).encode("utf-8")

        with tempfile.NamedTemporaryFile(
            mode="wb",
            prefix=f".{manifest_path.name}.",
            suffix=".tmp",
            dir=destination.parent,
            delete=False,
        ) as staged:
            staged_manifest = Path(staged.name)
            staged.write(manifest_bytes)
            staged.flush()
            os.fsync(staged.fileno())

        os.replace(staged_dataset, destination)
        staged_dataset = None
        dataset_published = True
        os.replace(staged_manifest, manifest_path)
        staged_manifest = None
        return manifest
    except Exception:
        if dataset_published and not manifest_path.exists():
            destination.unlink(missing_ok=True)
        raise
    finally:
        if staged_dataset is not None:
            staged_dataset.unlink(missing_ok=True)
        if staged_manifest is not None:
            staged_manifest.unlink(missing_ok=True)


def verify_export(
    dataset_path: str | Path,
    manifest_path: str | Path | None = None,
) -> AuditManifest:
    """Verify dataset hash, record count, provenance summary, and corpus rules."""
    dataset = Path(dataset_path)
    manifest_file = Path(manifest_path) if manifest_path is not None else manifest_path_for(dataset)
    try:
        raw = json.loads(manifest_file.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise CorpusExportError(f"manifest oxuna bilmədi: {exc}") from exc
    if not isinstance(raw, dict):
        raise CorpusExportError("manifest JSON obyekti olmalıdır")

    required = {
        "manifest_version", "corpus_schema_version",
        "normalization_contract_version", "dataset_sha256", "record_count",
        "created_at", "created_by", "license_refs", "source_ids",
        "exported_count", "blocked_hold_count", "blocked_excluded_count",
    }
    if set(raw) != required:
        raise CorpusExportError("manifest sahələri müqaviləyə uyğun deyil")
    if raw["manifest_version"] != MANIFEST_VERSION:
        raise CorpusExportError("manifest versiyası dəstəklənmir")
    if raw["corpus_schema_version"] != CORPUS_SCHEMA_VERSION:
        raise CorpusExportError("korpus sxem versiyası uyğun deyil")
    if raw["normalization_contract_version"] != NORMALIZATION_CONTRACT_VERSION:
        raise CorpusExportError("normallaşdırma versiyası uyğun deyil")
    if not isinstance(raw["record_count"], int) or isinstance(raw["record_count"], bool) or raw["record_count"] <= 0:
        raise CorpusExportError("manifest record_count müsbət tam ədəd olmalıdır")
    if not isinstance(raw["created_by"], str) or not raw["created_by"].strip():
        raise CorpusExportError("manifest auditor sahəsi yanlışdır")
    if not isinstance(raw["created_at"], str) or not _aware_timestamp(raw["created_at"]):
        raise CorpusExportError("manifest tarixi saat qurşaqlı ISO-8601 olmalıdır")
    if not isinstance(raw["license_refs"], list) or not all(isinstance(x, str) for x in raw["license_refs"]):
        raise CorpusExportError("manifest license_refs sahəsi yanlışdır")
    if not isinstance(raw["source_ids"], list) or not all(isinstance(x, str) for x in raw["source_ids"]):
        raise CorpusExportError("manifest source_ids sahəsi yanlışdır")
    for counter in ("exported_count", "blocked_hold_count", "blocked_excluded_count"):
        if not isinstance(raw[counter], int) or isinstance(raw[counter], bool) or raw[counter] < 0:
            raise CorpusExportError(f"manifest {counter} sahəsi yanlışdır")
    if raw["exported_count"] != raw["record_count"]:
        raise CorpusExportError("manifest exported_count record_count ilə uyğun gəlmir")

    actual_hash = _hash_file(dataset)
    if actual_hash != raw["dataset_sha256"]:
        raise CorpusExportError("dataset SHA-256 manifest ilə uyğun gəlmir")

    summary: dict[str, Any] = {"count": 0, "licenses": set(), "sources": set()}

    def audited_records():
        for record in read_jsonl(dataset):
            if record.review.status is not ReviewStatus.VERIFIED:
                raise CorpusExportError(
                    f"{record.record_id}: ixracda verified olmayan qeyd tapıldı"
                )
            if record.source_rights_status is not SourceRightsStatus.VERIFIED or not _has_rights_evidence(record):
                raise CorpusExportError(
                    f"{record.record_id}: ixracda hüquq statusu/sübutu uyğun deyil"
                )
            summary["count"] += 1
            summary["licenses"].add(_license_ref(record))
            summary["sources"].add(record.source_id)
            yield record

    report = validate_records(audited_records())
    if not report.is_valid:
        codes = ", ".join(sorted({issue.code for issue in report.issues}))
        raise CorpusExportError(f"ixrac validasiyadan keçmədi: {codes}")
    if summary["count"] != raw["record_count"]:
        raise CorpusExportError("dataset record_count manifest ilə uyğun gəlmir")
    if tuple(sorted(summary["licenses"])) != tuple(raw["license_refs"]):
        raise CorpusExportError("dataset lisenziyaları manifest ilə uyğun gəlmir")
    if tuple(sorted(summary["sources"])) != tuple(raw["source_ids"]):
        raise CorpusExportError("dataset source_id siyahısı manifest ilə uyğun gəlmir")

    return AuditManifest(
        manifest_version=raw["manifest_version"],
        corpus_schema_version=raw["corpus_schema_version"],
        normalization_contract_version=raw["normalization_contract_version"],
        dataset_sha256=raw["dataset_sha256"],
        record_count=raw["record_count"],
        created_at=raw["created_at"],
        created_by=raw["created_by"],
        license_refs=tuple(raw["license_refs"]),
        source_ids=tuple(raw["source_ids"]),
        exported_count=raw["exported_count"],
        blocked_hold_count=raw["blocked_hold_count"],
        blocked_excluded_count=raw["blocked_excluded_count"],
    )
