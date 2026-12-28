# Rahat AI — Azerbaijani language corpus review v0.1

**Review date:** 2026-12-28  
**Workstream:** Azerbaijani language competence (separate from teaching data)  
**Decision:** No third-party corpus is approved for ingestion or training in this review.

## Goal

Build a broad Azerbaijani language foundation that covers formal prose, everyday dialogue, colloquial wording, spelling variation, morphology, follow-up questions, incomplete utterances, corrections, and multi-turn references. A large text collection is not automatically a conversational corpus.

## Candidate review

| Candidate | Publicly stated size | Declared license | Current decision | Why |
|---|---:|---|---|---|
| LocalDoc/AzTC-full | 4,404,338 rows; ~2.4B tokens; 4.63 GB | CC BY 4.0 claim | rights_pending | News portals, books, Wikipedia, legislation; `source` has 10 values, but the card does not map each value to original licenses/permissions. Dataset preview includes ANL material. Obtain the full source map and source-level permission/attribution evidence. |
| LocalDoc/azerbaijani-pretrain-corpus | 6,931,898 docs; ~5.36B tokens; 10.2 GB | CC BY 4.0 claim | rights_pending | Merges AzTC-full and OSCAR-derived Common Crawl web data; source field only says `aztc`/`oscar`; exact duplicates only, near-duplicates remain, no PII removal. Its own card asks users to align the license with both parent datasets. |
| LocalDoc/community_oscar_azerbaijani_scored | ~24.07M documents; 75.3 GB | CC BY 4.0 claim | rights_pending | OSCAR/Common Crawl-derived web text with model-generated quality scores; card says score quality is not human-validated and raw text may contain personal data. Not PII-clean or rights-cleared. |
| az-llm/az_instruct_qa-v1.0 | 6,821 rows; 23.5 MB | CC BY 4.0 claim | rights_pending | Instruction-style QA with question/answer/context; the card says context was used to generate the answer but lacks item-level source URLs and sufficient authorship/generation provenance. Not real human dialogue. |
| az-llm/az_customer_support-v1.0 | 6,000 examples | CC BY 4.0 claim | rights_pending | Gated; Azerbaijani-English customer-support domain, not school dialogue. Inspect access terms and language quality. |
| az-llm/az_academic_qa-v1.0 | 6,533 rows | CC BY 4.0 claim | rights_pending | Source texts include historical/legal/philosophical/social science content; rights and answer provenance need proof. |
| az-llm/az_corpus-v1.0 | 5,000 examples | Public Domain claim | rights_pending | Public-domain claim is not supported by item-level evidence for books/news/journalism. |
| SIBA Azerbaijani Wikipedia Chats | 7,422 conversations | CC BY-SA 4.0 | rights_pending | Dialogue shape is relevant, but Wikipedia-derived synthetic content and ShareAlike/model-weight implications need review. |
| azcorpus/azcorpus_v0 | 1,876,492 documents | OpenRAIL badge; research-only stated use | excluded | The card says research only/not commercial gain and withholds source identities. Apache-2.0 applies to repository code, not automatically to the corpus. |
| azGLOBE Balanced Corpus | ~1 million words | No reuse license identified | rights_pending | Newly announced balanced written corpus; request explicit commercial training permission. |
| Mozilla Common Voice Azerbaijani 27.0 | 37.48 MB audio | CC0-1.0 claim | rights_pending (speech-only) | Scripted speech is not spontaneous dialogue; no speaker identification or re-hosting, per listing. |
| Azerbaijani Wikipedia dump | 317.9 MB compressed | CC BY-SA/GFDL notices may apply | rights_pending | Article-level notices and ShareAlike compatibility with model artifacts need legal review. |
| RFE/RL Azerbaijani News Text Corpus | 239,110 articles | CC BY-NC-SA 4.0 | excluded | Non-commercial restriction conflicts with the main-corpus policy. |
| LocalDoc/AzTC (2024) | 51.5M rows | CC BY-NC-ND 4.0 | excluded | Non-commercial and no-derivatives restrictions. |
| SoftYu Khazri Corpus | ~840K rows | CC BY-NC-ND 4.0 | excluded | Non-commercial and no-derivatives restrictions. |
| LocalDoc Azerbaijani Books Dataset | 7,807,263 sentences | CC BY-NC 4.0 | excluded | Non-commercial restriction. |
| E-Qanun.az official Azerbaijani legal acts | 50,000+ documents in database | Article 7 copyright exclusion for official documents | rights_pending | High-priority formal-language source; individually verify issuing body, act/version, privacy, and database terms. Not conversational data. |
| Baku Comix — Urban Multilingual Signage and Speech | 99 entries, 94 processed, 2,500+ words | CC BY 4.0 claim | rights_pending | One native Baku speaker plus selected teaching audio; small and multilingual. Raw examples expose GPS/EXIF and phone numbers; viewer schema currently fails. Only consider a fully sanitized qualitative sample. |
| allmalab/az-multiple-choice-questions (Az-MCQ / CB-MCQ) | ~36.9K reported; 22 subjects; 241 MB | Apache-2.0 claim | rights_pending | Dataset card says commercial use is intended, but HF access is gated and requires agreeing to share account information. The paper says questions were collected from various websites, including school topics, driver exams, and state-service exams; no source-by-source rights map is published. Do not download or ingest until the maintainers clarify upstream rights and access terms. |
| aghasalim/azbench | 2,148 questions; three source-specific test configs | Mixed: CC BY-SA 4.0 / Apache-2.0 / CC BY 4.0 | evaluation_only_candidate (rights_pending) | Pinned dataset commit `5d2d214c03ad5847017745d20737327308ac2e1b`. All configs are test splits: 900 Belebele, 548 INCLUDE, 700 TUMLU-mini. The maintainer states they did not author the questions; this is a unified wrapper, not a new rights grant. Never place in train/validation or tokenizer fitting. Source-level rights and benchmark terms still need review before even a copied evaluation package is approved. |
| Google FLEURS Azerbaijani | 1,032 train / 198 validation / 264 test at pinned revision | CC BY 4.0 | rights_pending | Scripted read speech, not spontaneous dialogue; check FLORES prompt source terms and keep validation/test held out. |

Dataset cards are discovery evidence, not a legal opinion. Every rights_pending source remains outside tokenizer training, model training, verified export, and synthetic-example generation until rights review is complete.

## Evaluation benchmark candidates — 2026-12-28

### Az-MCQ / CB-MCQ

The Hugging Face card currently declares Apache-2.0 and says educational, research, and commercial use are intended. It reports 22 subjects, text/image question formats, and a gated access condition that requires the user to agree to share Hugging Face account information. The linked 2024 paper describes CB-MCQ as collected from various websites and says it includes school topics as well as driver and state-service examinations.

**Decision remains `rights_pending`.** The dataset-level Apache-2.0 declaration is positive evidence, but the paper does not provide a source-by-source rights inventory for the underlying exam questions. The gate's data-sharing condition also needs explicit acceptance by the account holder. No gated files were downloaded or accepted in this review. Ask the maintainers whether Apache-2.0 covers every underlying question and whether they have permission to redistribute/adapt each source group for commercial model training and downstream model distribution.

### azbench (held-out evaluation candidate)

The pinned Hugging Face snapshot `5d2d214c03ad5847017745d20737327308ac2e1b` contains 2,148 Azerbaijani questions, all from existing benchmark sources and all on the `test` split:

| Config | Rows | Declared source license | Intended evaluation |
|---|---:|---|---|
| `belebele-az` | 900 | CC BY-SA 4.0 | Passage-based reading comprehension |
| `include-az` | 548 | Apache-2.0 | Academic/professional exam questions |
| `tumlu-az` | 700 | CC BY 4.0 | Native middle/high-school questions |

The dataset card says the maintainer did not write the questions and that each config keeps its source license. Therefore, the three licenses must remain attached to their own records; the combined dataset's multi-license header must never be copied onto every row.

- **Belebele:** keep ShareAlike obligations under legal review. It is a passage-based reading benchmark, not teaching dialogue.
- **INCLUDE:** the Azerbaijani config has 548 test and 30 validation examples in the upstream card. The benchmark contains questions extracted from academic and professional exams; source-level exam permissions are not mapped in the wrapper.
- **TUMLU-mini:** the paper says the source questions were collected from publicly available books and websites. It also reports that around 10% of the Azerbaijani community-developed questions sampled were invalid or had incorrect answers. This subset needs independent answer verification before any teaching use.

**Decision:** preserve the pinned `test` split as an `evaluation_only_candidate`; do not train, fine-tune, distil, fit a tokenizer, or prompt-tune on these records. Even evaluation ingestion remains `rights_pending` until upstream rights and source terms are reviewed. Keep a local benchmark runner separate from the training-corpus export.

### No current training approval

Neither Az-MCQ nor azbench changes the current decision: no third-party source in this review is approved for Rahat AI training. These are useful question/evaluation candidates, not a substitute for a rights-cleared general Azerbaijani text corpus or real teacher–student dialogue data.

## Additional pretraining candidate review — 2026-12-28

### AzTC-full

The current dataset card reports 4,404,338 rows, about 2.4 billion tokens, and 4.63 GB, with a CC BY 4.0 declaration. It describes news portals, books, Wikipedia, and legislation and exposes a `source` field with 10 values. The public card does not map each source value to the original publisher/rightsholder and license/permission.

**Decision: `rights_pending`.** This is a high-value candidate for diligence, not an approved corpus. Request the complete source-label map, canonical source URLs, original license/permission evidence, attribution format, takedown process, and confirmation that the CC BY 4.0 grant covers every text item rather than only the compilation.

### LocalDoc/azerbaijani-pretrain-corpus

The current card reports 6,931,898 documents, approximately 5.36 billion tokens, and 10.2 GB. It says the corpus merges AzTC-full with an OSCAR-derived Common Crawl corpus, performs exact deduplication only, retains near-duplicates, and has no PII removal. Its source field only distinguishes `aztc` and `oscar`; the card itself asks users to align the license with both parent datasets.

**Decision: `rights_pending`; exclude from the main training corpus.** Do not assume the aggregate CC BY 4.0 declaration resolves the rights of both parent datasets. The absence of PII removal and near-duplicate filtering is a separate privacy/quality blocker.

### LocalDoc/community_oscar_azerbaijani_scored

The card describes approximately 24 million OSCAR/Common Crawl-derived web documents and model-generated quality scores. It explicitly says the scoring model has not been validated against human annotation and warns that raw web text may contain personal data.

**Decision: `rights_pending`; exclude from main training.** Quality scoring is not a rights check, and a model-generated quality score is not a human pedagogical review. This source would require upstream source-rights review, PII screening, near-duplicate analysis, and human quality evaluation.

### az-llm/az_instruct_qa-v1.0

The card reports 6,821 Azerbaijani instruction-style QA records under CC BY 4.0, with question, answer, and context fields. It describes the context as grounding context used to generate the answer but does not provide enough item-level source URLs or detailed human-authorship/generation provenance.

**Decision: `rights_pending`; not part of the real human dialogue corpus.** Keep it in a separate instruction-data candidate bucket. Before any use, establish who authored/generated the answers, what source materials appear in each context, and whether the CC BY 4.0 grant covers those underlying materials and commercial model training.

### Current approval state

These sources increase the possible volume of Azerbaijani text substantially, but none changes the decision: **no third-party pretraining or instruction dataset in this review is currently approved for Rahat AI training**. A dataset card's license field is evidence to investigate, not a substitute for upstream provenance and rights verification.

## Additional evidence checked — 2026-12-28

- AzTC-full: https://huggingface.co/datasets/LocalDoc/AzTC-full
- Azerbaijani pretraining corpus: https://huggingface.co/datasets/LocalDoc/azerbaijani-pretrain-corpus
- OSCAR-derived scored corpus: https://huggingface.co/datasets/LocalDoc/community_oscar_azerbaijani_scored
- Instruction QA: https://huggingface.co/datasets/az-llm/az_instruct_qa-v1.0

## Key findings
1. There is no currently verified, permissively licensed large conversational Azerbaijani dataset in this review. The new Az-MCQ and azbench findings add question/evaluation candidates only; neither is approved for training. Baku Comix is a small qualitative candidate, but it is not representative and contains location/phone metadata that must be stripped.
2. Google FLEURS offers a pinned CC BY 4.0 Azerbaijani speech/transcript subset, but it is scripted read speech, not spontaneous conversation; its text prompts derive from FLORES and require source-credit checks.
3. azcorpus_v0 is a substantial candidate by volume, but its own README says it is for research and not commercial gain; it also withholds source identities. Its repository's Apache-2.0 code license must not be mistaken for a dataset license.
4. azGLOBE is a newly announced balanced written corpus of about one million words, but the public announcement does not establish commercial reuse permission.
5. Large general-language corpora can help with language modelling, but they do not teach the model how children actually speak or how a teacher should respond.
6. AzTC-full reports 4.4M rows and 2.4B tokens, but its 10 source labels are not mapped to source-level licenses or permissions. A preview includes ANL as a source label; that is provenance metadata, not proof of reuse rights.
7. The merged LocalDoc pretraining corpus has 5.36B tokens, but combines AzTC-full and OSCAR-derived web data, has no PII removal, retains near-duplicates, and explicitly asks users to align parent licenses. Keep it quarantined until source-specific checks pass.
8. CC BY-NC, CC BY-NC-ND, and CC BY-NC-SA sources are excluded from the main corpus under the project's commercial-compatible-source policy.
9. ShareAlike sources are not automatically treated as forbidden, but require a documented legal compatibility decision before model training or weight distribution.
## Formal legal-language stream\n\nThe Ministry of Justice describes E-Qanun.az as the unified electronic database of legal acts, with more than 50,000 documents. Article 7 of the Azerbaijan Copyright and Related Rights Law excludes laws, court decisions, and other official legislative, administrative, or judicial texts, plus their official translations, from copyright objects. This is a strong potential basis for a formal-language subcorpus, but it is not a blanket approval to scrape the entire database. Restrict candidates to identifiable official Azerbaijani state documents; exclude ECHR/UN/foreign decisions, commentary, unofficial digests, and third-party summaries. Pin each act's issuing authority, act ID, official version/effective date, canonical URL, and SHA-256; review personal data and database terms before bulk collection.\n\n## Language coverage plan

- **Natural text:** rights-cleared books, official/public-domain texts, news with explicit commercial reuse permission, and other traceable documents.
- **Natural dialogue:** voluntarily contributed Azerbaijani conversations with explicit informed consent and a clear license; remove personal data before review.
- **Synthetic dialogue:** generated examples with provider/model, generation date, prompt-template hash, and explicit synthetic labels; teacher review required.
- **Evaluation-only:** held-out colloquial and multi-turn scenarios never used for training, tokenizer fitting, prompt tuning, or synthetic generation.

Do not scrape private chats, messaging apps, school groups, or personal accounts. Do not use model-generated synthetic text to estimate the real-world frequency of colloquial forms.

## Required sample audit before any candidate ingestion

1. Download only after access terms and source-rights review.
2. Record SHA-256 for each source file and dataset snapshot commit.
3. Inspect at least 200 stratified examples, including short/long text, source classes, script variants, and mixed-language samples.
4. Measure Azerbaijani-specific letters, Latin/Cyrillic script mix, Turkish/Russian contamination, malformed encoding, duplicate and near-duplicate rates, sentence length, and conversational markers.
5. Manually label the sample as formal prose, conversational, educational, news, legal, mixed-language, or other.
6. Check PII and copyrighted third-party excerpts; quarantine uncertain rows.
7. Preserve source-level metadata and attribution; never collapse multiple origins into one generic license.
8. Only then request rights approval and independent language-quality review.

## Stage 2 exit criteria

Stage 2 is **not complete** until:
- at least one substantial natural-language source has a traceable, approved commercial-compatible rights basis;
- the exact revision and source files are pinned and hashed;
- a reproducible language-quality report and manual sample exist;
- formal/conversational/mixed-language proportions are measured from reviewed data;
- all records retain provenance and pass the existing corpus admission gates.

Until then, no model weights or tokenizer are trained on these candidates.

## External evidence checked — 2026-12-28

- Az-MCQ dataset card: https://huggingface.co/datasets/allmalab/az-multiple-choice-questions
- CB-MCQ / Azerbaijani MCQ paper: https://aclanthology.org/2024.sigturk-1.2.pdf
- AzBench dataset card and pinned snapshot: https://huggingface.co/datasets/aghasalim/azbench
- INCLUDE dataset card: https://huggingface.co/datasets/CohereLabs/include-base-44
- INCLUDE paper and collection methodology: https://arxiv.org/abs/2411.19799
- TUMLU-mini dataset card: https://huggingface.co/datasets/jafarisbarov/TUMLU-mini
- TUMLU paper and Azerbaijani quality discussion: https://arxiv.org/abs/2502.11020

The review records what the cards and papers claim; it does not independently establish that every upstream exam, book, or website owner authorized commercial redistribution. That remains the explicit rights-review question.
