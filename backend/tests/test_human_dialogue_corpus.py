import hashlib
import json
from dataclasses import replace
from io import BytesIO
from uuid import uuid4

import pytest

from app.services.rahat_ai.corpus.dialogue import (
    DIALOGUE_SCHEMA_VERSION,
    DialogueJSONLError,
    HumanDialogueRecord,
    iter_human_dialogue_jsonl,
    parse_human_dialogue_record,
    validate_human_dialogue_record,
    validate_human_dialogue_records,
)


def _turn(*, role: str, turn_index: int, dialogue_id: str, text: str, **overrides):
    payload = {
        "record_id": str(uuid4()),
        "dialogue_id": dialogue_id,
        "turn_index": turn_index,
        "speaker_role": role,
        "speaker_ref": str(uuid4()),
        "text": text,
        "source_kind": "in_platform_supervised_lesson",
        "subject_code": "math",
        "grade_band": "5-7",
        "turn_type": "student_question" if role == "student" else "teacher_explanation",
        "consent_ref_student": "consent-ledger:student-opaque-ref",
        "consent_ref_teacher": "consent-ledger:teacher-opaque-ref",
        "school_authorization_ref": "school-agreement:opaque-ref",
        "student_rights_ref": "rights-ledger:student-opaque-ref",
        "teacher_rights_ref": "rights-ledger:teacher-opaque-ref",
        "consent_scope_version": "rahat-dialogue-training-v0.1",
        "consent_status": "verified",
        "consent_verified_by": "reviewer:consent-opaque",
        "consent_verified_at": "2026-12-28T12:00:00+04:00",
        "rights_reviewed_by": "reviewer:rights-opaque",
        "rights_reviewed_at": "2026-12-28T12:01:00+04:00",
        "redaction_reviewed_by": "reviewer:redaction-opaque",
        "redaction_reviewed_at": "2026-12-28T12:02:00+04:00",
        "pedagogical_reviewed_by": "reviewer:pedagogy-opaque",
        "pedagogical_reviewed_at": "2026-12-28T12:03:00+04:00",
        "redaction_status": "passed",
        "pedagogical_review_status": "approved",
        "rights_status": "verified",
        "withdrawal_status": "active",
        "split": "train",
        "provenance_ref": "restricted-source-ledger:opaque-ref",
        "content_hash": hashlib.sha256(text.encode("utf-8")).hexdigest(),
        "schema_version": DIALOGUE_SCHEMA_VERSION,
        "language": "az",
    }
    payload.update(overrides)
    return payload


def _valid_dialogue():
    dialogue_id = str(uuid4())
    return [
        parse_human_dialogue_record(_turn(
            role="student",
            turn_index=0,
            dialogue_id=dialogue_id,
            text="Məxrəclər fərqli olanda kəsrləri necə toplayım?",
        )),
        parse_human_dialogue_record(_turn(
            role="teacher",
            turn_index=1,
            dialogue_id=dialogue_id,
            text="Əvvəlcə ortaq məxrəc tap, sonra surətləri topla.",
        )),
    ]


def test_verified_real_dialogue_is_training_eligible():
    report = validate_human_dialogue_records(_valid_dialogue())
    assert report.is_valid
    assert report.training_eligible
    assert report.records_checked == 2
    assert report.dialogues_checked == 1


def test_hold_status_is_valid_but_never_training_eligible():
    dialogue = _valid_dialogue()
    held = [replace(record, consent_status="hold", rights_status="hold") for record in dialogue]
    report = validate_human_dialogue_records(held)
    assert report.is_valid
    assert not report.training_eligible
    assert "rights_not_verified" in {issue.code for issue in report.training_blockers}
    assert "consent_not_verified" in {issue.code for issue in report.training_blockers}


def test_test_and_validation_splits_are_never_training_eligible():
    dialogue = _valid_dialogue()
    held_out = [replace(record, split="test") for record in dialogue]
    report = validate_human_dialogue_records(held_out)
    assert report.is_valid
    assert not report.training_eligible
    assert "not_training_split" in {issue.code for issue in report.training_blockers}


@pytest.mark.parametrize(
    "text",
    [
        "Mənim emailim student@example.com-dur.",
        "Mənə 050 123 45 67 nömrəsindən zəng edin.",
        "Əlaqə: +994 50 123 45 67",
    ],
)
def test_possible_personal_contact_data_blocks_record(text):
    dialogue = _valid_dialogue()
    record = replace(
        dialogue[0],
        text=text,
        content_hash=hashlib.sha256(text.encode("utf-8")).hexdigest(),
    )
    report = validate_human_dialogue_records([record, dialogue[1]])
    assert not report.is_valid
    assert "possible_personal_contact_data" in {issue.code for issue in report.errors}


def test_dialogue_requires_both_speakers_and_unique_turn_indices():
    dialogue = _valid_dialogue()
    student_only = validate_human_dialogue_records([dialogue[0]])
    assert "dialogue_must_have_one_student_and_one_teacher" in {
        issue.code for issue in student_only.errors
    }

    duplicate_index = replace(dialogue[1], turn_index=0)
    report = validate_human_dialogue_records([dialogue[0], duplicate_index])
    assert "duplicate_turn_index" in {issue.code for issue in report.errors}


def test_dialogue_metadata_must_be_consistent():
    dialogue = _valid_dialogue()
    teacher = replace(dialogue[1], grade_band="8-11")
    report = validate_human_dialogue_records([dialogue[0], teacher])
    assert "dialogue_metadata_mismatch" in {issue.code for issue in report.errors}


def test_parser_rejects_non_platform_sources_and_missing_consent():
    dialogue_id = str(uuid4())
    source_payload = _turn(
        role="student",
        turn_index=0,
        dialogue_id=dialogue_id,
        text="Sual",
        source_kind="whatsapp_import",
    )
    with pytest.raises(DialogueJSONLError, match="source_kind"):
        parse_human_dialogue_record(source_payload)

    missing_consent = _turn(
        role="student",
        turn_index=0,
        dialogue_id=dialogue_id,
        text="Sual",
    )
    del missing_consent["consent_ref_student"]
    with pytest.raises(DialogueJSONLError, match="consent_ref_student"):
        parse_human_dialogue_record(missing_consent)


def test_parser_rejects_unknown_fields_and_non_v4_ids():
    payload = _turn(
        role="student",
        turn_index=0,
        dialogue_id=str(uuid4()),
        text="Sual",
        student_email="student@example.com",
    )
    with pytest.raises(DialogueJSONLError, match="naməlum sahələr"):
        parse_human_dialogue_record(payload)

    payload = _turn(
        role="student",
        turn_index=0,
        dialogue_id=str(uuid4()),
        text="Sual",
        record_id="not-a-uuid",
    )
    with pytest.raises(DialogueJSONLError, match="UUID"):
        parse_human_dialogue_record(payload)


def test_jsonl_reader_rejects_duplicate_keys_and_line_overflow():
    duplicate = b'{"record_id":"x","record_id":"y"}\n'
    with pytest.raises(DialogueJSONLError, match="təkrarlanan JSON açarı"):
        list(iter_human_dialogue_jsonl(BytesIO(duplicate)))

    long_line = b" " * 100
    with pytest.raises(DialogueJSONLError, match="ölçü limiti"):
        list(iter_human_dialogue_jsonl(BytesIO(long_line), max_line_bytes=32))


def test_jsonl_reader_streams_valid_record():
    payload = _turn(
        role="student",
        turn_index=0,
        dialogue_id=str(uuid4()),
        text="Sual",
    )
    records = list(iter_human_dialogue_jsonl(
        BytesIO((json.dumps(payload) + "\n").encode("utf-8"))
    ))
    assert len(records) == 1
    assert records[0].speaker_role == "student"


def test_content_hash_mismatch_is_invalid():
    dialogue = _valid_dialogue()
    first = replace(dialogue[0], content_hash="0" * 64)
    report = validate_human_dialogue_records([first, dialogue[1]])
    assert "content_hash_mismatch" in {issue.code for issue in report.errors}



def test_verified_status_requires_reviewer_and_aware_timestamp():
    dialogue = _valid_dialogue()
    incomplete = replace(dialogue[0], rights_reviewed_at=None)
    report = validate_human_dialogue_records([incomplete, dialogue[1]])
    assert "incomplete_review_audit" in {issue.code for issue in report.errors}


def test_consent_status_is_separate_from_copyright_rights():
    dialogue = _valid_dialogue()
    no_consent = [replace(item, consent_status="hold") for item in dialogue]
    report = validate_human_dialogue_records(no_consent)
    assert report.is_valid
    assert not report.training_eligible
    assert "consent_not_verified" in {issue.code for issue in report.training_blockers}



def test_dialogue_turns_are_contiguous_and_match_speaker_role():
    dialogue = _valid_dialogue()
    gap = replace(dialogue[1], turn_index=2)
    gap_report = validate_human_dialogue_records([dialogue[0], gap])
    assert "turn_index_not_contiguous" in {issue.code for issue in gap_report.errors}

    wrong_role = replace(dialogue[1], turn_type="student_attempt")
    role_report = validate_human_dialogue_records([dialogue[0], wrong_role])
    assert "speaker_turn_type_mismatch" in {issue.code for issue in role_report.errors}



def test_jsonl_reader_rejects_contact_data_even_when_shape_is_valid():
    payload = _turn(
        role="student",
        turn_index=0,
        dialogue_id=str(uuid4()),
        text="Mənim emailim student@example.com-dur.",
    )
    with pytest.raises(DialogueJSONLError, match="e-poçt"):
        list(iter_human_dialogue_jsonl(
            BytesIO((json.dumps(payload) + "\n").encode("utf-8"))
        ))



def test_single_turn_validation_never_claims_full_dialogue_training_eligibility():
    record = _valid_dialogue()[0]
    report = validate_human_dialogue_record(record)
    assert report.is_valid
    assert not report.dialogue_integrity_checked
    assert not report.training_eligible
