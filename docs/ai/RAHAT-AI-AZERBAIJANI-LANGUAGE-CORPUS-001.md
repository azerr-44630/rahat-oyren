# Rahat AI — Azerbaijani language corpus review v0.1

**Review date:** 2026-12-28  
**Workstream:** Azerbaijani language competence (separate from teaching data)  
**Decision:** No third-party corpus is approved for ingestion or training in this review.

## Goal

Build a broad Azerbaijani language foundation that covers formal prose, everyday dialogue, colloquial wording, spelling variation, morphology, follow-up questions, incomplete utterances, corrections, and multi-turn references. A large text collection is not automatically a conversational corpus.

## Candidate review

| Candidate | Publicly stated size | Declared license | Current decision | Why |
|---|---:|---|---|---|
| LocalDoc/AzTC-full | 4,404,338 rows | CC BY 4.0 | rights_pending | Source labels are present, but underlying rights are not demonstrated per source. Dataset preview includes ANL material; obtain source-level permission and attribution evidence. |
| LocalDoc/azerbaijani-pretrain-corpus | 6,931,898 docs | CC BY 4.0 | rights_pending | README explicitly merges AzTC-full and OSCAR-derived web data; parent-license compatibility is unresolved, near-duplicates remain, and no PII removal is applied. |
| az-llm/az_instruct_qa-v1.0 | 6,821 rows | CC BY 4.0 claim | rights_pending | Useful instruction structure, but upstream context/answer provenance and authorship are unclear. |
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
| E-Qanun.az official Azerbaijani legal acts | 50,000+ documents in database | Article 7 copyright exclusion for official documents | rights_pending | High-priority formal-language source; individually verify issuing body, act/version, privacy, and database terms. Not conversational data. |\n| Baku Comix — Urban Multilingual Signage and Speech | 99 entries, 94 processed, 2,500+ words | CC BY 4.0 claim | rights_pending | One native Baku speaker plus selected teaching audio; small and multilingual. Raw examples expose GPS/EXIF and phone numbers; viewer schema currently fails. Only consider a fully sanitized qualitative sample. |\n| Google FLEURS Azerbaijani | 1,032 train / 198 validation / 264 test at pinned revision | CC BY 4.0 | rights_pending | Scripted read speech, not spontaneous dialogue; check FLORES prompt source terms and keep validation/test held out. |

Dataset cards are discovery evidence, not a legal opinion. Every rights_pending source remains outside tokenizer training, model training, verified export, and synthetic-example generation until rights review is complete.

## Key findings

1. There is no currently verified, permissively licensed large conversational Azerbaijani dataset in this review. Baku Comix is a small qualitative candidate, but it is not representative and contains location/phone metadata that must be stripped.
2. Google FLEURS offers a pinned CC BY 4.0 Azerbaijani speech/transcript subset, but it is scripted read speech, not spontaneous conversation; its text prompts derive from FLORES and require source-credit checks., but its own README says it is for research and not commercial gain; it also withholds source identities. Its repository's Apache-2.0 code license must not be mistaken for a dataset license.
3. azcorpus_v0 is a substantial candidate by volume of about one million words, but the public announcement does not establish commercial reuse permission.
4. azGLOBE is a newly announced balanced written corpus, but they do not teach the model how children actually speak or how a teacher should respond.
5. Large general-language corpora can help with language modelling a source field and approximately 4.4M rows. A preview includes ANL as a source label. That is useful provenance metadata, but it is not a source license or proof that every book/article may be adapted for model training.
6. The AzTC-full card reports its parent sources are AzTC-full and an OSCAR-derived web corpus; it also explicitly notes no PII removal and remaining near-duplicates. Keep both portions quarantined until source-specific checks pass.
7. The merged LocalDoc pretraining README says from the main corpus under the project's commercial-compatible-source policy.
8. CC BY-NC, CC BY-NC-ND, and CC BY-NC-SA sources are excluded\n9. ShareAlike sources are not automatically treated as forbidden, but require a documented legal compatibility decision before model training or weight distribution.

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