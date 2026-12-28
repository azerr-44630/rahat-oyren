from app.services.rahat_ai.corpus.schema import OriginType, SourceRightsStatus

from app.services.rahat_ai.corpus import (
    LicenseRef,
    ReviewAudit,
    ReviewStatus,
    SourceType,
    CorpusRecord,
    export_verified_jsonl,
)
from training.rahat_ai.tokenizer.metrics import measure_exported_corpus
from training.rahat_ai.tokenizer.train import train_bpe_tokenizer


def _verified(record_id, split, prompt, target):
    return CorpusRecord(
        record_id=record_id,
        prompt=prompt,
        target=target,
        source_id=f"source-{record_id}",
        topic_id="math",
        lesson_id=f"lesson-{record_id}",
        group_id=f"group-{record_id}",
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


def test_bpe_training_and_measurement_smoke(tmp_path):
    dataset = tmp_path / "verified.jsonl"
    export_verified_jsonl(
        [
            _verified("train-1", "train", "2 üstəgəl 2 neçədir?", "Cavab 4-dür."),
            _verified("validation-1", "validation", "3 üstəgəl 2 neçədir?", "Cavab 5-dir."),
            _verified("test-1", "test", "4 üstəgəl 2 neçədir?", "Cavab 6-dır."),
        ],
        dataset,
        auditor="tokenizer-smoke-test",
    )

    output_dir = tmp_path / "tokenizer-v1"
    manifest = train_bpe_tokenizer(
        dataset,
        output_dir,
        vocab_size=48,
        min_frequency=1,
    )

    assert manifest["training_record_count"] == 1
    assert manifest["training_split"] == "train"
    assert manifest["actual_vocab_size"] > 4
    assert manifest["dataset_sha256"]
    assert manifest["corpus_manifest_sha256"]
    assert (output_dir / "tokenizer.json").exists()
    assert (output_dir / "tokenizer_manifest.json").exists()

    report = measure_exported_corpus(
        dataset,
        output_dir / "tokenizer.json",
        max_tokens=[8, 16],
    )
    assert report["record_count"] == 3
    assert report["dataset_sha256"] == manifest["dataset_sha256"]
    assert report["tokenizer_sha256"] == manifest["tokenizer_sha256"]
    assert set(report["by_split"]) == {"train", "validation", "test"}
    assert "8" in report["truncation"]
    assert "16" in report["truncation"]


def test_measurement_rejects_tokenizer_from_different_or_tampered_artifact(tmp_path):
    import pytest
    from app.services.rahat_ai.corpus import export_verified_jsonl
    from training.rahat_ai.tokenizer.metrics import measure_exported_corpus
    from training.rahat_ai.tokenizer.train import train_bpe_tokenizer

    dataset = tmp_path / "verified.jsonl"
    export_verified_jsonl(
        [
            _verified("train-2", "train", "Riyaziyyat sualı", "Cavab"),
            _verified("validation-2", "validation", "Başqa sual", "Başqa cavab"),
        ],
        dataset,
        auditor="tokenizer-integrity-test",
    )
    output = tmp_path / "tokenizer"
    train_bpe_tokenizer(dataset, output, vocab_size=48, min_frequency=1)
    tokenizer_file = output / "tokenizer.json"
    tokenizer_file.write_bytes(tokenizer_file.read_bytes() + b" ")
    with pytest.raises(ValueError, match="tokenizer SHA-256"):
        measure_exported_corpus(dataset, tokenizer_file)
