# Rahat AI Teacher-LLM Collection v1

## Purpose

This module collects teacher-LLM generated examples into a separate
`pending_review` queue. It does not call an LLM provider, expose an API
endpoint, or promote content automatically. It accepts an externally generated
example together with explicit provider/model/template provenance.

## Required provenance

Every intake record requires:

- record, source, topic, lesson, group, and intended split IDs;
- an explicit allowed SPDX license/version pair;
- provider, model, model version, generation ID, generation timestamp;
- SHA-256 of the prompt template;
- Azerbaijani language by default.

No default license is assigned. Provider terms or model terms must be checked
before an operator assigns an SPDX license to generated content. If rights are
unknown, the example must not enter the commercial-use corpus.

Every generated example starts as `source_type=teacher_llm` and
`review.status=pending_review`. Intake requires a license-evidence reference.
A separate human license review must approve that exact reference before a
content reviewer can mark the example verified. The pending queue is separate
from the verified export and cannot pass its export gate.

## Review lifecycle

1. `build_pending_record` validates provenance and creates a pending record.
2. `write_pending_queue` writes only teacher-LLM pending records to a new,
   non-overwriting JSONL queue, runs the structural rule audit, and validates
   IDs, licenses, duplicates, and split/group invariants.
3. `apply_license_review` records a separate human approval/rejection of the
   declared license basis. Content approval cannot override a rejected or
   missing license review.
4. `apply_rule_audit` can be used for a later recheck; it appends a versioned
   rule-audit event. It never sets `verified`.
5. `apply_human_review` requires an explicit reviewer, audit reference,
   timezone-aware timestamp, decision, and four scores:
   correctness, completeness, explanation quality, and curriculum alignment.
6. Approval is possible only after both an approved license review, a passing
   rule audit, and all scores meet
   the configurable minimum. Rejection is retained as an audited state.

The quality rubric uses a 0–5 scale. The default minimum approval score is 3.0;
it is configurable and must be calibrated with teachers. A model's
`teacher_self_confidence` remains metadata only and is never counted as
evidence or a quality score.

## Audit history

License-review, rule-audit, and human-review events are appended to separate
metadata history arrays. The current `ReviewAudit` fields identify the latest
content-review decision; license decisions remain in `license_review_history`.
Corrections should create a new record/version rather than silently rewriting
an already reviewed record.

## Safety boundary

- No live user traffic is collected by this module.
- No LLM output is auto-verified.
- No missing/unknown license is guessed.
- Rule checks are structural; they cannot prove mathematical or factual truth.
- Human review must judge correctness against independent, cited sources.
- Pending and rejected rows are blocked by the corpus export gate.
