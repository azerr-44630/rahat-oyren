from types import SimpleNamespace

from app.services.rahat_ai.corpus.schema import OriginType, SourceRightsStatus

from app.services.rahat_ai.corpus import (
    CorpusRecord,
    LicenseRef,
    ReviewAudit,
    ReviewStatus,
    SourceType,
    export_verified_jsonl,
)
from app.services.rahat_ai.routing import generate_routed_tutor_answer
from training.rahat_ai.modeling import ModelTrainingConfig, train_language_model
from training.rahat_ai.tokenizer.train import train_bpe_tokenizer


def _record(record_id, split, prompt, target):
    return CorpusRecord(
        record_id=record_id,
        prompt=prompt,
        target=target,
        source_id=f"source-{record_id}",
        topic_id="multiplication",
        language="az",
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
            audit_reference=f"review-{record_id}",
        ),
        origin_type=OriginType.ORIGINAL_AUTHORED,
        source_rights_status=SourceRightsStatus.VERIFIED,
        license_note="Synthetic test fixture authored in-repository; rights status is test-only.",
        authorship_note="Original synthetic test prompt and answer; not production training data.",
        reviewed_by="test-rights-reviewer",
        reviewed_at="2026-12-27T12:05:00+04:00",
        curriculum_ref={
            "grade_level": 4,
            "subject_code": "az-math",
            "standard_code": "4-1.3.1",
            "source_reference": "https://www.arti.edu.az/wp-content/uploads/2024/11/T%C9%99kmill%C9%99sdirilmis-riyaziyyat-f%C9%99nn-kurikulumu-2024-1.pdf",
            "source_revision": "ARTI-2024-02-22",
            "status": "verified",
            "reviewed_by": "test-curriculum-reviewer",
            "reviewed_at": "2026-12-27T12:10:00+04:00",
        },
    )


def test_small_verified_corpus_runs_through_train_rag_probability_and_route(
    tmp_path, monkeypatch
):
    dataset = tmp_path / "multiplication.jsonl"
    export_verified_jsonl(
        [
            _record("train-mul-1", "train", "2 × 3 neçə edir?", "2 × 3 = 6."),
            _record("validation-mul-1", "validation", "3 × 3 neçə edir?", "3 × 3 = 9."),
            _record("test-mul-1", "test", "4 × 3 neçə edir?", "4 × 3 = 12."),
        ],
        dataset,
        auditor="e2e-teacher-review",
    )
    tokenizer_dir = tmp_path / "tokenizer"
    train_bpe_tokenizer(dataset, tokenizer_dir, vocab_size=64, min_frequency=1)
    tokenizer_path = tokenizer_dir / "tokenizer.json"

    model_dir = tmp_path / "model"
    train_language_model(
        dataset,
        tokenizer_path,
        model_dir,
        ModelTrainingConfig(
            d_model=16,
            n_heads=2,
            n_layers=1,
            max_seq_len=32,
            epochs=1,
            batch_size=1,
            learning_rate=0.001,
            dropout=0.0,
            device="cpu",
        ),
    )

    # Keep candidate generation deterministic: this test exercises the actual
    # checkpoint loader, verified RAG, evidence gate, decision and audit route.
    monkeypatch.setattr(
        "app.services.rahat_ai.routing.create_openai_client",
        lambda settings: object(),
    )
    monkeypatch.setattr(
        "app.services.rahat_ai.routing.moderate_texts",
        lambda client, text: False,
    )
    monkeypatch.setattr(
        "app.services.rahat_ai.routing.build_untrusted_learning_context",
        lambda memory, topic_id: "",
    )
    monkeypatch.setattr(
        "app.services.rahat_ai.routing.generate_local_candidate",
        lambda runtime, question, retrieved, max_new_tokens: retrieved[0].target,
    )

    fallback_calls = []
    settings = SimpleNamespace(
        openai_api_key="test-provider-key",
        rahat_ai_local_enabled=True,
        rahat_ai_verified_corpus_path=str(dataset),
        rahat_ai_tokenizer_path=str(tokenizer_path),
        rahat_ai_model_dir=str(model_dir),
        rahat_ai_local_exact_match_lr=100.0,
        rahat_ai_local_supported_threshold=0.95,
        rahat_ai_local_refuted_threshold=0.05,
        rahat_ai_local_prior=0.5,
        rahat_ai_local_top_k=3,
        rahat_ai_local_max_new_tokens=16,
        rahat_ai_local_device="cpu",
    )

    routed = generate_routed_tutor_answer(
        settings=settings,
        memory=object(),
        plan=object(),
        topic_id="multiplication",
        message="2 × 3 neçə edir?",
        recent_messages=[],
        grade_level=4,
        subject_code="az-math",
        language="az",
        fallback_generator=lambda **kwargs: fallback_calls.append(kwargs) or "Fallback",
    )

    assert routed.route == "local"
    assert routed.answer == "2 × 3 = 6."
    assert routed.posterior is not None and routed.posterior >= 0.95
    assert routed.source_ids == ("source-train-mul-1",)
    assert routed.evidence_ids == ("train-mul-1",)
    assert routed.sources[0].review_audit_reference == "review-train-mul-1"
    assert any(code.startswith("dataset_sha256:") for code in routed.audit_codes)
    assert any(code.startswith("corpus_manifest_sha256:") for code in routed.audit_codes)
    assert any(code.startswith("tokenizer_sha256:") for code in routed.audit_codes)
    assert any(code.startswith("tokenizer_manifest_sha256:") for code in routed.audit_codes)
    assert any(code.startswith("checkpoint_sha256:") for code in routed.audit_codes)
    assert any(code.startswith("candidate_sha256:") for code in routed.audit_codes)
    assert "knowledge_status:active" in routed.audit_codes
    assert fallback_calls == []
