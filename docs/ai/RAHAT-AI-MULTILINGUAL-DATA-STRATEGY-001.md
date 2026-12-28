# Rahat AI — Multilingual data strategy and OASST1 intake audit v0.1

**Date:** 2026-12-28  
**Status:** strategy approved; source candidate pending rights and content audit  
**Target branch:** `docs/rahat-ai-data-roadmap-eval-v0.1`

## 1. Language strategy

Rahat AI is Azerbaijani-first and will support Azerbaijani, Russian, and English as teaching and interaction languages.

Priority order:

1. **Azerbaijani (az): primary language.** The largest share of language-quality work, dialogue collection, teacher review, and teaching examples must be Azerbaijani. Do not let larger foreign-language datasets determine the product's default language or style.
2. **Russian (ru): additional teaching language.** Build useful language and subject coverage, with separate evaluation.
3. **English (en): additional teaching language.** Build useful language and subject coverage, with separate evaluation.

Do not set a fixed percentage quota before measuring verified data availability and quality. Report counts and quality by language and source. Any later sampling or training mixture must be explicit, versioned, and justified by evaluation results.

## 2. Separate data streams

Keep these source classes distinguishable:

- `human_human_dialogue`: two or more human participants, with collection provenance and consent/rights evidence.
- `human_assistant_dialogue`: a human prompt paired with a model-generated answer; not human-human speech.
- `human_authored_instruction`: human-written question/answer or instruction records.
- `speech_transcript`: transcript of recorded speech; retain speaker and recording provenance where permitted.
- `educational_content`: curriculum, textbooks, worked examples, lesson material.
- `synthetic_dialogue`: AI-generated or otherwise simulated examples. Never count these as real human language evidence.

Keep raw source data quarantined. Only reviewed, rights-approved and quality-approved records may enter verified export. Evaluation data remains held out.

## 3. Initial OASST1 candidate audit

**Dataset:** [OpenAssistant/oasst1](https://huggingface.co/datasets/OpenAssistant/oasst1)  
**Repository snapshot to pin before any ingestion:** current Hugging Face repository revision must be recorded by immutable commit SHA and file checksums.  
**Dataset card license declaration:** Apache-2.0.  
**Dataset description:** 161,443 messages in 35 languages, produced through a crowdsourcing effort involving more than 13,500 volunteers.  
**Published language counts in the dataset README:**
- English: 71,956 messages
- Russian: 9,089 messages
- Azerbaijani: not listed among the 35 languages

### What makes it useful

- Message trees preserve prompt/reply relationships and branching alternatives.
- Messages have role and language fields.
- Human quality ratings and moderation-related labels are available.
- Russian and English provide a practical first multilingual dialogue candidate.

### Important limitations

- OASST1 is not a human-human conversation corpus. It is an assistant-style corpus: `prompter` and `assistant` roles alternate.
- The schema includes `synthetic` and `model_name` fields. Do not assume every assistant message is human-authored. Inspect these fields and the full source documentation at row level.
- It is not a dedicated teacher-student corpus. Educational content must be identified and reviewed separately.
- The dataset card's Apache-2.0 declaration is a candidate license signal, not a substitute for legal review of contributor rights, dataset terms, attribution, redistribution, adaptations, privacy, and model-weight implications.
- Language counts are historical README figures; re-count the pinned files before use.

### Initial admission decision

`rights_status = rights_pending`  
`content_status = not_ingested`  
`training_eligible = false`

OASST1 may be downloaded only into a quarantined research area after recording the exact revision and applicable access terms. No record may enter the verified training export until the rights review and content audit are complete.

### Required row-level audit

For every message:
1. Preserve `message_id`, `parent_id`, `message_tree_id`, `role`, `lang`, `synthetic`, `model_name`, review labels, and source revision.
2. Separate `prompter` and `assistant` records; never relabel an assistant answer as human speech.
3. Exclude deleted, spam, wrong-language, unsafe, privacy-flagged, and otherwise rejected records.
4. Identify language using both the declared `lang` field and an independent language check; quarantine mismatches.
5. Build complete conversation trees from parent-child identifiers without mixing unrelated branches.
6. Deduplicate exact and near-duplicate content and group all branches from one tree into a single split.
7. Sample English and Russian separately for native-speaker quality review.
8. Tag teaching-related records only after human review; do not infer pedagogical quality from a topic keyword alone.

## 4. Three-language collection plan

| Workstream | Azerbaijani | Russian | English |
|---|---|---|---|
| General language | Highest priority | Supplementary | Supplementary |
| Human-human dialogue | Collect locally with consent | Seek rights-cleared sources | Seek rights-cleared sources |
| Human-assistant dialogue | Separate, clearly labeled | OASST1 candidate | OASST1 candidate |
| Teacher-student dialogue | Build local teacher-reviewed collection | Find commercial-compatible sources | Find commercial-compatible sources |
| Curriculum and subject material | Official Azerbaijan curriculum first | Verify applicable curriculum and rights | Verify applicable curriculum and rights |

## 5. Release gates

A source can move from discovery to training only after all applicable gates pass:

- Exact source identity, immutable revision, and checksums recorded.
- License text and source-level provenance reviewed; commercial training and resulting model-weight distribution explicitly considered.
- Privacy, consent, and personal-data checks completed.
- Human/AI/synthetic origin classified.
- Language and content quality sampled by qualified reviewers.
- Duplicates and split leakage checked.
- Record-level review status and evidence captured.
- Verified-only export and manifest validation pass.

A public download, an Apache/MIT label on code, or a dataset card badge alone does not satisfy these gates.

## 6. Immediate implementation sequence

1. Add this multilingual strategy and OASST1 candidate assessment to the project documentation.
2. Extend the source register with OASST1 as a Russian/English assistant-dialogue candidate, rights-pending and training-ineligible.
3. Implement a non-destructive OASST1 audit script that reports per-language counts, role counts, synthetic/model-origin counts, rejected records, conversation-tree lengths, and missing provenance.
4. Run the audit only after the pinned source files are obtained; retain raw files outside the verified corpus.
5. Produce a manual review sample for Russian and English and a separate search for commercial-compatible Azerbaijani dialogue sources.

## References

- Dataset card and schema: https://huggingface.co/datasets/OpenAssistant/oasst1
- Dataset README and language counts: https://huggingface.co/datasets/OpenAssistant/oasst1/blob/main/README.md
- Dataset files: https://huggingface.co/datasets/OpenAssistant/oasst1/tree/main
- Research paper: https://arxiv.org/abs/2304.07327
