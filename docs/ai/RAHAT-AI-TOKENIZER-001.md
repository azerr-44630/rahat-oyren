# Rahat AI Tokenizer and Measurement v1

## Scope

Tokenizer training and measurement are an offline training concern. The
FastAPI runtime does not install the optional tokenizer-training dependency.
This stage creates a configurable BPE training utility and a measurement
harness; it does not select a final vocabulary size or context window.

## Data gate

Both training and measurement require a corpus JSONL export whose sidecar
manifest passes `verify_export`. The export must contain only verified
records. Tokenizer training uses only the `train` split. Validation and test
splits are never fed to the tokenizer trainer.

The currently available working curriculum/question files are not automatically
eligible training data. A dataset with unresolved commercial rights, mixed
official-exam content, or missing source provenance must not be passed through
the verified-only export gate.

## Configurable BPE training

Install optional tooling:

    python -m pip install -r training/requirements.txt

Train with a measured candidate vocabulary size:

    PYTHONPATH=backend python -m training.rahat_ai.tokenizer.train_cli \
      --dataset path/to/verified-corpus.jsonl \
      --output-dir artifacts/tokenizer-v1 \
      --vocab-size <candidate> \
      --min-frequency 2

The trainer uses BPE, Unicode NFC, and Metaspace pre-tokenization. It preserves
original corpus text and uses only verified `train` records. The output includes
`tokenizer.json` and a manifest linking tokenizer hash, corpus hash, library
version, requested/actual vocabulary size, and training record count.

Vocabulary size is mandatory and supplied by the experiment operator; no
8,000-token or other fixed vocabulary is assumed. The tokenizer is not
considered final until its evaluation report is reviewed.

## Measurement

For each split, the measurement tool reports record/token counts, unknown-token
rate (when the tokenizer has an explicit UNK token), and length percentiles
(min, max, mean, p50, p90, p95, p99). Candidate context limits are supplied as
parameters; the report gives truncated-record rate and token-loss rate for
each candidate.

    PYTHONPATH=backend python -m training.rahat_ai.tokenizer.measure \
      --dataset path/to/verified-corpus.jsonl \
      --tokenizer artifacts/tokenizer-v1/tokenizer.json \
      --output artifacts/tokenizer-v1/measurement.json \
      --max-tokens <candidate-a> <candidate-b>

Do not infer the final context limit from the tokenizer's training settings.
Select vocabulary and context only after measuring the approved corpus and
reviewing validation/test distributions.

## Reproducibility

The tokenizer manifest records the corpus export SHA-256 and tokenizer SHA-256.
Measurement reports repeat both hashes. Changing the corpus, tokenizer
configuration, or training dependency version creates a new artifact version.

## Current limitation

No processed, commercially cleared Azerbaijani teaching corpus is currently
available to run a production tokenizer experiment. The Azerbaijani Wikipedia
dump's CC BY-SA obligations and model-weight implications remain unresolved;
unlicensed official exam/curriculum text is excluded. The tooling can be
tested with synthetic fixtures, but no real tokenizer or vocabulary-size
recommendation should be claimed until an approved verified export exists.


## Dataset source readiness notes

- `allmalab/az-multiple-choice-questions` is a promising Azerbaijani school-question
  candidate: its Hugging Face card declares Apache-2.0 and 22 subjects. The
  repository is gated and requires accepting a condition to share contact
  information; no files have been downloaded or ingested by this project.
  Access and source provenance must be reviewed before use.
- `allmalab/DOLLMA` declares CC-BY-NC-SA-4.0 and is excluded from the
  commercial-use training corpus unless separate permission changes that status.
- `allmalab/azwiki` declares CC-BY-SA-3.0 and is gated; it is not a substitute
  for the separate Wikipedia dump review or model-weight licensing decision.

These are source-readiness notes, not an approval to ingest any of the datasets.
