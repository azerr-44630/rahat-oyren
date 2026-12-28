# Rahat AI — Synthetic teaching seed v0.1

## Status

This is a **draft synthetic-data seed**, not a verified training corpus.

- Language: Azerbaijani
- Grade/subject/topic: Grade 5 mathematics — ordinary fractions
- Records: 20 original teacher–student dialogue examples
- Intended uses: inspect teaching tone, misconception diagnosis, gentle correction, clarification, checking understanding, source honesty, and multi-turn context retention.
- Rights status: `pending_review`
- SPDX license: deliberately unset (`null`)
- Content review: `pending_review`
- Curriculum alignment: `provisional_not_verified`
- Split: not assigned
- Training eligibility: **false**

## Important safeguards

1. Do not copy this file into a verified corpus export.
2. Do not assign an SPDX license or mark the examples verified automatically.
3. Review rights/terms for the generated material before any commercial-use inclusion.
4. Have a mathematics teacher independently check every calculation, explanation, misconception, and age appropriateness.
5. Check curriculum alignment against an authoritative, rights-cleared curriculum source.
6. Only after those checks, create reviewed corpus records through the existing teacher-collection and corpus-audit workflow. Keep synthetic data identifiable as synthetic.

## Scope

The 20 examples cover fraction parts, equivalent fractions, comparing, adding/subtracting, fractions of quantities, mixed numbers, common misconceptions, supportive correction, clarification, evidence honesty, and dialogue context. They are a starting set for review—not sufficient data to train a capable language model.

## Provisional curriculum map

Per-record references were checked against the 2024 ARTİ mathematics curriculum. The seed includes prerequisite skills from earlier grades where that is the more accurate mapping:
- `3-1.3.1` — fraction as a part of a whole; numerator/denominator and models;
- `3-1.3.3` — finding a fraction of a quantity;
- `4-1.3.1` — equivalent fractions;
- `5-1.3.1` — fraction as division and mixed-number concepts;
- `5-1.3.2` — comparing fractions and mixed numbers;
- `5-1.3.3` — addition and subtraction of natural numbers, fractions, and mixed numbers.

The official `5-1.3.4` standard covers multiplication/division of natural numbers, fractions and mixed numbers, but this 20-record seed does **not** yet contain a matching example. It is recorded as not covered rather than falsely mapped. Records SYN-G5-FR-015 and 018 are pedagogical/epistemic examples with no direct curriculum code.

The `follow_up_expected` field is the expected response to the follow-up question, not the answer to the initial student question. This is a provisional topic map only. It is not a teacher's curriculum sign-off and does not clear the source's reuse rights. Teacher review remains pending.

## Teacher review worksheet

Use `grade5_fractions_teacher_review_v0.1.csv` to review each record independently. Score mathematics correctness, explanation clarity, age appropriateness, natural Azerbaijani, misconception diagnosis, and context handling from 0–5. Record reviewer identity, timezone-aware review date, notes, and a final `approve`, `revise`, or `reject` decision. The worksheet starts with every decision set to `pending`; do not change the dataset's review status until a qualified teacher has completed and signed off the review.

## Validation performed

The JSON structure, record count (20), unique IDs, required fields, and the safeguards above were checked before committing. This is structural validation only; it is not a mathematics-teacher review or legal clearance.
