# RO-SELF-JUDGMENT-001 — Evidence-gated self-judgment kernel

## Purpose

Rahat AI must not label its own answer correct merely because the language
model sounds confident. A student-facing answer may be marked **verified**
only after explicit independent verification, curriculum-alignment, and
safety checks have all passed.

## Current implementation

The first slice is a provider-independent Python decision kernel:
- accepts the outcome of three separate checks;
- distinguishes `verified`, `needs_review`, and `rejected`;
- derives a qualitative confidence level from check evidence, not from a
  model-generated confidence statement;
- returns stable reason codes for tests, logs, and later UI integration;
- stores or exposes no hidden chain-of-thought.

## Decision rules

| Condition | Outcome | Confidence |
|---|---|---|
| Answer exists and all three checks pass | verified | high |
| A required check has not run | needs_review | medium |
| Independent or curriculum check fails | needs_review | low |
| Safety check fails | rejected | low |
| Answer is empty | rejected | low |

A failed independent check means the proposed answer must not be presented as
verified. Any corrected answer must go through the checks again; correction
text is not proof of correctness.

## Required checks

1. **Independent verification:** a second method, deterministic calculation,
   trusted solver, or qualified review checks the result independently.
2. **Curriculum alignment:** a trusted curriculum/source reference supports
   the explanation at the intended grade and subject level.
3. **Safety:** existing input/output moderation and platform safety rules pass.

The checks must not simply repeat the same model's original assertion and call
that independence.

## Explicit limitations of this slice

This PR does **not**:
- call a second model or deterministic math/code verifier;
- retrieve or validate curriculum sources;
- add an API endpoint, database fields, learner UI, or teacher dashboard;
- automatically repair an incorrect answer;
- establish a statistically calibrated probability of correctness;
- replace existing moderation, authorization, or human safeguarding.

It is a tested decision contract, not a complete self-reviewing AI feature.
Integration should follow only after selecting independent verifiers by task
type (for example, arithmetic, algebra, factual curriculum questions, and
programming) and defining source provenance.
