import json
import unicodedata
from io import BytesIO

import pytest

from app.services.rahat_ai.corpus.schema import OriginType, SourceRightsStatus

from app.services.rahat_ai.corpus import (
    CORPUS_SCHEMA_VERSION, LICENSE_VERSIONS, NORMALIZATION_CONTRACT_VERSION,
    CorpusJSONLError, CorpusRecord, LicenseRef, ReviewAudit, ReviewStatus,
    SourceType, TokenizerOptions, iter_jsonl, normalized_text,
    teacher_self_confidence, validate_records,
)


def test_contract_import_and_versions():
    assert CORPUS_SCHEMA_VERSION == '1.1'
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



def test_curriculum_ref_grade_level_is_validated():
    valid = list(iter_jsonl(BytesIO(_jsonl_bytes(
        _payload(curriculum_ref={
            "grade_level": 5,
            "subject_code": "az-math",
            "standard_code": "5-1.3.3",
            "source_reference": "https://www.arti.edu.az/wp-content/uploads/2024/11/T%C9%99kmill%C9%99sdirilmis-riyaziyyat-f%C9%99nn-kurikulumu-2024-1.pdf",
            "source_revision": "ARTI-2024-02-22",
            "status": "verified",
            "reviewed_by": "curriculum-reviewer",
            "reviewed_at": "2026-12-27T12:10:00+04:00",
        })
    ))))
    assert validate_records(valid).is_valid

    invalid = list(iter_jsonl(BytesIO(_jsonl_bytes(
        _payload(curriculum_ref={"grade_level": 12, "standard_code": "12-1.3.3"})
    ))))
    report = validate_records(invalid)
    assert "invalid_curriculum_grade_level" in {issue.code for issue in report.issues}

    boolean_grade = list(iter_jsonl(BytesIO(_jsonl_bytes(
        _payload(curriculum_ref={"grade_level": True})
    ))))
    boolean_report = validate_records(boolean_grade)
    assert "invalid_curriculum_grade_level" in {
        issue.code for issue in boolean_report.issues
    }



def test_verified_curriculum_ref_requires_independent_review_metadata():
    records = list(iter_jsonl(BytesIO(_jsonl_bytes(
        _payload(curriculum_ref={
            "grade_level": 5,
            "subject_code": "az-math",
            "standard_code": "5-1.3.3",
            "status": "verified",
        })
    ))))
    report = validate_records(records)
    assert "incomplete_curriculum_ref" in {issue.code for issue in report.issues}





def test_verified_curriculum_ref_requires_https_source_reference():
    records = list(iter_jsonl(BytesIO(_jsonl_bytes(
        _payload(curriculum_ref={
            "grade_level": 5,
            "subject_code": "az-math",
            "standard_code": "5-1.3.3",
            "source_reference": "http://example.test/curriculum.pdf",
            "source_revision": "ARTI-2024-02-22",
            "status": "verified",
            "reviewed_by": "curriculum-reviewer",
            "reviewed_at": "2026-12-27T12:10:00+04:00",
        })
    ))))
    report = validate_records(records)
    assert "incomplete_curriculum_ref" in {issue.code for issue in report.issues}


def test_verified_curriculum_ref_rejects_invalid_subject_code():
    records = list(iter_jsonl(BytesIO(_jsonl_bytes(
        _payload(curriculum_ref={
            "grade_level": 5,
            "subject_code": "az_math",
            "standard_code": "5-1.3.3",
            "source_reference": "https://www.arti.edu.az/wp-content/uploads/2024/11/T%C9%99kmill%C9%99sdirilmis-riyaziyyat-f%C9%99nn-kurikulumu-2024-1.pdf",
            "source_revision": "ARTI-2024-02-22",
            "status": "verified",
            "reviewed_by": "curriculum-reviewer",
            "reviewed_at": "2026-12-27T12:10:00+04:00",
        })
    ))))
    report = validate_records(records)
    assert "invalid_curriculum_subject_code" in {
        issue.code for issue in report.issues
    }


def test_verified_curriculum_ref_requires_grade_level():
    records = list(iter_jsonl(BytesIO(_jsonl_bytes(
        _payload(curriculum_ref={
            "subject_code": "az-math",
            "standard_code": "5-1.3.3",
            "source_reference": "https://www.arti.edu.az/wp-content/uploads/2024/11/T%C9%99kmill%C9%99sdirilmis-riyaziyyat-f%C9%99nn-kurikulumu-2024-1.pdf",
            "source_revision": "ARTI-2024-02-22",
            "status": "verified",
            "reviewed_by": "curriculum-reviewer",
            "reviewed_at": "2026-12-27T12:10:00+04:00",
        })
    ))))
    report = validate_records(records)
    assert "incomplete_curriculum_ref" in {issue.code for issue in report.issues}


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
        source_rights_status=SourceRightsStatus.VERIFIED,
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


def _verified_record(record_id, group_id, split, prompt="Yoxlama sualı", target="Yoxlama cavabı"):
    return CorpusRecord(
        record_id=record_id,
        prompt=prompt,
        target=target,
        source_id="verified-source-1",
        topic_id="math",
        lesson_id="lesson-verified",
        group_id=group_id,
        split=split,
        source_type=SourceType.HUMAN,
        license=LicenseRef("CC-BY-4.0", "4.0"),
        review=ReviewAudit(
            status=ReviewStatus.VERIFIED,
            audited_by="teacher-1",
            audited_at="2026-12-27T12:00:00+04:00",
            audit_method="human",
            audit_reference="audit-001",
        ),
        source_rights_status=SourceRightsStatus.VERIFIED,
        origin_type=OriginType.ORIGINAL_AUTHORED,
        license_note="Project-authored original content; project license recorded.",
        authorship_note="Original question and answer authored for Rahat Öyrən.",
        reviewed_by="rights-reviewer-1",
        reviewed_at="2026-12-27T12:05:00+04:00",
    )


def test_verified_only_export_creates_hash_linked_manifest(tmp_path):
    from app.services.rahat_ai.corpus import export_verified_jsonl, verify_export

    dataset = tmp_path / "verified.jsonl"
    record = _verified_record("v-001", "verified-group", "train")
    manifest = export_verified_jsonl(
        [record],
        dataset,
        auditor="corpus-admin",
        created_at="2026-12-27T12:30:00+04:00",
    )

    assert dataset.exists()
    assert manifest.record_count == 1
    assert manifest.created_by == "corpus-admin"
    assert manifest.license_refs == ("CC-BY-4.0@4.0",)
    assert manifest.source_ids == ("verified-source-1",)
    checked = verify_export(dataset)
    assert checked == manifest


def test_export_blocks_pending_review_and_creates_no_output(tmp_path):
    from app.services.rahat_ai.corpus import CorpusExportError, export_verified_jsonl, manifest_path_for

    dataset = tmp_path / "pending.jsonl"
    with pytest.raises(CorpusExportError, match="yalnız verified"):
        export_verified_jsonl([_record("p-001", "g-pending", "train")], dataset, auditor="admin")
    assert not dataset.exists()
    assert not manifest_path_for(dataset).exists()


def test_export_blocks_rejected_records(tmp_path):
    from app.services.rahat_ai.corpus import CorpusExportError, export_verified_jsonl

    rejected = CorpusRecord(
        record_id="r-rejected", prompt="Sual", target="Yanlış cavab",
        source_id="source-1", topic_id="math", lesson_id="lesson-1",
        group_id="g-rejected", split="train", source_type=SourceType.HUMAN,
        license=LicenseRef("CC-BY-4.0", "4.0"),
        review=ReviewAudit(
            status=ReviewStatus.REJECTED, audited_by="teacher-1",
            audited_at="2026-12-27T12:00:00+04:00", audit_method="human",
            audit_reference="reject-001",
        ),
        source_rights_status=SourceRightsStatus.VERIFIED,
        origin_type=OriginType.ORIGINAL_AUTHORED,
        license_note="Project-authored original content.",
        authorship_note="Original test fixture authored for tests.",
        reviewed_by="rights-reviewer",
        reviewed_at="2026-12-27T12:05:00+04:00",
    )
    with pytest.raises(CorpusExportError, match="yalnız verified"):
        export_verified_jsonl([rejected], tmp_path / "rejected.jsonl", auditor="admin")


def test_export_blocks_group_leakage_and_exact_duplicates(tmp_path):
    from app.services.rahat_ai.corpus import CorpusExportError, export_verified_jsonl

    leaked = [
        _verified_record("v-1", "same-group", "train", "Sual 1", "Cavab 1"),
        _verified_record("v-2", "same-group", "test", "Sual 2", "Cavab 2"),
    ]
    with pytest.raises(CorpusExportError, match="group_split_leakage"):
        export_verified_jsonl(leaked, tmp_path / "leaked.jsonl", auditor="admin")

    duplicates = [
        _verified_record("v-3", "g-3", "train", "O’Neil kimdir?", "Cavab"),
        _verified_record("v-4", "g-4", "test", "O'Neil kimdir?", "Cavab"),
    ]
    with pytest.raises(CorpusExportError, match="duplicate_content"):
        export_verified_jsonl(duplicates, tmp_path / "duplicates.jsonl", auditor="admin")


def test_export_refuses_to_overwrite_existing_dataset(tmp_path):
    from app.services.rahat_ai.corpus import CorpusExportError, export_verified_jsonl

    dataset = tmp_path / "existing.jsonl"
    dataset.write_text("do-not-overwrite", encoding="utf-8")
    with pytest.raises(CorpusExportError, match="artıq mövcuddur"):
        export_verified_jsonl(
            [_verified_record("v-5", "g-5", "train")],
            dataset,
            auditor="admin",
        )
    assert dataset.read_text(encoding="utf-8") == "do-not-overwrite"


def test_export_rejects_empty_input_and_invalid_auditor_or_timestamp(tmp_path):
    from app.services.rahat_ai.corpus import CorpusExportError, export_verified_jsonl

    with pytest.raises(CorpusExportError, match="boş korpus"):
        export_verified_jsonl([], tmp_path / "empty.jsonl", auditor="admin")
    with pytest.raises(CorpusExportError, match="auditor"):
        export_verified_jsonl([_verified_record("v-6", "g-6", "train")], tmp_path / "no-auditor.jsonl", auditor=" ")
    with pytest.raises(CorpusExportError, match="saat qurşaqlı"):
        export_verified_jsonl(
            [_verified_record("v-7", "g-7", "train")],
            tmp_path / "bad-time.jsonl",
            auditor="admin",
            created_at="2026-12-27T12:00:00",
        )


def test_manifest_detects_dataset_tampering(tmp_path):
    from app.services.rahat_ai.corpus import CorpusExportError, export_verified_jsonl, verify_export

    dataset = tmp_path / "tamper.jsonl"
    export_verified_jsonl(
        [_verified_record("v-8", "g-8", "train")],
        dataset,
        auditor="admin",
    )
    dataset.write_bytes(dataset.read_bytes() + b" ")
    with pytest.raises(CorpusExportError, match="SHA-256"):
        verify_export(dataset)


def test_export_keeps_original_text_not_normalized_copy(tmp_path):
    from app.services.rahat_ai.corpus import export_verified_jsonl, read_jsonl

    original = "O’Neil — 2 × 3"
    dataset = tmp_path / "original.jsonl"
    export_verified_jsonl(
        [_verified_record("v-9", "g-9", "train", original, "Nəticə")],
        dataset,
        auditor="admin",
    )
    exported = list(read_jsonl(dataset))[0]
    assert exported.prompt == original

 
def test_export_quarantines_hold_and_excluded_with_manifest_counters(tmp_path):
    from app.services.rahat_ai.corpus import export_verified_jsonl, verify_export

    verified = _verified_record("rights-ok", "rights-g1", "train")
    from dataclasses import replace
    hold = replace(
        _record("rights-hold", "rights-g2", "train", "Hold sualı", "Hold cavabı"),
        source_rights_status=SourceRightsStatus.HOLD,
    )
    excluded = CorpusRecord(
        record_id="rights-excluded", prompt="Excluded sualı", target="Excluded cavabı",
        source_id="source-1", topic_id="math", lesson_id="lesson-1",
        group_id="rights-g3", split="train", source_type=SourceType.HUMAN,
        license=LicenseRef("CC-BY-4.0", "4.0"),
        source_rights_status=SourceRightsStatus.EXCLUDED,
    )
    dataset = tmp_path / "rights-gated.jsonl"
    manifest = export_verified_jsonl([verified, hold, excluded], dataset, auditor="admin")
    assert manifest.exported_count == 1
    assert manifest.blocked_hold_count == 1
    assert manifest.blocked_excluded_count == 1
    assert verify_export(dataset) == manifest
    text = dataset.read_text(encoding="utf-8")
    assert "rights-hold" not in text
    assert "rights-excluded" not in text


def test_export_strict_mode_fails_on_hold_or_excluded(tmp_path):
    from app.services.rahat_ai.corpus import CorpusExportError, export_verified_jsonl

    from dataclasses import replace
    hold = replace(
        _record("strict-hold", "strict-g1", "train"),
        source_rights_status=SourceRightsStatus.HOLD,
    )
    with pytest.raises(CorpusExportError, match="source_rights_status=hold"):
        export_verified_jsonl([hold], tmp_path / "strict-hold.jsonl", auditor="admin", strict_mode=True)
    excluded = CorpusRecord(
        record_id="strict-excluded", prompt="Sual", target="Cavab", source_id="src",
        topic_id="math", lesson_id="l1", group_id="strict-g2", split="train",
        source_type=SourceType.HUMAN, license=LicenseRef("CC-BY-4.0", "4.0"),
        source_rights_status=SourceRightsStatus.EXCLUDED,
    )
    with pytest.raises(CorpusExportError, match="source_rights_status=excluded"):
        export_verified_jsonl([excluded], tmp_path / "strict-excluded.jsonl", auditor="admin", strict_mode=True)


def test_legacy_jsonl_defaults_to_hold_and_cannot_enter_export(tmp_path):
    from app.services.rahat_ai.corpus import CorpusExportError, export_verified_jsonl

    legacy = list(iter_jsonl(BytesIO(_jsonl_bytes(_payload()))))[0]
    assert legacy.source_rights_status is SourceRightsStatus.HOLD
    assert legacy.origin_type is OriginType.EXTERNAL_UNVERIFIED
    with pytest.raises(CorpusExportError, match="boş korpus"):
        export_verified_jsonl([legacy], tmp_path / "legacy.jsonl", auditor="admin")

 
def test_verified_rights_status_without_authorship_evidence_is_blocked(tmp_path):
    from dataclasses import replace
    from app.services.rahat_ai.corpus import CorpusExportError, export_verified_jsonl

    incomplete = replace(_verified_record("no-proof", "no-proof-group", "train"), authorship_note=None)
    with pytest.raises(CorpusExportError, match="sübut sahələri natamamdır"):
        export_verified_jsonl([incomplete], tmp_path / "no-proof.jsonl", auditor="admin")
    assert not (tmp_path / "no-proof.jsonl").exists()


def test_jsonl_rejects_unknown_rights_status():
    payload = _payload(source_rights_status="approved")
    with pytest.raises(CorpusJSONLError, match="hüquq mənşəyi/status"):
        list(iter_jsonl(BytesIO(_jsonl_bytes(payload))))
