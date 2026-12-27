# Rahat AI Verified RAG and Routing Core v1

## RAG memory

`VerifiedRAGIndex` loads only a corpus export whose audit manifest passes
`verify_export`. It rejects non-verified records and returns record/source IDs,
topic/lesson/group IDs, license information, human review reference, and an
optional source reference.

The first implementation uses BM25 lexical retrieval to avoid adding an
unreviewed embedding model or vector database dependency. The default index
uses the `train` split only; validation and test records remain held out from
retrieval as well as gradient updates. The process-local index is cached by
dataset and audit-manifest file identity. An explicit alternate split set is
available only for controlled evaluation tooling. Azerbaijani text is
NFC-normalized before tokenization; numeric and common algebra variable tokens
are retained. Results are deduplicated by `group_id`, so multiple examples
from the same lesson/source group are not treated as independent evidence.

**BM25 `retrieval_score` is relevance only. It is never passed to the
probability engine and must not be described as answer confidence.**

## Local inference

The optional local model runtime is loaded only after verifying:
- the verified corpus export and its audit manifest;
- the tokenizer file and tokenizer manifest;
- the model checkpoint and model manifest;
- the exact dataset/tokenizer/corpus-manifest SHA-256 lineage.

PyTorch and tokenizers are optional runtime dependencies in
`backend/requirements-ai.txt`; the default backend does not import PyTorch
when local inference is disabled. The verified model runtime is cached by the
identity of all linked artifacts and can be explicitly invalidated after an
operator-controlled model replacement. Checkpoints are loaded with
`weights_only=True` after hash verification.

Retrieved evidence is serialized as JSON data and explicitly delimited as
untrusted content, not system instructions. The model produces a candidate
answer only; generation itself does not establish correctness.

## Confidence and decision gate

The first validator is deliberately conservative: it accepts only an exact
normalized answer/target match (or an exact token suffix of a verified target).
It creates evidence tied to the record's `group_id`. The existing
Probability Engine:
- counts only verified evidence;
- counts at most one item per independence group;
- ignores correlated duplicates;
- computes a posterior using an explicit likelihood ratio.

The likelihood ratio is required from configuration and must be calibrated on
held-out, teacher-reviewed examples. There is no default calibration value.
Raw model self-confidence and BM25 scores are not used. If the validator is
not calibrated, no evidence matches, the posterior is below the supported
threshold, moderation flags output, or local artifacts fail verification, the
router uses the existing OpenAI fallback.

The Decision Engine includes abstention. The Knowledge Engine records the
candidate's resulting status; it does not silently convert an unverified
candidate into active knowledge.

## Safety and audit boundary

Local input and candidate output are moderated using the existing moderation
provider. Basic phrase safety checks are also applied. A moderation-provider
failure is propagated; it is not bypassed by local inference.

The routing result contains audit codes with route, fallback reason, posterior,
evidence IDs, candidate hash, and dataset/tokenizer/checkpoint hashes. It does
not persist the raw learner question or generated answer.

This PR adds the routing core only. API response metadata, persistent route
audit records, and learner feedback-to-`pending_review` are a separate API
integration step. Live user traffic is never sent directly to training.
