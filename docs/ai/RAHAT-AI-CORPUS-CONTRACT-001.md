# Rahat AI Corpus Contract v1

**Schema:** 1.0. **Normalization contract:** 1.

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

This validator reports issues; it is not yet an export gate. No dataset export
or tokenizer training is authorized by this PR. Fuzzy/semantic paraphrase
clustering (MinHash/SimHash), audit manifests, and verified-only export remain
later stages.

## Deferred

Audit manifest generation, export gate, tokenizer training/metrics,
unk_rate/truncation measurements, and model training remain out of scope.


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
