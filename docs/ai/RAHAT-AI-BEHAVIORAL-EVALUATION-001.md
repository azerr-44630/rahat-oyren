# Rahat AI behavioral evaluation runner v0.1

## Purpose

This package evaluates saved model responses against a fixed held-out benchmark. It does not call a model provider, generate responses, tune prompts, or update model weights.

## Safety contract

- The benchmark must declare top-level `split: evaluation_only` and `training_eligible: false`.
- Any case-level split, if present, must also be `evaluation_only`.
- Case IDs must be unique; deterministic cases must include an expected answer.
- Response rows must reference known case IDs and carry a run ID, model ID, and model version.
- Duplicate response IDs, unknown IDs, mixed model runs, malformed JSON, and duplicate JSON keys are rejected.
- Human-review and teacher-rubric cases remain pending; the runner never converts them into automatic passes.
- Literal answer checks are screening signals only and do not establish explanation correctness or teaching quality.
- Keep benchmark files out of corpus ingestion, tokenizer training, prompt tuning, and synthetic-data generation.

## Response JSONL format

One response per line:

```json
{"case_id":"EVAL-AZ-010","response":"18 şagird","run_id":"pilot-001","model_id":"rahat-small","model_version":"0.1.0"}
```

## Run

```bash
python -m training.rahat_ai.evaluation.cli \
  --benchmark training/evaluation/behavioral/rahat_ai_teacher_eval_v0.1.json \
  --responses artifacts/evaluation/model_responses.jsonl \
  --output artifacts/evaluation/report.json
```

The output records benchmark/response SHA-256 hashes, missing responses, deterministic literal checks, and the outstanding human-review count. It does not certify model quality.
