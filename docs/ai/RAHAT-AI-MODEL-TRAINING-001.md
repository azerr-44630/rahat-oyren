# Rahat AI Neural Model Training v1

## Scope

This stage adds a small, configurable decoder-only causal language model and
an offline training/evaluation loop. It is a first trainable neural baseline,
not a claim of production-level Azerbaijani language competence or reasoning.

## Data and tokenizer gates

Training requires:
- a corpus JSONL export whose audit manifest passes `verify_export`;
- every record in that export is `verified`;
- leakage and duplicate validation passes;
- a tokenizer whose manifest hash matches that exact corpus export.

Only the `train` split updates model weights. The `validation` split selects
the best checkpoint. The `test` split is evaluated only after checkpoint
selection. The split/group leakage checks from the corpus contract remain
mandatory.

## Configurable architecture

The model is a decoder-only Transformer with causal self-attention, token and
position embeddings, feed-forward blocks, and a tied language-model head.
Architecture and context values are explicit parameters:

- `d_model`, `n_heads`, `n_layers`;
- `max_seq_len` (no assumed 512-token context);
- `epochs`, `batch_size`, learning rate, dropout, weight decay, seed, device.

Vocabulary size is read from the tokenizer artifact, not hardcoded. The
trainer requires `[PAD]`, `[BOS]`, and `[EOS]` tokens. It preserves original
record text and adds prompt/answer separators only in the training view.

## Install and run

    python -m pip install -r training/requirements.txt
    python -m pip install -r training/model-requirements.txt

    PYTHONPATH=backend python -m training.rahat_ai.modeling.cli \
      --dataset path/to/verified-corpus.jsonl \
      --tokenizer artifacts/tokenizer-v1/tokenizer.json \
      --output-dir artifacts/model-v1 \
      --d-model <dimension> \
      --n-heads <heads> \
      --n-layers <layers> \
      --max-seq-len <context-limit> \
      --epochs <epochs> \
      --batch-size <batch-size>

## Outputs

- `best_checkpoint.pt`: checkpoint selected by lowest validation loss;
- `training_history.json`: train/validation loss and token metrics by epoch;
- `test_error_analysis.json`: worst test records by mean token loss and accuracy;
- `model_manifest.json`: checkpoint, dataset, corpus-manifest, tokenizer, and
  tokenizer-manifest SHA-256 links, config, split counts, validation/test
  metrics, PyTorch version, device, and creation time.

`verify_model_artifact` rechecks these links before a checkpoint is used.

## Evaluation boundary

A smoke-trained checkpoint on synthetic CI fixtures proves that the training
loop works; it is not a useful production model and must never be presented as
a trained Rahat AI teaching model. A real checkpoint can be trained only after
a sufficiently large, source-cleared Azerbaijani teaching corpus has passed
human review and verified-only export. One lesson block is an end-to-end
pipeline test, not enough data to assess model quality.
