from dataclasses import replace
from types import SimpleNamespace

import pytest

from app.services.rahat_ai.corpus.schema import OriginType, SourceRightsStatus

from app.services.rahat_ai.corpus import (
    CorpusRecord,
    LicenseRef,
    ReviewAudit,
    ReviewStatus,
    SourceType,
    export_verified_jsonl,
)
from app.services.rahat_ai.learning_engine import EvidenceStatus, estimate_posterior
from app.services.rahat_ai.retrieval import RetrievedEvidence, VerifiedRAGIndex, _tokens
from app.services.rahat_ai import routing
from app.services.rahat_ai.openai_service import AIProviderError
from app.services.rahat_ai.models import LearningMemory
from app.services.rahat_ai.routing import (
    _exact_match_evidence,
    generate_routed_tutor_answer,
)


def _record(record_id, split, group_id, prompt, target, topic="fractions", grade_level=None, subject_code="az-math", language="az"):
    return CorpusRecord(
        record_id=record_id,
        prompt=prompt,
        target=target,
        source_id=f"source-{record_id}",
        topic_id=topic,
        language=language,
        lesson_id=f"lesson-{group_id}",
        group_id=group_id,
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
        curriculum_ref={
            "grade_level": grade_level,
            "subject_code": subject_code,
            "standard_code": "5-1.3.3" if grade_level == 5 else "4-1.3.1",
            "source_reference": "https://www.arti.edu.az/wp-content/uploads/2024/11/T%C9%99kmill%C9%99sdirilmis-riyaziyyat-f%C9%99nn-kurikulumu-2024-1.pdf",
            "source_revision": "ARTI-2024-02-22",
            "status": "verified",
            "reviewed_by": "curriculum-reviewer",
            "reviewed_at": "2026-12-27T12:10:00+04:00",
        } if grade_level is not None else None,
        source_rights_status=SourceRightsStatus.VERIFIED,
        license_note="Synthetic test fixture authored in-repository; rights status is test-only.",
        authorship_note="Original synthetic test prompt and answer; not production training data.",
        reviewed_by="test-rights-reviewer",
        reviewed_at="2026-12-27T12:05:00+04:00",
    )


def _export(tmp_path, *, grade_level=None):
    path = tmp_path / "rag-corpus.jsonl"
    export_verified_jsonl(
        [
            _record(
                "frac-1", "train", "fractions-group",
                "Eyni məxrəcli kəsrləri necə toplayırıq?",
                "Məxrəclər eynidirsə surətləri toplayırıq.",
                grade_level=grade_level,
            ),
            _record(
                "frac-2", "train", "fractions-group",
                "Kəsrlərin toplanması",
                "Surətləri toplayıb məxrəci saxlayırıq.",
                grade_level=grade_level,
            ),
            _record(
                "geometry-1", "validation", "geometry-group",
                "Üçbucağın bucaqları",
                "Üçbucağın daxili bucaqlarının cəmi 180 dərəcədir.",
                topic="geometry",
            ),
            _record(
                "geometry-train-1", "train", "geometry-train-group",
                "Üçbucağın neçə bucağı var?",
                "Üçbucağın üç bucağı var.",
                topic="geometry",
            ),
            _record(
                "algebra-1", "test", "algebra-group",
                "Sadə tənlik",
                "Bərabərliyin hər iki tərəfinə eyni əməl tətbiq olunur.",
                topic="algebra",
            ),
        ],
        path,
        auditor="rag-test",
    )
    return path


def test_rag_retrieves_only_verified_records_and_deduplicates_lesson_groups(tmp_path):
    dataset = _export(tmp_path)
    index = VerifiedRAGIndex.from_verified_export(dataset)
    assert VerifiedRAGIndex.from_verified_export(dataset) is index
    results = index.retrieve("kəsrləri toplayırıq məxrəclər surətləri", top_k=5)

    assert len(results) == 1
    assert results[0].record_id in {"frac-1", "frac-2"}
    assert results[0].source_id.startswith("source-frac")
    assert results[0].license_id == "CC-BY-4.0"
    assert results[0].review_audit_reference.startswith("review-")
    assert results[0].retrieval_score > 0
    assert index.dataset_sha256
    # Validation/test rows remain held out from the retrieval context.
    assert index.retrieve(
        "daxili bucaqlarının cəmi 180 dərəcədir",
        topic_id="geometry",
    ) == []
    # A verified row from a different topic must never enter this lesson's evidence.
    assert index.retrieve(
        "kəsrləri toplayırıq",
        topic_id="geometry",
    ) == []
    assert index.retrieve(
        "üçbucağın neçə bucağı var",
        topic_id="fractions",
    ) == []
    geometry_results = index.retrieve(
        "üçbucağın neçə bucağı var",
        topic_id="GEOMETRY",
    )
    assert [item.record_id for item in geometry_results] == ["geometry-train-1"]



def test_rag_retrieval_requires_matching_verified_grade_metadata():
    grade_five = _record(
        "fractions-grade-five", "train", "grade-five-group",
        "Adi kəsrlərin toplanması",
        "Eyni məxrəcli kəsrlərdə surətlər toplanır.",
        grade_level=5,
    )
    grade_four = _record(
        "fractions-grade-four", "train", "grade-four-group",
        "Kəsr nədir?",
        "Kəsr bütövün bərabər hissəsini göstərir.",
        grade_level=4,
    )
    curriculum_hold = _record(
        "fractions-grade-five-hold", "train", "grade-five-hold-group",
        "Kəsrləri toplamaq",
        "Surətləri toplayırıq.",
        grade_level=5,
    )
    russian_record = _record(
        "fractions-grade-five-ru", "train", "grade-five-ru-group",
        "Adi kəsrlərin toplanması",
        "Eyni məxrəcli kəsrlərdə surətlər toplanır.",
        grade_level=5,
        subject_code="az-math",
        language="ru",
    )
    other_subject_record = _record(
        "fractions-grade-five-other-subject", "train", "grade-five-other-subject-group",
        "Adi kəsrlərin toplanması",
        "Eyni məxrəcli kəsrlərdə surətlər toplanır.",
        grade_level=5,
        subject_code="az-english",
        language="az",
    )
    curriculum_hold = replace(
        curriculum_hold,
        curriculum_ref={
            "grade_level": 5,
            "subject_code": "az-math",
            "standard_code": "5-1.3.3",
            "status": "hold",
        },
    )
    index = VerifiedRAGIndex(
        [grade_five, grade_four, curriculum_hold, russian_record, other_subject_record],
        "a" * 64,
    )

    grade_five_results = index.retrieve(
        "kəsrlərin toplanması",
        topic_id="fractions",
        grade_level=5,
        subject_code="az-math",
        language="az",
    )
    assert [item.record_id for item in grade_five_results] == ["fractions-grade-five"]
    assert grade_five_results[0].grade_level == 5
    assert grade_five_results[0].curriculum_standard_code == "5-1.3.3"
    assert grade_five_results[0].curriculum_source_reference == "https://www.arti.edu.az/wp-content/uploads/2024/11/T%C9%99kmill%C9%99sdirilmis-riyaziyyat-f%C9%99nn-kurikulumu-2024-1.pdf"

    grade_four_results = index.retrieve(
        "kəsr nədir",
        topic_id="fractions",
        grade_level=4,
        subject_code="az-math",
        language="az",
    )
    assert [item.record_id for item in grade_four_results] == ["fractions-grade-four"]

    assert index.retrieve(
        "kəsr nədir",
        topic_id="fractions",
        grade_level=5,
        subject_code="az-math",
        language="az",
    ) == []


def test_local_model_abstains_without_verified_grade_scope():
    result = generate_routed_tutor_answer(
        settings=SimpleNamespace(rahat_ai_local_enabled=True),
        memory=object(),
        plan=object(),
        topic_id="fractions",
        message="Kəsrləri necə toplayım?",
        recent_messages=[],
        fallback_generator=lambda **kwargs: "Fallback",
    )
    assert result.route == "fallback"
    assert result.fallback_reason == "verified_grade_scope_missing"


def test_rag_retrieval_score_is_not_exposed_as_confidence():
    evidence = RetrievedEvidence(
        record_id="r1",
        source_id="s1",
        topic_id="fractions",
        lesson_id="lesson-1",
        group_id="group-1",
        license_id="CC-BY-4.0",
        license_version="4.0",
        review_audit_reference="audit-1",
        reviewed_by="teacher-1",
        reviewed_at="2026-12-27T12:00:00+04:00",
        prompt="Sual",
        target="Təsdiqlənmiş cavab",
        context=None,
        retrieval_score=99.0,
    )
    assert not hasattr(evidence, "probability")
    assert evidence.retrieval_score == 99.0


def test_rag_rejects_unverified_records():
    pending = _record(
        "pending-1", "train", "pending-group",
        "Sual", "Cavab",
    )
    pending = replace(pending, review=ReviewAudit(status=ReviewStatus.PENDING_REVIEW))
    with pytest.raises(ValueError, match="yalnız verified"):
        VerifiedRAGIndex([pending], "a" * 64)


def test_exact_match_validator_produces_evidence_only_for_target_spans():
    retrieved = RetrievedEvidence(
        record_id="frac-1",
        source_id="source-frac-1",
        topic_id="fractions",
        lesson_id="lesson-1",
        group_id="fractions-group",
        license_id="CC-BY-4.0",
        license_version="4.0",
        review_audit_reference="review-frac-1",
        reviewed_by="teacher",
        reviewed_at="2026-12-27T12:00:00+04:00",
        prompt="Kəsrləri necə toplayırıq?",
        target="Məxrəclər eynidirsə surətləri toplayırıq.",
        context=None,
        retrieval_score=1.7,
    )
    matched = _exact_match_evidence(
        "Surətləri toplayırıq.",
        [retrieved],
        likelihood_ratio=100.0,
    )
    estimate = estimate_posterior(0.5, matched)
    assert len(matched) == 1
    assert estimate.status is EvidenceStatus.SUPPORTED
    assert estimate.used_evidence_ids == ("frac-1",)

    assert _exact_match_evidence(
        "Bütün kəsrləri vururuq.",
        [retrieved],
        likelihood_ratio=100.0,
    ) == []
    # A single generic trailing word is not enough to establish a grounded answer.
    assert _exact_match_evidence(
        "toplayırıq",
        [retrieved],
        likelihood_ratio=100.0,
    ) == []


def test_correlated_retrieval_evidence_is_counted_once_by_source():
    first = RetrievedEvidence(
        record_id="r1", source_id="same-source", topic_id="fractions", lesson_id="l1",
        group_id="group-1", license_id="CC-BY-4.0", license_version="4.0",
        review_audit_reference="a1", reviewed_by="teacher",
        reviewed_at="2026-12-27T12:00:00+04:00",
        prompt="Sual", target="Eyni cavab", context=None, retrieval_score=1.0,
    )
    second = RetrievedEvidence(
        record_id="r2", source_id="same-source", topic_id="fractions", lesson_id="l1",
        group_id="group-2", license_id="CC-BY-4.0", license_version="4.0",
        review_audit_reference="a2", reviewed_by="teacher",
        reviewed_at="2026-12-27T12:00:00+04:00",
        prompt="Başqa sual", target="Eyni cavab", context=None, retrieval_score=0.9,
    )
    evidence = _exact_match_evidence("Eyni cavab", [first, second], 10.0)
    estimate = estimate_posterior(0.5, evidence)
    assert estimate.used_evidence_ids == ("r1",)
    assert estimate.ignored_evidence_ids == ("r2",)


def test_routed_answer_uses_fallback_when_local_model_is_disabled():
    result = generate_routed_tutor_answer(
        settings=SimpleNamespace(rahat_ai_local_enabled=False),
        memory=object(),
        plan=object(),
        topic_id="fractions",
        message="Kəsrləri necə toplayım?",
        recent_messages=[],
        fallback_generator=lambda **kwargs: "Provider fallback cavabı",
    )
    assert result.answer == "Provider fallback cavabı"
    assert result.route == "fallback"
    assert result.fallback_reason == "local_inference_disabled"
    assert "route_fallback" in result.audit_codes



def test_local_model_abstains_without_verified_subject_scope():
    result = generate_routed_tutor_answer(
        settings=SimpleNamespace(rahat_ai_local_enabled=True),
        memory=object(),
        plan=object(),
        topic_id="fractions",
        message="Kəsrləri necə toplayım?",
        recent_messages=[],
        grade_level=5,
        language="az",
        fallback_generator=lambda **kwargs: "Fallback",
    )
    assert result.route == "fallback"
    assert result.fallback_reason == "verified_subject_scope_missing"


def test_local_model_never_runs_without_calibrated_answer_validator():
    result = generate_routed_tutor_answer(
        settings=SimpleNamespace(
            rahat_ai_local_enabled=True,
            rahat_ai_local_exact_match_lr=None,
        ),
        memory=object(),
        plan=object(),
        topic_id="fractions",
        message="Kəsrləri necə toplayım?",
        recent_messages=[],
        grade_level=5,
        subject_code="az-math",
        language="az",
        fallback_generator=lambda **kwargs: "Fallback",
    )
    assert result.route == "fallback"
    assert result.fallback_reason == "answer_validator_not_calibrated"


def test_rag_tokenizer_preserves_math_numbers_and_variables():
    assert _tokens("1/2 + 1/3 = x") == ["1", "2", "1", "3", "x"]


def test_multi_turn_tutor_reply_uses_contextual_provider_before_local_inference():
    received = {}

    def fallback(**kwargs):
        received.update(kwargs)
        return "Kontekstli cavab"

    result = generate_routed_tutor_answer(
        settings=SimpleNamespace(rahat_ai_local_enabled=True),
        memory=object(),
        plan=object(),
        topic_id="vurmanın cədvəli",
        message="12",
        recent_messages=[
            {"role": "assistant", "content": "3 × 4 neçədir?"},
            {"role": "user", "content": "12"},
        ],
        grade_level=5,
        subject_code="az-math",
        language="az",
        fallback_generator=fallback,
    )

    assert result.answer == "Kontekstli cavab"
    assert result.route == "fallback"
    assert result.fallback_reason == "multi_turn_context_requires_provider"
    assert received["message"] == "12"
    assert received["recent_messages"][0]["content"] == "3 × 4 neçədir?"



def test_initial_greeting_alone_does_not_force_provider_multi_turn_route():
    result = generate_routed_tutor_answer(
        settings=SimpleNamespace(rahat_ai_local_enabled=True),
        memory=object(),
        plan=object(),
        topic_id="vurmanın cədvəli",
        message="Vurma cədvəlini öyrənmək istəyirəm",
        recent_messages=[
            {"role": "assistant", "content": "Salam! Hansı mövzunu öyrənək?"},
        ],
        grade_level=5,
        subject_code="az-math",
        language="az",
        fallback_generator=lambda **kwargs: "Fallback",
    )

    assert result.route == "fallback"
    assert result.fallback_reason == "answer_validator_not_calibrated"



def test_local_route_fails_closed_when_input_moderation_and_provider_fallback_are_unavailable(monkeypatch):
    monkeypatch.setattr(routing, "create_openai_client", lambda settings: object())
    monkeypatch.setattr(
        routing,
        "moderate_texts",
        lambda client, text: (_ for _ in ()).throw(AIProviderError("moderation offline")),
    )

    def unavailable_fallback(**kwargs):
        raise AIProviderError("all providers unavailable")

    result = generate_routed_tutor_answer(
        settings=SimpleNamespace(
            rahat_ai_local_enabled=True,
            rahat_ai_local_exact_match_lr=100.0,
            rahat_ai_verified_corpus_path="unused",
            rahat_ai_tokenizer_path="unused",
            rahat_ai_model_dir="unused",
        ),
        memory=object(),
        plan=object(),
        topic_id="fractions",
        message="Kəsrləri necə toplayım?",
        recent_messages=[],
        grade_level=5,
        subject_code="az-math",
        language="az",
        fallback_generator=unavailable_fallback,
    )

    assert result.route == "blocked"
    assert result.fallback_reason == "local_moderation_unavailable_fail_closed"
    assert "moderation_mode:fail_closed" in result.audit_codes
    assert "müəlliminlə" in result.answer
    assert "route_fallback" not in result.audit_codes


def test_local_route_never_serves_candidate_when_output_moderation_is_unavailable(
    tmp_path, monkeypatch
):
    corpus_path = _export(tmp_path, grade_level=5)
    calls = {"moderation": 0}

    monkeypatch.setattr(routing, "create_openai_client", lambda settings: object())

    def moderate(client, text):
        calls["moderation"] += 1
        if calls["moderation"] == 1:
            return False  # learner input passed
        raise AIProviderError("output moderation offline")

    monkeypatch.setattr(routing, "moderate_texts", moderate)
    monkeypatch.setattr(
        routing,
        "load_verified_local_model",
        lambda **kwargs: SimpleNamespace(
            model_manifest={
                "corpus_manifest_sha256": "c" * 64,
                "tokenizer_manifest_sha256": "t" * 64,
                "checkpoint_sha256": "m" * 64,
            },
            tokenizer_manifest={"tokenizer_sha256": "z" * 64},
        ),
    )
    monkeypatch.setattr(
        routing,
        "generate_local_candidate",
        lambda *args, **kwargs: "Məxrəclər eynidirsə surətləri toplayırıq.",
    )

    result = generate_routed_tutor_answer(
        settings=SimpleNamespace(
            rahat_ai_local_enabled=True,
            rahat_ai_local_exact_match_lr=100.0,
            rahat_ai_verified_corpus_path=str(corpus_path),
            rahat_ai_tokenizer_path="unused",
            rahat_ai_model_dir="unused",
            rahat_ai_local_supported_threshold=0.95,
            rahat_ai_local_refuted_threshold=0.05,
            rahat_ai_local_prior=0.5,
            rahat_ai_local_top_k=3,
            rahat_ai_local_max_new_tokens=96,
            rahat_ai_local_device="cpu",
        ),
        memory=LearningMemory(learner_id="output-moderation-test"),
        plan=object(),
        topic_id="fractions",
        message="Eyni məxrəcli kəsrləri necə toplayırıq?",
        recent_messages=[],
        grade_level=5,
        subject_code="az-math",
        language="az",
        fallback_generator=lambda **kwargs: "provider fallback",
    )

    assert calls["moderation"] == 2, f"local output gate was not reached; route={result.route}, reason={result.fallback_reason}"
    assert result.route == "blocked", result.fallback_reason
    assert result.fallback_reason == "local_output_moderation_unavailable_fail_closed"
    assert "moderation_mode:fail_closed" in result.audit_codes
    assert result.answer != "Məxrəclər eynidirsə surətləri toplayırıq."
