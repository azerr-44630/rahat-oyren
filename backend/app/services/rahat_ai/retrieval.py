"""BM25 retrieval restricted to hash-verified, verified-only corpus exports."""
from __future__ import annotations

from collections import Counter
from collections.abc import Mapping
from dataclasses import dataclass
from functools import lru_cache
import math
from pathlib import Path
import re
from typing import Iterable

from app.services.rahat_ai.corpus import (
    manifest_path_for,
    normalized_text,
    read_jsonl,
    verify_export,
)


_TOKEN_RE = re.compile(r"[^\w]+", flags=re.UNICODE)
_AZ_INFLECTION_SUFFIXES = (
    "ları", "ləri", "ların", "lərin", "lardan", "lərdən",
    "lar", "lər", "dan", "dən",
    "nın", "nin", "nun", "nün", "nı", "ni", "nu", "nü",
)


def _tokens(text: str, *, language: str | None = None) -> list[str]:
    normalized = normalized_text(text)
    if language == "az":
        # Azerbaijani distinguishes İ/i from I/ı; apply locale-aware casing
        # before casefold so İ does not split into a one-letter token + suffix.
        normalized = normalized.translate(str.maketrans({"İ": "i", "I": "ı"}))
    normalized = normalized.casefold().replace("\u0307", "")
    tokens = [
        token for token in _TOKEN_RE.split(normalized)
        if token and (len(token) > 1 or token.isdigit() or token in {"x", "y", "a", "b", "c"})
    ]
    if language == "az":
        # Preserve the surface form and add a conservative stem for common
        # Azerbaijani object/genitive endings (e.g. vurmanı -> vurma).
        expanded = list(tokens)
        for token in tokens:
            for suffix in _AZ_INFLECTION_SUFFIXES:
                stem = token[:-len(suffix)]
                if token.endswith(suffix) and len(stem) >= 3:
                    expanded.append(stem)
                    break
        tokens = expanded
    return tokens


@dataclass(frozen=True, slots=True)
class RetrievedEvidence:
    record_id: str
    source_id: str
    topic_id: str
    lesson_id: str
    group_id: str
    license_id: str
    license_version: str | None
    review_audit_reference: str | None
    reviewed_by: str | None
    reviewed_at: str | None
    prompt: str
    target: str
    context: str | None
    retrieval_score: float
    source_reference: str | None = None
    grade_level: int | None = None
    subject_code: str | None = None
    language: str | None = None
    curriculum_standard_code: str | None = None
    curriculum_source_reference: str | None = None


class VerifiedRAGIndex:
    """In-memory lexical index. Retrieval scores are relevance, not confidence."""

    def __init__(
        self,
        records: Iterable[object],
        dataset_sha256: str,
        *,
        allowed_splits: tuple[str, ...] = ("train",),
    ) -> None:
        if not allowed_splits or any(
            split not in {"train", "validation", "test"} for split in allowed_splits
        ):
            raise ValueError("allowed_splits yalnız train/validation/test dəyərlərini qəbul edir")
        self.dataset_sha256 = dataset_sha256
        self.indexed_splits = tuple(dict.fromkeys(allowed_splits))
        self._documents = []
        for record in records:
            if record.review.status.value != "verified":
                raise ValueError("RAG indeksi yalnız verified qeydlərdən qurula bilər")
            if record.split not in self.indexed_splits:
                continue
            text = " ".join(
                part for part in (record.context, record.prompt, record.target) if part
            )
            tokens = _tokens(text, language=record.language)
            if not tokens:
                continue
            self._documents.append({
                "record": record,
                "tokens": tokens,
                "term_frequencies": Counter(tokens),
            })
        self._document_count = len(self._documents)
        self._average_length = (
            sum(len(item["tokens"]) for item in self._documents) / self._document_count
            if self._document_count else 0.0
        )
        self._document_frequency: Counter[str] = Counter()
        for item in self._documents:
            self._document_frequency.update(set(item["tokens"]))

    @classmethod
    def from_verified_export(
        cls,
        dataset_path: str | Path,
        *,
        allowed_splits: tuple[str, ...] = ("train",),
    ) -> "VerifiedRAGIndex":
        dataset = Path(dataset_path).resolve()
        audit_manifest = manifest_path_for(dataset)
        signature = _artifact_signature((dataset, audit_manifest))
        normalized_splits = tuple(dict.fromkeys(allowed_splits))
        return _load_verified_index_cached(
            str(dataset),
            normalized_splits,
            signature,
        )

    @classmethod
    def clear_cache(cls) -> None:
        _load_verified_index_cached.cache_clear()

    def retrieve(
        self,
        query: str,
        *,
        topic_id: str | None = None,
        grade_level: int | None = None,
        subject_code: str | None = None,
        language: str | None = None,
        top_k: int = 3,
    ) -> list[RetrievedEvidence]:
        if isinstance(top_k, bool) or not isinstance(top_k, int) or not 1 <= top_k <= 20:
            raise ValueError("top_k 1–20 aralığında tam ədəd olmalıdır")
        requested_topic = (
            normalized_text(topic_id).casefold()
            if topic_id is not None
            else None
        )
        if topic_id is not None and not requested_topic:
            return []
        if grade_level is not None and (
            isinstance(grade_level, bool)
            or not isinstance(grade_level, int)
            or not 1 <= grade_level <= 11
        ):
            raise ValueError("grade_level 1–11 aralığında tam ədəd olmalıdır")
        if subject_code is not None and not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", subject_code):
            raise ValueError("subject_code formatı yanlışdır")
        if language is not None and language not in {"az", "ru", "en"}:
            raise ValueError("language az/ru/en olmalıdır")

        query_text = f"{topic_id or ''} {query}".strip()
        query_terms = _tokens(query_text, language=language)
        if not query_terms or not self._documents:
            return []

        k1 = 1.5
        b = 0.75
        ranked: list[tuple[float, str, object, object, object, Mapping]] = []
        for item in self._documents:
            record = item["record"]
            if requested_topic is not None:
                record_topic = normalized_text(record.topic_id).casefold()
                if record_topic != requested_topic:
                    continue
            curriculum_ref = (
                record.curriculum_ref
                if isinstance(record.curriculum_ref, Mapping)
                else {}
            )
            curriculum_verified = curriculum_ref.get("status") == "verified"
            record_grade = curriculum_ref.get("grade_level") if curriculum_verified else None
            record_subject = curriculum_ref.get("subject_code") if curriculum_verified else None
            if grade_level is not None and (
                not curriculum_verified
                or isinstance(record_grade, bool)
                or record_grade != grade_level
            ):
                continue
            if subject_code is not None and record_subject != subject_code:
                continue
            if language is not None and record.language != language:
                continue
            length = len(item["tokens"])
            frequencies = item["term_frequencies"]
            score = 0.0
            for term in set(query_terms):
                frequency = frequencies.get(term, 0)
                if not frequency:
                    continue
                df = self._document_frequency[term]
                inverse_frequency = math.log(
                    1 + (self._document_count - df + 0.5) / (df + 0.5)
                )
                denominator = frequency + k1 * (
                    1 - b + b * length / max(self._average_length, 1.0)
                )
                score += inverse_frequency * frequency * (k1 + 1) / denominator
            if score > 0:
                ranked.append((score, record.record_id, record, record_grade, record_subject, curriculum_ref))

        ranked.sort(key=lambda item: (-item[0], item[1]))
        results: list[RetrievedEvidence] = []
        seen_groups: set[str] = set()
        for score, _, record, record_grade, record_subject, curriculum_ref in ranked:
            if record.group_id in seen_groups:
                continue
            seen_groups.add(record.group_id)
            metadata = record.metadata if isinstance(record.metadata, dict) else {}
            source_reference = metadata.get("source_reference") or metadata.get("source_url")
            if not isinstance(source_reference, str):
                source_reference = None
            results.append(RetrievedEvidence(
                record_id=record.record_id,
                source_id=record.source_id,
                source_reference=source_reference,
                topic_id=record.topic_id,
                lesson_id=record.lesson_id,
                group_id=record.group_id,
                license_id=record.license.spdx_id,
                license_version=record.license.version,
                review_audit_reference=record.review.audit_reference,
                reviewed_by=record.review.audited_by,
                reviewed_at=record.review.audited_at,
                prompt=record.prompt,
                target=record.target,
                context=record.context,
                retrieval_score=round(score, 8),
                grade_level=record_grade if isinstance(record_grade, int) and not isinstance(record_grade, bool) else None,
                subject_code=record_subject if isinstance(record_subject, str) else None,
                language=record.language,
                curriculum_standard_code=(
                    curriculum_ref.get("standard_code")
                    if curriculum_verified and isinstance(curriculum_ref.get("standard_code"), str)
                    else None
                ),
                curriculum_source_reference=(
                    curriculum_ref.get("source_reference")
                    if curriculum_verified and isinstance(curriculum_ref.get("source_reference"), str)
                    else None
                ),
            ))
            if len(results) >= top_k:
                break
        return results



def _artifact_signature(paths: tuple[Path, ...]) -> tuple[tuple[int, int, int, int], ...]:
    signature = []
    for path in paths:
        stat = path.stat()
        signature.append((
            stat.st_size,
            stat.st_mtime_ns,
            stat.st_ctime_ns,
            getattr(stat, "st_ino", 0),
        ))
    return tuple(signature)


@lru_cache(maxsize=4)
def _load_verified_index_cached(
    dataset_path: str,
    allowed_splits: tuple[str, ...],
    signature: tuple[tuple[int, int, int, int], ...],
) -> VerifiedRAGIndex:
    # The stat signature invalidates this process-local cache after artifact changes.
    del signature
    manifest = verify_export(dataset_path)
    return VerifiedRAGIndex(
        read_jsonl(dataset_path),
        manifest.dataset_sha256,
        allowed_splits=allowed_splits,
    )
