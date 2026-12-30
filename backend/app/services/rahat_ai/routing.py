"""Confidence-gated routing between the local model and provider fallback."""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import logging
import math
import re
from typing import Any, Callable

from app.services.rahat_ai.corpus import normalized_text
from app.services.rahat_ai.learning_engine import (
    ActionOption,
    Evidence,
    EvidenceStatus,
    EvaluationThresholds,
    KnowledgeRecord,
    KnowledgeStatus,
    apply_evaluation,
    choose_action,
    estimate_posterior,
)
from app.services.rahat_ai.local_inference import (
    LocalInferenceError,
    generate_local_candidate,
    load_verified_local_model,
)
from app.services.rahat_ai.openai_service import (
    AIContentSafetyError,
    AIProviderError,
    create_openai_client,
    moderate_texts,
)
from app.services.rahat_ai.provider_manager import generate_with_provider_fallback
from app.services.rahat_ai.prompting import build_untrusted_learning_context
from app.services.rahat_ai.retrieval import RetrievedEvidence, VerifiedRAGIndex
from app.services.rahat_ai.safety import check_message


logger = logging.getLogger("rahat_oyren.rahat_ai.routing")


class _FallbackRequest(Exception):
    def __init__(self, reason: str, **details: Any) -> None:
        super().__init__(reason)
        self.reason = reason
        self.details = details


@dataclass(frozen=True, slots=True)
class RoutedAnswer:
    answer: str
    route: str
    posterior: float | None
    source_ids: tuple[str, ...]
    evidence_ids: tuple[str, ...]
    sources: tuple[RetrievedEvidence, ...]
    fallback_reason: str | None
    audit_codes: tuple[str, ...]


def _answer_tokens(value: str) -> tuple[str, ...]:
    normalized = normalized_text(value).casefold()
    return tuple(
        token for token in re.sub(r"[^\w]+", " ", normalized, flags=re.UNICODE).split()
        if token
    )


def _exact_match_evidence(
    candidate: str,
    retrieved: list[RetrievedEvidence],
    likelihood_ratio: float,
) -> list[Evidence]:
    """A conservative exact-target validator; retrieval score is never confidence."""
    candidate_tokens = _answer_tokens(candidate)
    if not candidate_tokens:
        return []
    result = []
    for item in retrieved:
        target_tokens = _answer_tokens(item.target)
        is_exact_or_target_span = (
            candidate_tokens == target_tokens
            or (
                len(candidate_tokens) >= 2
                and len(candidate_tokens) <= len(target_tokens)
                and target_tokens[-len(candidate_tokens):] == candidate_tokens
            )
        )
        if is_exact_or_target_span:
            result.append(Evidence(
                evidence_id=item.record_id,
                # Distinct lesson groups from one source are still correlated.
                independence_group=item.source_id,
                likelihood_ratio=likelihood_ratio,
                verified=True,
                note="exact_normalized_target_match",
            ))
    return result


def _audit_codes(
    *,
    route: str,
    reason: str | None,
    posterior: float | None,
    evidence_ids: tuple[str, ...],
    ignored_ids: tuple[str, ...] = (),
    dataset_sha256: str | None = None,
    corpus_manifest_sha256: str | None = None,
    tokenizer_sha256: str | None = None,
    tokenizer_manifest_sha256: str | None = None,
    checkpoint_sha256: str | None = None,
    candidate: str | None = None,
    knowledge_status: KnowledgeStatus | None = None,
) -> tuple[str, ...]:
    codes = [f"route_{route}"]
    if reason:
        codes.append(f"fallback_reason:{reason}")
    if posterior is not None:
        codes.append(f"posterior:{posterior:.8f}")
    codes.extend(f"evidence:{item}" for item in evidence_ids)
    codes.extend(f"ignored_evidence:{item}" for item in ignored_ids)
    if dataset_sha256:
        codes.append(f"dataset_sha256:{dataset_sha256}")
    if corpus_manifest_sha256:
        codes.append(f"corpus_manifest_sha256:{corpus_manifest_sha256}")
    if tokenizer_sha256:
        codes.append(f"tokenizer_sha256:{tokenizer_sha256}")
    if tokenizer_manifest_sha256:
        codes.append(f"tokenizer_manifest_sha256:{tokenizer_manifest_sha256}")
    if checkpoint_sha256:
        codes.append(f"checkpoint_sha256:{checkpoint_sha256}")
    if candidate is not None:
        codes.append(f"candidate_sha256:{hashlib.sha256(candidate.encode('utf-8')).hexdigest()}")
    if knowledge_status is not None:
        codes.append(f"knowledge_status:{knowledge_status.value}")
    return tuple(codes)


def generate_routed_tutor_answer(
    *,
    settings: Any,
    memory: Any,
    plan: Any,
    topic_id: str,
    message: str,
    recent_messages: list[dict[str, str]],
    grade_level: int | None = None,
    subject_code: str | None = None,
    language: str | None = None,
    tenant_key: str = "unscoped",
    request_id: str | None = None,
    fallback_generator: Callable[..., str] = generate_with_provider_fallback,
) -> RoutedAnswer:
    """Try local RAG+LM only behind calibrated evidence; otherwise use provider fallback.

    The configured likelihood ratio must be calibrated on held-out teacher-reviewed
    data. Raw model confidence and BM25 relevance scores are never evidence.
    """
    local_enabled = bool(getattr(settings, "rahat_ai_local_enabled", False))
    client = None

    def blocked(reason: str) -> RoutedAnswer:
        # No unmoderated candidate is ever returned. This deterministic message
        # is intentionally short and directs the learner to a trusted adult.
        return RoutedAnswer(
            answer=(
                "Hazırda təhlükəsizlik yoxlaması əlçatan deyil. "
                "Yanlış və ya yoxlanmamış cavab verməmək üçün burada dayanırıq. "
                "Dərsi müəlliminlə birlikdə davam etdirə bilərsən."
            ),
            route="blocked",
            posterior=None,
            source_ids=(),
            evidence_ids=(),
            sources=(),
            fallback_reason=reason,
            audit_codes=(
                "route_blocked",
                f"fallback_reason:{reason}",
                "moderation_mode:fail_closed",
            ),
        )

    def fallback(reason: str, *, posterior: float | None = None,
                 evidence_ids: tuple[str, ...] = (), ignored_ids: tuple[str, ...] = (),
                 dataset_sha: str | None = None, corpus_manifest_sha: str | None = None,
                 tokenizer_sha: str | None = None, tokenizer_manifest_sha: str | None = None,
                 checkpoint_sha: str | None = None, candidate: str | None = None,
                 knowledge_status: KnowledgeStatus | None = None) -> RoutedAnswer:
        kwargs = {
            "settings": settings,
            "memory": memory,
            "plan": plan,
            "topic_id": topic_id,
            "message": message,
            "recent_messages": recent_messages,
            "tenant_key": tenant_key,
            "request_id": request_id or "not-provided",
        }
        if grade_level is not None:
            kwargs["grade_level"] = grade_level
        if subject_code is not None:
            kwargs["subject_code"] = subject_code
        if language is not None:
            kwargs["language"] = language
        if client is not None:
            kwargs["client"] = client
        try:
            answer = fallback_generator(**kwargs)
        except Exception:
            if reason == "local_moderation_unavailable":
                return blocked("local_moderation_unavailable_fail_closed")
            raise
        return RoutedAnswer(
            answer=answer,
            route="fallback",
            posterior=posterior,
            source_ids=(),
            evidence_ids=evidence_ids,
            sources=(),
            fallback_reason=reason,
            audit_codes=_audit_codes(
                route="fallback",
                reason=reason,
                posterior=posterior,
                evidence_ids=evidence_ids,
                ignored_ids=ignored_ids,
                dataset_sha256=dataset_sha,
                corpus_manifest_sha256=corpus_manifest_sha,
                tokenizer_sha256=tokenizer_sha,
                tokenizer_manifest_sha256=tokenizer_manifest_sha,
                checkpoint_sha256=checkpoint_sha,
                candidate=candidate,
                knowledge_status=knowledge_status,
            ),
        )

    if not local_enabled:
        return fallback("local_inference_disabled")
    if grade_level is None:
        return fallback("verified_grade_scope_missing")
    if not subject_code:
        return fallback("verified_subject_scope_missing")
    if language not in {"az", "ru", "en"}:
        return fallback("verified_language_scope_missing")

    # The local candidate model currently receives a single question, not a
    # dialogue. For a reply that depends on a prior tutor question (for example
    # "12"), use the contextual provider path rather than guessing without turns.
    bounded_history = recent_messages[-8:]
    has_prior_tutor_turn = any(
        item.get("role") == "assistant"
        and isinstance(item.get("content"), str)
        and item.get("content", "").strip()
        for item in bounded_history
    )
    has_prior_learner_turn = any(
        item.get("role") == "user"
        and isinstance(item.get("content"), str)
        and item.get("content", "").strip()
        for item in bounded_history
    )
    if has_prior_tutor_turn and has_prior_learner_turn:
        return fallback("multi_turn_context_requires_provider")

    likelihood_ratio = getattr(settings, "rahat_ai_local_exact_match_lr", None)
    if (
        isinstance(likelihood_ratio, bool)
        or not isinstance(likelihood_ratio, (int, float))
        or not math.isfinite(likelihood_ratio)
        or likelihood_ratio <= 1
    ):
        return fallback("answer_validator_not_calibrated")

    corpus_path = getattr(settings, "rahat_ai_verified_corpus_path", None)
    tokenizer_path = getattr(settings, "rahat_ai_tokenizer_path", None)
    model_dir = getattr(settings, "rahat_ai_model_dir", None)
    if not corpus_path or not tokenizer_path or not model_dir:
        return fallback("local_artifacts_not_configured")

    # Moderate learner-controlled input before passing it to the local model.
    try:
        client = create_openai_client(settings)
        prior_user_messages = [
            item.get("content", "")[:2000]
            for item in recent_messages[-8:]
            if item.get("role") == "user"
            and isinstance(item.get("content"), str)
            and item.get("content", "").strip()
        ]
        untrusted_context = build_untrusted_learning_context(memory, topic_id)
        if moderate_texts(client, prior_user_messages + [untrusted_context, message.strip()[:3000]]):
            raise AIContentSafetyError(
                "Daxil olan mətn təhlükəsizlik yoxlamasından keçmədi",
                stage="input",
            )
    except AIContentSafetyError:
        raise
    except Exception:
        logger.warning("Local route moderation unavailable; trying provider fallback")
        return fallback("local_moderation_unavailable")

    try:
        index = VerifiedRAGIndex.from_verified_export(corpus_path)
        retrieved = index.retrieve(
            message,
            topic_id=topic_id,
            grade_level=grade_level,
            subject_code=subject_code,
            language=language,
            top_k=getattr(settings, "rahat_ai_local_top_k", 3),
        )
        if not retrieved:
            raise _FallbackRequest(
                "no_verified_retrieval",
                dataset_sha=index.dataset_sha256,
            )

        runtime = load_verified_local_model(
            dataset_path=corpus_path,
            tokenizer_path=tokenizer_path,
            model_dir=model_dir,
            device_name=getattr(settings, "rahat_ai_local_device", "cpu"),
        )
        candidate = generate_local_candidate(
            runtime,
            question=message,
            retrieved=retrieved,
            max_new_tokens=getattr(settings, "rahat_ai_local_max_new_tokens", 96),
        )
        dataset_sha = index.dataset_sha256
        corpus_manifest_sha = runtime.model_manifest["corpus_manifest_sha256"]
        tokenizer_sha = runtime.tokenizer_manifest["tokenizer_sha256"]
        tokenizer_manifest_sha = runtime.model_manifest["tokenizer_manifest_sha256"]
        checkpoint_sha = runtime.model_manifest["checkpoint_sha256"]

        try:
            output_flagged = moderate_texts(client, candidate)
        except Exception:
            logger.warning("Local output moderation unavailable; refusing unmoderated candidate")
            return blocked("local_output_moderation_unavailable_fail_closed")
        if output_flagged:
            raise _FallbackRequest(
                "local_output_moderated",
                dataset_sha=dataset_sha,
                corpus_manifest_sha=corpus_manifest_sha,
                tokenizer_sha=tokenizer_sha,
                tokenizer_manifest_sha=tokenizer_manifest_sha,
                checkpoint_sha=checkpoint_sha,
                candidate=candidate,
            )
        safety = check_message(candidate)
        if not safety.allowed:
            raise _FallbackRequest(
                "local_output_failed_basic_safety",
                dataset_sha=dataset_sha,
                tokenizer_sha=tokenizer_sha,
                checkpoint_sha=checkpoint_sha,
                candidate=candidate,
            )

        evidence = _exact_match_evidence(candidate, retrieved, float(likelihood_ratio))
        thresholds = EvaluationThresholds(
            supported=getattr(settings, "rahat_ai_local_supported_threshold", 0.95),
            refuted=getattr(settings, "rahat_ai_local_refuted_threshold", 0.05),
        )
        estimate = estimate_posterior(
            prior=getattr(settings, "rahat_ai_local_prior", 0.5),
            evidence=evidence,
            thresholds=thresholds,
        )
        decision = choose_action(
            [ActionOption(
                action="serve_local",
                probability_of_success=estimate.posterior,
                reward_if_success=1.0,
                cost_if_failure=1.0,
            )],
            abstain_utility=0.0,
        )
        claim_id = hashlib.sha256(
            f"{topic_id}\0{candidate}".encode("utf-8")
        ).hexdigest()[:24]
        knowledge = apply_evaluation(
            KnowledgeRecord(claim_id=claim_id, statement=candidate),
            estimate,
        )
        used_ids = estimate.used_evidence_ids
        if estimate.status is EvidenceStatus.SUPPORTED and decision.action == "serve_local":
            source_ids = tuple(dict.fromkeys(
                item.source_id for item in retrieved if item.record_id in used_ids
            ))
            return RoutedAnswer(
                answer=candidate,
                route="local",
                posterior=estimate.posterior,
                source_ids=source_ids,
                evidence_ids=used_ids,
                sources=tuple(item for item in retrieved if item.record_id in used_ids),
                fallback_reason=None,
                audit_codes=_audit_codes(
                    route="local",
                    reason=None,
                    posterior=estimate.posterior,
                    evidence_ids=used_ids,
                    ignored_ids=estimate.ignored_evidence_ids,
                    dataset_sha256=dataset_sha,
                    corpus_manifest_sha256=corpus_manifest_sha,
                    tokenizer_sha256=tokenizer_sha,
                    tokenizer_manifest_sha256=tokenizer_manifest_sha,
                    checkpoint_sha256=checkpoint_sha,
                    candidate=candidate,
                    knowledge_status=knowledge.status,
                ) + (
                    "moderation_mode:provider_verified",
                    "moderation_gate:input_passed",
                    "moderation_gate:output_passed",
                ),
            )

        reason = (
            "no_calibrated_answer_evidence"
            if estimate.status is EvidenceStatus.INSUFFICIENT
            else "posterior_below_supported_threshold"
        )
        raise _FallbackRequest(
            reason,
            posterior=estimate.posterior,
            evidence_ids=used_ids,
            ignored_ids=estimate.ignored_evidence_ids,
            dataset_sha=dataset_sha,
            corpus_manifest_sha=corpus_manifest_sha,
            tokenizer_sha=tokenizer_sha,
            tokenizer_manifest_sha=tokenizer_manifest_sha,
            checkpoint_sha=checkpoint_sha,
            candidate=candidate,
            knowledge_status=knowledge.status,
        )
    except _FallbackRequest as request:
        return fallback(request.reason, **request.details)
    except (AIContentSafetyError, AIProviderError):
        raise
    except Exception as exc:
        # Never serve a candidate after an artifact/runtime failure.
        logger.exception(
            "Local Rahat AI route failed; using provider fallback (error_type=%s)",
            type(exc).__name__,
        )
        return fallback("local_runtime_or_artifact_error")
