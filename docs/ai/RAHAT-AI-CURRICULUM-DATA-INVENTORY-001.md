# Rahat AI — Curriculum data inventory and readiness audit v0.1

**Review date:** 2026-12-28  
**Scope:** existing master, Grade 4–7 working package, and Grade 7–11 working extraction  
**Decision:** none of these packages is approved as a verified training corpus.

## 1. Master curriculum draft

Library file: rahat_oyren_az_kurikulum_dataset.json

- 19 subjects
- 142 subject-grade records
- 436 units
- 1,432 topics
- 225 sample assignments
- 225 sample KSQ questions
- 37 source URLs across subject-level records

Critical issue: the master JSON does not contain a source-license review or commercial-clearance decision at the root, and the topic/question records do not have a verified item-level link to a specific official standard, source page, or source version. The content provenance note says it is derived from a Gemini-generated draft and does not evidence source-by-source derivation. Treat it as an unverified draft, not as official curriculum data.

## 2. Grade 4–7 working package

Library file: RO_Grade_4_7_dataset_working.json

- Status: WORKING_EXTRACTION_NOT_PRODUCTION_APPROVED
- 18 subjects across grades 4, 5, 6, and 7
- 162 units and 534 topics
- 81 assignments and 81 sample KSQ questions
- 52 grade records carry QUICK_REVIEW_REQUIRED
- Quick audit screened all 81 sample KSQ answers and records three clear/likely corrections made in the working copy:
  - Grade 7 Physics: mechanical work was corrected from 1500 C to 1500 J (300 N × 5 m).
  - Grade 7 Mathematics: the adjacent-angle question was narrowed to adjacent angles on a straight line before asserting 180°.
  - Grade 6 Azerbaijani: the noun phrase after “bir çox” was corrected from “bir çox kitablar” to “bir çox kitab”.

The quick audit explicitly says commercial clearance is not established. At least one checked TRIMS textbook is CC BY-NC-SA 4.0, and ARTİ/e-textbook sources had no explicit commercial reuse license established. This package is not cleared for commercial training or product content.

## 3. Grade 7–11 working extraction

Library files: RO_VII_XI_working_extract.json, RO_VII_XI_official_source_register.csv, RO_VII_XI_grade_coverage_matrix.csv, and RO_VII_XI_rights_and_coverage_audit.md.

- Scope: grades 7–11; 18 active subject groups, with Nature correctly excluded as a Grade V–VI subject.
- 78 grade records including two empty Life Skills placeholders.
- 76 grade records contain draft content: 234 units, 764 topics, 121 assignments, and 121 sample KSQ questions.
- All 76 populated records remain UNVERIFIED_DRAFT, official_standard_verification=NOT_DONE, and commercial_reuse_status=NOT_CLEARED.
- Life Skills grades VIII–IX are missing from the source master; the extraction adds empty placeholders only.
- Russian language is merged across foreign-language, second-foreign-language, and Russian-sector tracks.
- Azerbaijani language and Literature are not fully separated for Russian-sector tracks.
- Grade rollout of newer 2024/2025 curricula must be mapped by subject and grade; do not apply a new curriculum to every grade just because a new PDF exists.

The source register contains 44 entries: 32 with no established license, 8 CC BY 3.0, 3 with an OpenStax license conflict, and 1 educational-purposes-only source. Five Siyavula ePUB sources are listed as commercial reuse allowed with attribution; they are South African CAPS supplementary materials, not substitutes for the Azerbaijani curriculum. Three additional Siyavula files are provisional pending exact file-metadata checks. No ARTİ curriculum PDF in this audit has an established commercial reuse license.

## 4. Current official curriculum versioning rule

Maintain a subject × grade × track × curriculum-version matrix. Examples already identified in the source audit:
- Azerbaijani language: the improved 2025 curriculum is currently applied in grades I–V; grades VI–XI use the 2013 curriculum unless an official rollout notice changes that.
- Mathematics: the improved 2024 curriculum is currently applied in grades I–V; grades VI–XI use the legacy curriculum in the current ARTİ application notes.
- Physics: the newer curriculum is applied in Grade VII; grades VIII–XI remain on the 2013 curriculum in the cited application notes.
- Chemistry and Biology: the 2024 improved curriculum is applied in Grade VII; grades VIII–XI remain on the 2013 curriculum in the cited application notes.
- Geography: the 2025 improved curriculum is currently applied in Grade VI; grades VII–XI remain on the legacy version in the current matrix.

These are version/coverage notes, not permission to copy the curriculum text into a training dataset. Use the official documents as alignment references only until reuse rights are separately established.

## 5. Stage 4 admission rules

Before any curriculum content can enter a verified corpus:
1. Resolve the exact curriculum version and grade rollout from the official ARTİ index.
2. Separate language-of-instruction and foreign-language tracks.
3. Give every learning outcome/topic a standard_id, grade, subject_id, track_id, curriculum_version, official source URL, source page/section, and verification status.
4. Do not copy substantial protected curriculum or textbook text without a clear commercial license or written permission.
5. Write original explanations and practice questions independently; label authorship and provenance.
6. Independently verify every answer, unit, diagram, and rubric; subject experts must sign off.
7. Keep unverified records and quick-review-only records outside the verified export.

## 6. Decision

- Master curriculum JSON: QUARANTINED_UNVERIFIED.
- Grade 4–7 working package: QUICK_REVIEW_ONLY; rights not cleared.
- Grade 7–11 working extraction: UNVERIFIED_DRAFT; rights not cleared; two subject-grade content gaps and track separation work remain.
- No curriculum package is eligible for tokenizer fitting, model training, or production student-facing factual answers until the relevant content and rights gates pass.

## 7. Immediate work sequence

1. Fix Grade 7–11 subject-track separation and fill Life Skills VIII–IX only from the correct official standards.
2. Map Grade 4–7 and 7–11 content to exact official standards and rollout versions.
3. Create original content rather than copying unlicensed textbooks or curriculum text.
4. Conduct independent subject-expert answer review and preserve reviewer/audit metadata.
5. Export only rights-approved and fully verified records through the existing corpus admission gate.