# Rahat AI — Data roadmap and training-readiness gates v0.1

## Mission

Build a small Azerbaijani-first teaching model that can understand ordinary student language, explain school topics, diagnose misconceptions, preserve dialogue context, and be honest about uncertainty. The objective is not to memorize a large answer bank.

## Current verified repository baseline (2026-12-28)

The repository already contains:
- Corpus schema, strict JSONL ingestion, normalization, duplicate detection, group/split leakage checks, verified-only export, and hash-linked manifests.
- Teacher-LLM intake and review lifecycle. Generated examples begin in pending review; no automatic verification.
- BPE tokenizer training and token-length/UNK/truncation measurement.
- A configurable small causal LM training/evaluation loop.

The code is a pipeline foundation. It is not evidence that a useful Azerbaijani model has already been trained. No production training should begin until a sufficiently broad, independently reviewed, rights-cleared corpus exists.

## Workstreams (keep datasets separate)

### A. Azerbaijani language competence
Collect and evaluate:
- Natural conversational Azerbaijani (formal, informal, colloquial, common spelling variation).
- Question forms, follow-up questions, incomplete utterances, corrections, and references to prior turns.
- Morphology, suffixes, case endings, verb forms, negation, and word order.
- Age-appropriate explanations of everyday concepts.

Do not scrape private conversations or personal data. Record source, acquisition method, license evidence, attribution, date, and permitted use for every source. Avoid treating synthetic text as evidence of real-world language frequency.

### B. Teaching and curriculum competence
Build a source-grounded map by grade band (1–4, 5–7, 8–11), subject, topic, learning objective, prerequisite, and authoritative source.
Start with Grade 5 mathematics / ordinary fractions as a pipeline pilot, not as the final scope.
For every lesson unit retain source page/section references, source version/date, rights evidence, and reviewer decision. Keep quotations/excerpts within the source's license conditions; do not assume public availability means permission to train.

### C. Teacher behaviour and dialogue
Create controlled synthetic scenarios for:
- Explaining the same concept in simpler or alternative ways.
- Asking one useful clarifying question when the student's intent is ambiguous.
- Identifying the exact mistaken step, preserving what the student did correctly.
- Checking understanding through a new problem rather than accepting "I understand".
- Referring to prior turns without inventing conversation history.
- Saying "I don't know" or requesting the source when a claim depends on a specific textbook.
- Refusing to fabricate citations, curriculum rules, or calculations.

Synthetic records remain visibly labeled as synthetic. Their provider/model, generation date, prompt-template hash, rights review, content review, and curriculum status must be retained. A human must verify mathematical correctness and pedagogical quality. Never infer a license from the fact that an AI generated the text.

### D. Evaluation-only benchmark
Maintain a fixed, held-out set of student scenarios that is never used for gradient updates, tokenizer training, prompt tuning, or synthetic-example generation. Include adversarial and ambiguous prompts. Evaluate with deterministic checks where possible and blinded teacher review where judgment is needed. Keep benchmark answers and scoring rubric separate from training data.

## Source admission policy

A candidate source may enter the project inventory before it enters the corpus. Track these fields:
- source_id, title, publisher/creator, canonical URL, acquisition date, version/date;
- exact license identifier and version, license evidence URL/snapshot, attribution requirements;
- commercial-use permission, adaptation permission, redistribution conditions, share-alike obligations, model-weight implications, privacy/consent concerns;
- language, grade, subject, format, record count, source provenance and transformation steps;
- status: discovered, rights_pending, rights_approved, content_pending, verified, rejected, or excluded;
- reviewer, review date, audit reference, notes.

No license evidence means rights_pending and no verified export. Non-commercial or unclear sources stay out of the commercial-use corpus unless separately authorized and legally reviewed. ShareAlike sources require a specific compatibility decision for the dataset and resulting model artifacts; do not silently mix them into permissively licensed data.

## Record design and splits

Use the existing corpus contract as the canonical training record format. Preserve:
- source_id, topic_id, lesson_id, group_id, split;
- source type (human/imported/teacher_llm), language, license, review audit;
- synthetic provenance and curriculum references in metadata.

Split by group before generating paraphrases or synthetic variants. All examples derived from the same lesson/source/problem/conversation scenario belong to one group and one split. No paraphrase, answer key, or near-duplicate may leak between train, validation, and test. The current validator catches exact duplicates and group leakage; add semantic near-duplicate checks before scaling.

## Data-quality gates

A record is eligible only after:
1. Rights review approves the exact source/license/evidence and attribution obligations.
2. Content review checks factual correctness, completeness, age appropriateness, and language quality.
3. Curriculum review confirms grade/topic alignment where a curriculum claim is made.
4. Structural validation passes; IDs are unique; required provenance exists.
5. Duplicate and split-leakage checks pass.
6. An authorized reviewer records a timezone-aware audit reference.
7. The record is exported through the verified-only gate and included in a hash-linked manifest.

Teacher-LLM self-confidence is never a correctness score. Automated arithmetic/rule checks are supporting evidence, not a substitute for independent review.

## Scale-up sequence

1. Inventory current repository assets and identify actual local corpus files/artifacts; do not assume a file exists because documentation mentions it.
2. Build the Grade 5 fractions pilot with 3 separate queues: source-backed human-reviewed examples, synthetic pending-review examples, and held-out evaluation cases.
3. Complete an initial teacher-reviewed slice and validate the full pipeline end to end.
4. Expand to Grades 1–4, 5–7, then 8–11; add subjects only with source coverage and reviewers.
5. Build conversational Azerbaijani coverage as a separate workstream.
6. Run tokenizer candidate experiments only on a verified train split; select vocabulary/context from measured unknown-token and truncation rates.
7. Train a baseline model only after the corpus-size and coverage review. Compare against a no-training baseline and retain an untouched test set.
8. Diagnose failures, add targeted examples to the next data version, and repeat.

## Training-readiness decision

A successful smoke test proves code execution only. It does not prove language quality, teaching ability, or honesty. A real training run requires a reviewed readiness report covering:
- verified record counts and source/license distribution;
- language, grade, subject, and skill coverage;
- exact and semantic duplicate rates;
- train/validation/test group separation;
- tokenizer unknown-token and truncation metrics;
- baseline benchmark scores and human-review rubric;
- compute budget, reproducibility, and rollback/checkpoint plan.

Do not train production weights from the current 20-example synthetic seed. Keep it pending review and outside the verified export.
