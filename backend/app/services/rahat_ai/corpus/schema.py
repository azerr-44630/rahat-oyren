from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any, Mapping

CORPUS_SCHEMA_VERSION = '1.0'
NORMALIZATION_CONTRACT_VERSION = '1'
ALLOWED_SPLITS = ('train', 'validation', 'test')

class ReviewStatus(StrEnum):
    PENDING_REVIEW = 'pending_review'
    VERIFIED = 'verified'
    REJECTED = 'rejected'

class SourceType(StrEnum):
    HUMAN = 'human'
    TEACHER_LLM = 'teacher_llm'
    IMPORTED = 'imported'

class OriginType(StrEnum):
    ORIGINAL_AUTHORED = 'original_authored'
    DERIVED_VERIFIED = 'derived_verified'
    EXTERNAL_UNVERIFIED = 'external_unverified'

class SourceRightsStatus(StrEnum):
    VERIFIED = 'verified'
    HOLD = 'hold'
    EXCLUDED = 'excluded'

LICENSE_VERSIONS: Mapping[str, frozenset[str | None]] = {
    'CC0-1.0': frozenset({'1.0'}),
    'CC-BY-4.0': frozenset({'4.0'}),
    'CC-BY-SA-4.0': frozenset({'4.0'}),
    'MIT': frozenset({None}),
    'Apache-2.0': frozenset({'2.0'}),
}

@dataclass(frozen=True, slots=True)
class LicenseRef:
    spdx_id: str
    version: str | None = None
    def is_allowed(self) -> bool:
        versions = LICENSE_VERSIONS.get(self.spdx_id)
        return versions is not None and self.version in versions

@dataclass(frozen=True, slots=True)
class ReviewAudit:
    status: ReviewStatus = ReviewStatus.PENDING_REVIEW
    audited_by: str | None = None
    audited_at: str | None = None
    audit_method: str | None = None
    audit_reference: str | None = None
    notes: str | None = None

@dataclass(frozen=True, slots=True)
class CorpusRecord:
    record_id: str
    prompt: str
    target: str
    source_id: str
    topic_id: str
    lesson_id: str
    group_id: str
    split: str
    source_type: SourceType
    license: LicenseRef
    review: ReviewAudit = field(default_factory=ReviewAudit)
    language: str = 'az'
    context: str | None = None
    metadata: Mapping[str, Any] = field(default_factory=dict)
    # Fail-closed defaults keep legacy records ingestible but out of export.
    origin_type: OriginType = OriginType.EXTERNAL_UNVERIFIED
    curriculum_ref: Mapping[str, Any] | None = None
    source_rights_status: SourceRightsStatus = SourceRightsStatus.HOLD
    source_url: str | None = None
    source_hash: str | None = None
    license_note: str | None = None
    rights_evidence_ref: str | None = None
    authorship_note: str | None = None
    reviewed_by: str | None = None
    reviewed_at: str | None = None

@dataclass(frozen=True, slots=True)
class TokenizerOptions:
    tokenizer_name: str | None = None
    tokenizer_version: str | None = None
    max_tokens: int | None = None

def teacher_self_confidence(metadata: Mapping[str, Any]) -> float | None:
    value = metadata.get('teacher_self_confidence')
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError('metadata.teacher_self_confidence rəqəm olmalıdır')
    confidence = float(value)
    if not 0.0 <= confidence <= 1.0:
        raise ValueError('metadata.teacher_self_confidence 0–1 aralığında olmalıdır')
    return confidence
