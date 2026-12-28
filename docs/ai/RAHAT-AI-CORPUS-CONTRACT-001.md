# Rahat AI Corpus Contract v1.1

**Schema:** 1.1. **Normalization contract:** 1.

## Isolation boundary

The corpus package is located at `backend/app/services/rahat_ai/corpus/`.
It is separate from `learning_engine` and does not import it. The existing
`probability.py`, `decision.py`, `knowledge.py`, and
`learning_engine/__init__.py` must remain untouched by corpus changes.

## Record and grouping contract

A record carries `record_id`, `prompt`, `target`, `source_id`,
`topic_id`, `lesson_id`, `group_id`, `split`, `source_type`,
`language`, `license`, `review`, optional `context`, and `metadata`.
`source_id` identifies provenance; `topic_id` and `lesson_id` identify
the teaching scope; `group_id` is the indivisible split boundary. Records
sharing a `group_id` must never be assigned to different dataset splits.

Allowed splits are `train`, `validation`, and `test`. Review statuses are
`pending_review`, `verified`, and `rejected`. Verified and rejected records
must carry `audited_by`, timezone-aware ISO-8601 `audited_at`,
`audit_method`, and `audit_reference`. Teacher-LLM examples are never
implicitly verified; review status and audit provenance are explicit.

The initial commercial-use allowlist is defined in `schema.py`. A license is
an SPDX identifier plus applicable version. MIT is versionless and must use
`version=null`; `N/A` is not accepted. The allowlist is a project policy,
not proof of the source's actual license; source-level evidence and attribution
must be verified independently.

`metadata.teacher_self_confidence` is optional self-reported metadata in
[0, 1]. It is not evidence of correctness and cannot replace independent review.

Tokenizer name/version and `max_tokens` are optional parameters. This contract
does not fix tokenizer vocabulary size, sequence length, truncation policy, or
model parameter count.

## Normalization contract v1

`normalized_text(original)` creates a separate comparison/search
representation; it never mutates or replaces the original string. Retain the
original value.

1. Apply Unicode NFC, including Azerbaijani letters and combining sequences.
2. Map typographic apostrophe marks to ASCII apostrophe and typographic double
   quotation marks to ASCII double quote.
3. Map hyphen/dash/minus glyph variants (-, −, ‐, ‑, ‒, –, —, ―) to ASCII -.
4. Map multiplication glyphs × and ✕ to *; map ÷ to /.
5. Collapse Unicode whitespace runs to one ASCII space and trim outer space.
6. Do not transliterate Azerbaijani letters. Do not insert or remove apostrophes:
   `şagirdin` and `şagird'in` remain distinct. Do not parse or rewrite
   expression structure beyond the explicit glyph mappings above.

This is a narrow comparison contract, not a linguistic rewriter or mathematical
parser. Any behavior change requires a new contract version and regression
tests; v1 must not be silently changed.

## Safe JSONL ingestion

`iter_jsonl` and `read_jsonl` stream one record at a time. They reject invalid
UTF-8, malformed JSON, duplicate object keys, non-finite numeric constants,
unknown fields, invalid enum values, unsupported license/version pairs, and
oversized lines. The default maximum line size is 1 MiB and can be configured.
Verified/rejected records require complete reviewer, timestamp, method, and
reference fields; timestamps must include a timezone.

## Validation and leakage

`validate_records` checks globally unique `record_id` values, allowed splits,
license/version pairs, review audit completeness, and teacher self-confidence
metadata. It detects exact content duplicates using normalization contract v1.
It also checks every pair among train/validation/test for `group_id` leakage.
A shared `group_id` is permitted within one split but never across splits.

This validator reports corpus consistency issues. The export gate applies the additional rights-provenance checks described below.

## Split-use policy — required for all future training/evaluation

- `train`: the only split eligible for gradient updates.
- `validation`: model selection and calibration only; never gradient updates.
- `test`: final held-out evaluation only. Never use it for training, fine-tuning, distillation, tokenizer fitting, prompt tuning, synthetic-example generation, or curriculum adaptation.
- A benchmark whose upstream records are all on `test` remains an evaluation candidate, not a training source, even if its dataset card declares a commercial-compatible license.
- Preserve the exact upstream split and source-specific license per record. A wrapper's combined/multi-license declaration must not be copied onto every source record.
- The current verified export preserves the `split` field but does not yet create physically separate train/validation/test artifacts. Before any model-training pipeline is enabled, add a fail-closed training selector that rejects every record whose split is not `train`, and a separate evaluation artifact path.

## Deferred

Tokenizer training/metrics, unk_rate/truncation measurements, and model training remain out of scope.



## Rights provenance and export eligibility (schema 1.1)

Every record has an `origin_type` (`original_authored`, `derived_verified`,
or `external_unverified`) and `source_rights_status` (`verified`, `hold`,
or `excluded`). For legacy records that omit these fields, ingestion defaults
to `external_unverified` and `hold`: they remain readable but cannot enter
the main export until explicitly reviewed and updated.

Optional `curriculum_ref` records the curriculum order, date, grade, topic,
and learning-outcome identifier. Rights evidence fields include `source_url`,
`source_hash`, `license_note`, `rights_evidence_ref`, `authorship_note`,
`reviewed_by`, and timezone-aware `reviewed_at`.

The export gate includes only records whose pedagogical review is
`verified`, whose `source_rights_status` is `verified`, and whose evidence
metadata is complete. For `original_authored` records, a non-empty
`authorship_note` plus license/reviewer metadata is required. For
`derived_verified` and `external_unverified` records, a rights evidence
reference and source URL or source hash are required, in addition to the
license note and reviewer metadata.

`hold` and `excluded` records are omitted from the training JSONL and counted
in the sidecar manifest as `blocked_hold_count` and
`blocked_excluded_count`. Set `strict_mode=true` to fail the export instead
of quarantining them. Legacy records therefore fail closed by default.

**Important:** these fields and checks validate the presence and structure of
an audit trail; they do not grant a license, prove a source's legal status, or
replace legal review. A human reviewer must verify the underlying evidence.
The manifest hash is not a digital signature.

## Minimal JSONL example

```json
{
  "record_id": "az-math-001",
  "prompt": "2 + 2 neçədir?",
  "target": "4",
  "source_id": "verified-source-id",
  "topic_id": "arithmetic",
  "lesson_id": "addition-01",
  "group_id": "addition-lesson-01",
  "split": "train",
  "source_type": "human",
  "license": {"spdx_id": "CC-BY-4.0", "version": "4.0"},
  "review": {"status": "pending_review"},
  "language": "az",
  "metadata": {}
}
```

The example is an ingestion shape only, not a claim that the placeholder source
or lesson content has been licensed or approved. The validator's report must be
valid before a later export gate can consider any record.


## Verified-only export and audit manifest (v1.1)

`export_verified_jsonl` accepts only records with `review.status=verified`.
It stages the JSONL file, re-reads it through the strict reader, runs the full
validator, and publishes nothing if any record is pending/rejected, a license
pair is disallowed, an audit is incomplete, a duplicate exists, or a split
leakage issue is found. Existing output paths are never overwritten.

Each successful export receives a sidecar
`<dataset>.manifest.json` containing:

- manifest (1.1), corpus-schema (1.1), and normalization-contract versions;
- SHA-256 of the exact exported JSONL bytes;
- record count and timezone-aware creation timestamp;
- exporting auditor identity;
- sorted SPDX license/version references and source IDs;\n- exported, HOLD-blocked, and EXCLUDED-blocked record counts.

`verify_export` recomputes the dataset hash, re-reads and revalidates every
record, and checks the count, source IDs, and license summary against the
manifest. The hash detects accidental or unauthorized content changes when
the manifest is kept separately, but it is not a digital signature: signing
and trusted key management are deliberately outside this stage.

The export is a training-data eligibility gate, not proof that an upstream
source's declared license is genuine. Source-level license evidence and
attribution must still be reviewed and recorded before a record can be
verified.
