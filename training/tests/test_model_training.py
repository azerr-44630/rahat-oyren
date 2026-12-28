import math

import pytest
import torch

from app.services.rahat_ai.corpus.schema import OriginType, SourceRightsStatus

from app.services.rahat_ai.corpus import (
    CorpusRecord,
    LicenseRef,
    ReviewAudit,
    ReviewStatus,
    SourceType,
    export_verified_jsonl,
)
from training.rahat_ai.tokenizer.train import train_bpe_tokenizer
from app.services.rahat_ai.local_inference import load_verified_local_model
from training.rahat_ai.modeling import (
    ModelTrainingConfig,
    ModelTrainingError,
    TinyCausalLM,
    TinyCausalLMConfig,
    train_language_model,
    verify_model_artifact,
)


def _verified(record_id, split, prompt, target):
    return CorpusRecord(
        record_id=record_id,
        prompt=prompt,
        target=target,
        source_id=f"source-{record_id}",
        topic_id="fractions",
        lesson_id=f"lesson-{split}",
        group_id=f"group-{split}",
        split=split,
        source_type=SourceType.HUMAN,
        license=LicenseRef("CC-BY-4.0", "4.0"),
        review=ReviewAudit(
            status=ReviewStatus.VERIFIED,
            audited_by="teacher-reviewer",
            audited_at="2026-12-27T12:00:00+04:00",
            audit_method="human",
            audit_reference=f"audit-{record_id}",
        ),
        origin_type=OriginType.ORIGINAL_AUTHORED,
        source_rights_status=SourceRightsStatus.VERIFIED,
        license_note="Synthetic test fixture authored in-repository; rights status is test-only.",
        authorship_note="Original synthetic test prompt and answer; not production training data.",
        reviewed_by="test-rights-reviewer",
        reviewed_at="2026-12-27T12:05:00+04:00",
    )


def _dataset(tmp_path, include_validation=True, include_test=True):
    rows = [
        _verified("train-1", "train", "1/2 ilə 1/2-ni topla", "Nəticə 1-dir."),
        _verified("train-2", "train", "1/3 ilə 1/3-ni topla", "Nəticə 2/3-dür."),
        _verified("train-3", "train", "1/4 ilə 1/4-ni topla", "Nəticə 1/2-dir."),
    ]
    if include_validation:
        rows.append(_verified("validation-1", "validation", "2/5 ilə 1/5-ni topla", "Nəticə 3/5-dir."))
    if include_test:
        rows.append(_verified("test-1", "test", "1/6 ilə 2/6-nı topla", "Nəticə 1/2-dir."))
    dataset = tmp_path / "verified.jsonl"
    export_verified_jsonl(rows, dataset, auditor="model-smoke-test")
    tokenizer_dir = tmp_path / "tokenizer"
    train_bpe_tokenizer(dataset, tokenizer_dir, vocab_size=96, min_frequency=1)
    return dataset, tokenizer_dir / "tokenizer.json"


def _config(**overrides):
    values = {
        "d_model": 16,
        "n_heads": 2,
        "n_layers": 1,
        "max_seq_len": 16,
        "epochs": 1,
        "batch_size": 2,
        "learning_rate": 0.001,
        "dropout": 0.0,
        "device": "cpu",
    }
    values.update(overrides)
    return ModelTrainingConfig(**values)


def test_tiny_causal_lm_forward_shape_and_context_guard():
    model = TinyCausalLM(
        TinyCausalLMConfig(
            vocab_size=32,
            d_model=16,
            n_heads=2,
            n_layers=1,
            max_seq_len=8,
            pad_token_id=0,
            dropout=0.0,
        )
    )
    logits = model(torch.tensor([[1, 2, 3], [4, 5, 6]], dtype=torch.long))
    assert tuple(logits.shape) == (2, 3, 32)
    model.eval()
    first = model(torch.tensor([[1, 2, 3]], dtype=torch.long))
    changed_future = model(torch.tensor([[1, 9, 8]], dtype=torch.long))
    assert torch.allclose(first[:, 0, :], changed_future[:, 0, :], atol=1e-6)
    generated = model.generate(
        torch.tensor([[1, 2]], dtype=torch.long),
        max_new_tokens=3,
        eos_token_id=3,
    )
    assert 3 <= generated.shape[1] <= 5
    with pytest.raises(ValueError, match="context limitini"):
        model(torch.ones((1, 9), dtype=torch.long))


def test_model_config_rejects_incompatible_dimensions():
    with pytest.raises(ValueError, match="tam bölünməlidir"):
        TinyCausalLMConfig(
            vocab_size=32,
            d_model=15,
            n_heads=2,
            n_layers=1,
            max_seq_len=8,
            pad_token_id=0,
        ).validate()


def test_training_config_rejects_invalid_context_and_learning_rate():
    with pytest.raises(ModelTrainingError, match="max_seq_len"):
        _config(max_seq_len=1).validate()
    with pytest.raises(ModelTrainingError, match="learning_rate"):
        _config(learning_rate=0).validate()


def test_verified_corpus_trains_model_and_writes_linked_checkpoint(tmp_path):
    dataset, tokenizer = _dataset(tmp_path)
    output = tmp_path / "model-v1"
    manifest = train_language_model(dataset, tokenizer, output, _config())

    assert manifest["architecture"] == "TinyCausalLM"
    assert manifest["train_record_count"] == 3
    assert manifest["validation_record_count"] == 1
    assert manifest["test_record_count"] == 1
    assert manifest["best_epoch"] == 1
    assert manifest["parameter_count"] > 0
    assert math.isfinite(manifest["best_validation_loss"])
    assert math.isfinite(manifest["test_metrics"]["loss"])
    assert 0 <= manifest["test_metrics"]["token_accuracy"] <= 1
    assert manifest["dataset_sha256"]
    assert manifest["tokenizer_sha256"]
    assert (output / "best_checkpoint.pt").exists()
    assert (output / "training_history.json").exists()
    assert (output / "test_error_analysis.json").exists()
    assert verify_model_artifact(output, dataset, tokenizer) == manifest
    runtime = load_verified_local_model(
        dataset_path=dataset,
        tokenizer_path=tokenizer,
        model_dir=output,
        device_name="cpu",
    )
    assert runtime.model.config.max_seq_len == 16
    assert runtime.tokenizer_manifest["dataset_sha256"] == manifest["dataset_sha256"]
    assert load_verified_local_model(
        dataset_path=dataset,
        tokenizer_path=tokenizer,
        model_dir=output,
        device_name="cpu",
    ) is runtime


def test_training_requires_train_validation_and_test_splits(tmp_path):
    dataset, tokenizer = _dataset(tmp_path, include_validation=False)
    with pytest.raises(ModelTrainingError, match="validation split boşdur"):
        train_language_model(dataset, tokenizer, tmp_path / "no-validation", _config())


def test_model_manifest_detects_checkpoint_tampering(tmp_path):
    dataset, tokenizer = _dataset(tmp_path)
    output = tmp_path / "model-tamper"
    train_language_model(dataset, tokenizer, output, _config())
    checkpoint = output / "best_checkpoint.pt"
    checkpoint.write_bytes(checkpoint.read_bytes() + b" ")
    with pytest.raises(ModelTrainingError, match="checkpoint SHA-256"):
        verify_model_artifact(output, dataset, tokenizer)
