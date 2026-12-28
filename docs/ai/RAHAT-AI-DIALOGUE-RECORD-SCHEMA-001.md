# Rahat AI — Real Dialogue Record Schema (Draft)

**Status:** DRAFT — no production records permitted until the collection protocol is approved.  
**Companion:** [RAHAT-AI-REAL-DIALOGUE-COLLECTION-PROTOCOL-001.md](./RAHAT-AI-REAL-DIALOGUE-COLLECTION-PROTOCOL-001.md)

This schema is for genuine human teacher–student dialogue only. Synthetic or AI-generated records must use a separate schema and dataset.

## Record shape

| Field | Type | Required | Rule |
|---|---|---:|---|
| `record_id` | UUID v4 | yes | Random record ID; never a student/account ID. |
| `dialogue_id` | UUID v4 | yes | Random ID linking turns in one supervised dialogue. |
| `turn_index` | integer | yes | Zero-based and contiguous within each dialogue; preserve exact turn order. |
| `speaker_role` | enum | yes | `student` or `teacher`; no names. |
| `speaker_ref` | UUID v4 | yes | Random pseudonymous reference; mapping stored separately under restricted access. |
| `text` | string | yes | Original human-authored text after approved redaction; no AI rewriting. |
| `source_kind` | enum | yes | `in_platform_supervised_lesson` or `in_platform_assignment` only for v0.1. |
| `subject_code` | string | yes | Controlled subject taxonomy. |
| `grade_band` | enum | yes | Coarse grade band only; no birth date. |
| `topic_code` | string | no | Controlled topic taxonomy. |
| `language` | enum | yes | `az`, `ru`, or `en`; default `az`. |
| `learning_outcome_code` | string | no | Official curriculum reference where verified. |
| `turn_type` | enum | yes | `student_question`, `student_attempt`, `teacher_hint`, `teacher_explanation`, `teacher_correction`, `student_revision`, `teacher_feedback`, `other`. |
| `consent_ref_student` | opaque string | yes | Verified consent-ledger reference; never embed the signed form or identity. |
| `consent_ref_teacher` | opaque string | yes | Verified teacher consent-ledger reference. |
| `school_authorization_ref` | opaque string | yes | Verified school agreement reference. |
| `student_rights_ref` | opaque string | yes | Verified permission/license for the student's authored contribution. |
| `teacher_rights_ref` | opaque string | yes | Verified permission/license and employment-rights check for teacher content. |
| `consent_scope_version` | string | yes | Version that explicitly includes the intended training/evaluation use. |
| `consent_status` | enum | yes | `hold`, `verified`, `rejected`; separate from copyright status. |
| `consent_verified_by` / `consent_verified_at` | opaque ref / ISO-8601 | conditional | Required when consent status is verified. |
| `rights_reviewed_by` / `rights_reviewed_at` | opaque ref / ISO-8601 | conditional | Required when rights status is verified. |
| `redaction_reviewed_by` / `redaction_reviewed_at` | opaque ref / ISO-8601 | conditional | Required when redaction status is passed. |
| `pedagogical_reviewed_by` / `pedagogical_reviewed_at` | opaque ref / ISO-8601 | conditional | Required when pedagogical review is approved. |
| `redaction_status` | enum | yes | `pending`, `passed`, `rejected`. Only `passed` can proceed. |
| `pedagogical_review_status` | enum | yes | `pending`, `approved`, `rejected`. Only `approved` can proceed. |
| `rights_status` | enum | yes | `hold`, `verified`, `rejected`. Default is `hold`. |
| `withdrawal_status` | enum | yes | `active`, `withdrawn`, `expired`. |
| `split` | enum | yes | `train`, `validation`, `test`; test is held out. |
| `provenance_ref` | opaque string | yes | Link to restricted source-session provenance; no raw account identifiers. |
| `content_hash` | hex string | yes | Hash of the exact stored text after redaction. |
| `schema_version` | string | yes | Explicit version, e.g. `rahat-human-dialogue-v0.1`. |

## Hard validation rules

Each dialogue v0.1 is a two-party exchange: exactly one pseudonymous student speaker and one pseudonymous teacher speaker. Multi-student classroom discussions require a later schema version.

1. A record without both speaker consent references, school authorization, and separate author-rights references is quarantined.
2. A record with `consent_status != verified`, `rights_status != verified`, `redaction_status != passed`, `pedagogical_review_status != approved`, or `withdrawal_status != active` cannot enter any training manifest. Every verified status must have its reviewer reference and timezone-aware review timestamp.
3. No personal identifiers, exact location, exact date of birth, account IDs, contact information, audio/video, or sensitive disclosures are allowed in `text`.
4. `source_kind` must be one of the two in-platform supervised sources. No imported private chat exports.
5. Record, dialogue, and speaker IDs must be random UUID v4 values; never use hashes of email, phone, username, or student ID as pseudonyms.
6. Each v0.1 dialogue contains exactly one student and one teacher speaker; multi-student classroom exchanges require a later schema version. Student and teacher contributions remain separate turns. Do not merge both speakers into a single un-attributed paragraph.
7. Any normalized/translated/annotated text is a separate derived field with transformation provenance; it must not overwrite the original.
8. `split=test` records are never used for gradient training, tokenizer fitting, prompt tuning, distillation, or synthetic generation.
9. Public dataset release requires an additional explicit public-release permission from every relevant rights holder; internal training permission is insufficient.
10. Only the batch-level `validate_human_dialogue_records` check can establish complete dialogue integrity and return training eligibility; validating a single row is not enough.
11. Until the collection protocol is legally approved, every record must remain in quarantine and must not be created in production.

## Minimal JSONL example (illustrative only)

The following is a schema illustration, not a real dialogue or a consent record:

```json
{
  "record_id": "00000000-0000-4000-8000-000000000001",
  "dialogue_id": "00000000-0000-4000-8000-000000000002",
  "turn_index": 0,
  "speaker_role": "student",
  "speaker_ref": "00000000-0000-4000-8000-000000000003",
  "text": "[redacted illustrative student question]",
  "source_kind": "in_platform_assignment",
  "subject_code": "math",
  "grade_band": "5-7",
  "topic_code": "FRACTIONS",
  "learning_outcome_code": null,
  "turn_type": "student_question",
  "consent_ref_student": "consent-ledger:opaque-reference",
  "consent_ref_teacher": "consent-ledger:opaque-reference",
  "school_authorization_ref": "school-agreement:opaque-reference",
  "student_rights_ref": "rights-ledger:opaque-reference",
  "teacher_rights_ref": "rights-ledger:opaque-reference",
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
  "provenance_ref": "restricted-source-ledger:opaque-reference",
  "content_hash": "19960066be1fcc6c47152c612fdaa6ecc4d00e44dbc19197abe6b979596a8f9a",
  "language": "az",
  "schema_version": "rahat-human-dialogue-v0.1"
}
```

This is a single-turn schema illustration, not a complete dialogue or evidence of consent. A complete v0.1 dialogue needs matching student and teacher turns. The placeholder references must never be treated as real approval evidence.
