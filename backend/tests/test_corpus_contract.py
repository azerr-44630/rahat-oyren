import json
import unicodedata
from io import BytesIO

import pytest

from app.services.rahat_ai.corpus import (
    CORPUS_SCHEMA_VERSION, LICENSE_VERSIONS, NORMALIZATION_CONTRACT_VERSION,
    CorpusJSONLError, CorpusRecord, LicenseRef, ReviewAudit, ReviewStatus,
    SourceType, TokenizerOptions, iter_jsonl, normalized_text,
    teacher_self_confidence, validate_records,
)


def test_contract_import_and_versions():
    assert CORPUS_SCHEMA_VERSION == '1.0'
    assert NORMALIZATION_CONTRACT_VERSION == '1'


def test_license_version_pairs_and_versionless_mit():
    assert LicenseRef('CC-BY-4.0', '4.0').is_allowed()
    assert LicenseRef('Apache-2.0', '2.0').is_allowed()
    assert LicenseRef('MIT').is_allowed()
    assert not LicenseRef('MIT', 'N/A').is_allowed()
    assert not LicenseRef('CC-BY-4.0', '3.0').is_allowed()
    assert 'MIT' in LICENSE_VERSIONS


def test_review_audit_contract():
    review = ReviewAudit(status=ReviewStatus.PENDING_REVIEW)
    assert review.status is ReviewStatus.PENDING_REVIEW
    assert review.audited_by is None and review.audited_at is None
    assert review.audit_method is None and review.audit_reference is None


def test_nfc_normalization_preserves_original():
    original = '  A\u0307zərbaycan   dili  '
    assert normalized_text(original) == unicodedata.normalize('NFC', 'A\u0307zərbaycan dili')
    assert original == '  A\u0307zərbaycan   dili  '


def test_apostrophe_and_quote_glyphs():
    assert normalized_text('O’Neil') == normalized_text("O'Neil")
    assert normalized_text('“mətn”') == normalized_text('"mətn"')
    assert normalized_text("şagird'in") != normalized_text('şagirdin')


def test_dash_and_math_glyphs():
    assert normalized_text('5 − 3 = 2') == normalized_text('5 - 3 = 2')
    assert normalized_text('2 × 3 ÷ 2') == '2 * 3 / 2'
    assert normalized_text('a—b') == normalized_text('a-b')


def test_unicode_whitespace_collapse():
    assert normalized_text('sürət\t\n   =\u00a0 yol / zaman') == 'sürət = yol / zaman'


def test_teacher_confidence_is_metadata_not_evidence():
    assert teacher_self_confidence({'teacher_self_confidence': 0.82}) == 0.82
    assert teacher_self_confidence({}) is None
    with pytest.raises(ValueError):
        teacher_self_confidence({'teacher_self_confidence': 1.2})
    with pytest.raises(TypeError):
        teacher_self_confidence({'teacher_self_confidence': True})


def test_tokenizer_parameters_are_optional():
    assert TokenizerOptions().max_tokens is None
    assert TokenizerOptions(max_tokens=512).max_tokens == 512


def _payload(**overrides):
    value = {
        "record_id": "r-001",
        "prompt": "2 + 2 neçədir?",
        "target": "4",
        "source_id": "source-001",
        "topic_id": "math",
        "lesson_id": "addition-01",
        "group_id": "lesson-addition-01",
        "split": "train",
        "source_type": "human",
        "license": {"spdx_id": "CC-BY-4.0", "version": "4.0"},
        "review": {"status": "pending_review"},
        "language": "az",
        "metadata": {},
    }
    value.update(overrides)
    return value


def _jsonl_bytes(payload):
    return (json.dumps(payload, ensure_ascii=False) + "\n").encode("utf-8")


def test_jsonl_reader_parses_contract_record():
    records = list(iter_jsonl(BytesIO(_jsonl_bytes(_payload()))))
    assert len(records) == 1
    assert records[0].record_id == "r-001"
    assert records[0].license == LicenseRef("CC-BY-4.0", "4.0")
    assert records[0].review.status is ReviewStatus.PENDING_REVIEW


def test_jsonl_rejects_duplicate_object_keys():
    raw = b'{"record_id":"first","record_id":"second"}\n'
    with pytest.raises(CorpusJSONLError, match="təkrarlanan JSON açarı"):
        list(iter_jsonl(BytesIO(raw)))


def test_jsonl_rejects_non_finite_numbers():
    payload = _payload(metadata={"confidence": float("nan")})
    with pytest.raises(CorpusJSONLError, match="qeyri-sonlu"):
        list(iter_jsonl(BytesIO(_jsonl_bytes(payload))))


def test_jsonl_rejects_unknown_fields():
    payload = _payload(unreviewed=True)
    with pytest.raises(CorpusJSONLError, match="naməlum sahələr"):
        list(iter_jsonl(BytesIO(_jsonl_bytes(payload))))


def test_jsonl_rejects_unapproved_license_pair():
    payload = _payload(license={"spdx_id": "MIT", "version": "N/A"})
    with pytest.raises(CorpusJSONLError, match="icazə siyahısında olmayan"):
        list(iter_jsonl(BytesIO(_jsonl_bytes(payload))))


def test_jsonl_verified_record_requires_complete_timezone_aware_audit():
    payload = _payload(review={"status": "verified", "audited_by": "reviewer"})
    with pytest.raises(CorpusJSONLError, match="audit sahələri tələb olunur"):
        list(iter_jsonl(BytesIO(_jsonl_bytes(payload))))


def test_jsonl_verified_record_accepts_complete_audit():
    payload = _payload(review={
        "status": "verified",
        "audited_by": "reviewer-1",
        "audited_at": "2026-12-27T12:00:00+04:00",
        "audit_method": "human",
        "audit_reference": "review-123",
    })
    record = list(iter_jsonl(BytesIO(_jsonl_bytes(payload))))[0]
    assert record.review.status is ReviewStatus.VERIFIED


def test_jsonl_rejects_timezone_naive_audit_timestamp():
    payload = _payload(review={
        "status": "verified",
        "audited_by": "reviewer-1",
        "audited_at": "2026-12-27T12:00:00",
        "audit_method": "human",
        "audit_reference": "review-123",
    })
    with pytest.raises(CorpusJSONLError, match="saat qurşağı"):
        list(iter_jsonl(BytesIO(_jsonl_bytes(payload))))


def test_jsonl_enforces_per_line_byte_limit_and_utf8():
    with pytest.raises(CorpusJSONLError, match="ölçü limiti"):
        list(iter_jsonl(BytesIO(_jsonl_bytes(_payload())), max_line_bytes=10))
    with pytest.raises(CorpusJSONLError, match="UTF-8"):
        list(iter_jsonl(BytesIO(b"\xff\xfe\n")))


def test_jsonl_ignores_blank_lines():
    raw = b"\n" + _jsonl_bytes(_payload())
    assert len(list(iter_jsonl(BytesIO(raw)))) == 1


def _record(record_id, group_id, split, prompt="Sual", target="Cavab"):
    return CorpusRecord(
        record_id=record_id,
        prompt=prompt,
        target=target,
        source_id="source-1",
        topic_id="math",
        lesson_id="lesson-1",
        group_id=group_id,
        split=split,
        source_type=SourceType.HUMAN,
        license=LicenseRef("CC-BY-4.0", "4.0"),
    )


def test_group_id_is_allowed_within_one_split():
    report = validate_records([
        _record("r1", "same-group", "train", "Sual 1", "Cavab 1"),
        _record("r2", "same-group", "train", "Sual 2", "Cavab 2"),
    ])
    assert report.is_valid
    assert report.records_checked == 2


def test_group_leakage_reports_all_three_split_pairs():
    report = validate_records([
        _record("r1", "leaked-group", "train", "Sual 1"),
        _record("r2", "leaked-group", "validation", "Sual 2"),
        _record("r3", "leaked-group", "test", "Sual 3"),
    ])
    leakage = [issue for issue in report.issues if issue.code == "group_split_leakage"]
    assert {issue.split_pair for issue in leakage} == {
        ("train", "validation"),
        ("test", "train"),
        ("test", "validation"),
    }
    assert not report.is_valid


def test_exact_content_duplicates_across_splits_are_detected():
    report = validate_records([
        _record("r1", "g1", "train", "O’Neil kimdir?", "Cavab"),
        _record("r2", "g2", "test", "O'Neil kimdir?", "Cavab"),
    ])
    duplicate = next(issue for issue in report.issues if issue.code == "duplicate_content")
    assert duplicate.record_ids == ("r1", "r2")
    assert duplicate.split_pair == ("test", "train")


def test_duplicate_record_ids_are_detected():
    report = validate_records([
        _record("same-id", "g1", "train", "Sual A"),
        _record("same-id", "g2", "train", "Sual B"),
    ])
    assert any(issue.code == "duplicate_record_id" for issue in report.issues)


def test_invalid_split_and_license_are_detected():
    record = _record("r1", "g1", "development")
    record = CorpusRecord(
        record_id=record.record_id, prompt=record.prompt, target=record.target,
        source_id=record.source_id, topic_id=record.topic_id, lesson_id=record.lesson_id,
        group_id=record.group_id, split=record.split, source_type=record.source_type,
        license=LicenseRef("MIT", "N/A"),
    )
    report = validate_records([record])
    assert {issue.code for issue in report.issues} >= {"invalid_split", "license_not_allowed"}



def test_jsonl_rejects_overflowing_exponent_as_non_finite():
    raw = _jsonl_bytes(_payload()).decode("utf-8").replace('"metadata": {}', '"metadata": {"x": 1e999}')
    with pytest.raises(CorpusJSONLError, match="qeyri-sonlu"):
        list(iter_jsonl(BytesIO(raw.encode("utf-8"))))


def test_exact_duplicate_content_checks_every_split_pair():
    report = validate_records([
        _record("r1", "g1", "train", "Eyni sual", "Eyni cavab"),
        _record("r2", "g2", "validation", "Eyni sual", "Eyni cavab"),
        _record("r3", "g3", "test", "Eyni sual", "Eyni cavab"),
    ])
    duplicates = [issue for issue in report.issues if issue.code == "duplicate_content"]
    assert {issue.split_pair for issue in duplicates} == {
        ("train", "validation"),
        ("test", "train"),
        ("test", "validation"),
    }
