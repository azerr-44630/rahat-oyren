# Rahat AI Learning Engine v0.1

## Purpose

The first independent learning-engine component is a small, deterministic kernel
for evaluating candidate claims, comparing actions by expected utility, and
keeping an auditable knowledge lifecycle. It is separate from the production
chat route and does not modify model weights.

## Probability model

For a claim with prior probability P(H), each independently verified evidence
item contributes a likelihood ratio:

    Posterior odds = Prior odds * product(likelihood ratios)

The implementation uses log-odds to remain numerically stable. A likelihood
ratio above 1 supports the claim; below 1 refutes it; 1 is neutral.

Important constraints:

- An LLM's self-reported confidence is not verified evidence.
- Similarity scores are retrieval signals, not truth probabilities.
- Evidence from the same independence group is counted once to avoid
  multiplying copied or correlated claims.
- Likelihood ratios must be calibrated against a held-out evaluation set
  before they are used in a production decision.
- Default activation thresholds are provisional engineering defaults, not
  scientifically calibrated confidence levels.

## Knowledge lifecycle

Candidate claims move through proposed, active, disputed, rejected, and
superseded states. A rejected claim is excluded from active use but retained
for audit and correction history; it is not silently erased. Only strongly
supported claims are activated by the current policy.

Every status change appends an immutable transition event containing the prior
and new status, posterior estimate, evidence IDs, and a UTC timestamp.
Re-evaluation may move a rejected claim back to active only when the new
evaluation is strongly supported; the rejection event remains in the history.
Reapplying an evaluation without a status change does not create duplicate
transition events.

## Decision model

Candidate actions are ranked by expected utility:

    EU(action) = P(success | action) * reward
                 - P(failure | action) * failure_cost

The engine abstains when no action exceeds the configured abstention utility.
Utility values must be defined for the task; they are not universal constants.

## What this is not

This module is not consciousness, unrestricted autonomous learning, or a
complete reasoning LLM. It does not train a Transformer, infer truth from
unverified text, expose private chain-of-thought, or autonomously rewrite code.
The next stages are a trusted evidence-adapter layer, a source/licence-aware
corpus pipeline, tokenizer/model training, held-out evaluation, and controlled
promotion of reviewed knowledge.

## Test

Run from repository root:

    pytest backend/tests/test_rahat_ai_learning_engine.py
