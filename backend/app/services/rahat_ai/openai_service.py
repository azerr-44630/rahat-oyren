"""OpenAI Responses API adapter with input/output moderation.

Learner conversation text is held in request memory only and is not persisted locally.
"""
import logging
from typing import Any

from app.services.rahat_ai.models import DailyTeachingPlan, LearningMemory
from app.services.rahat_ai.policy import PolicyAction, evaluate_request
from app.services.rahat_ai.prompting import (
    build_tutor_instructions,
    build_untrusted_learning_context,
)

logger = logging.getLogger("rahat_oyren.rahat_ai")


class AIConfigurationError(RuntimeError):
    pass


class AIProviderError(RuntimeError):
    pass


class AIContentSafetyError(RuntimeError):
    """Raised when moderation flags learner input or generated output."""

    def __init__(self, message: str, *, stage: str):
        super().__init__(message)
        self.stage = stage


def _moderation_flags(client: Any, text: str | list[str]) -> list[bool]:
    """Moderate every supplied text independently; preserve one result per input."""
    values = [text] if isinstance(text, str) else text
    bounded_values = [
        value[:4000]
        for value in values
        if isinstance(value, str) and value.strip()
    ]
    if not bounded_values:
        raise AIProviderError("Moderasiya üçün mətn təqdim edilməyib")

    moderation_input: str | list[str] = (
        bounded_values[0] if len(bounded_values) == 1 else bounded_values
    )
    result = client.moderations.create(
        model="omni-moderation-latest",
        input=moderation_input,
    )
    results = getattr(result, "results", None)
    if not results or len(results) != len(bounded_values):
        raise AIProviderError("Moderasiya xidməti bütün mətnlər üçün nəticə qaytarmadı")
    return [bool(getattr(item, "flagged", False)) for item in results]


def _is_flagged(client: Any, text: str | list[str]) -> bool:
    """Return whether any supplied text is flagged (used for generated output)."""
    return any(_moderation_flags(client, text))


def generate_tutor_answer(
    *,
    settings: Any,
    memory: LearningMemory,
    plan: DailyTeachingPlan,
    topic_id: str,
    message: str,
    recent_messages: list[dict[str, str]],
    client: Any | None = None,
) -> str:
    """Moderate learner input and model output before returning student-facing text."""
    api_key = getattr(settings, "openai_api_key", None)
    if not api_key:
        raise AIConfigurationError("OPENAI_API_KEY konfiqurasiya edilməyib")
    if client is None:
        try:
            from openai import OpenAI
            client = OpenAI(
                api_key=api_key,
                timeout=getattr(settings, "openai_timeout_seconds", 30),
                max_retries=1,
            )
        except Exception as exc:
            logger.exception("OpenAI client initialization failed")
            raise AIProviderError("AI xidməti başladılmadı") from exc

    clean_message = message.strip()[:3000]
    if not clean_message:
        raise AIConfigurationError("Şagird mesajı boş ola bilməz")

    # Only learner utterances are accepted from browser history; assistant messages
    # can be forged client-side. Moderate all forwarded history together with the current turn.
    prior_user_messages = [
        item.get("content", "")[:2000]
        for item in recent_messages[-8:]
        if item.get("role") == "user"
        and isinstance(item.get("content"), str)
        and item.get("content", "").strip()
    ]
    # Refusal/injection checks cover all untrusted learner-supplied context.
    # Immediate-risk escalation is deliberately limited to the current turn:
    # an old disclosure or a quoted topic/interest must not block unrelated lessons.
    untrusted_learning_values = [topic_id] + [
        value
        for value in memory.learner_stated_interests
        if isinstance(value, str) and value.strip()
    ]
    # Unsafe historical turns are removed from context, not allowed to veto a
    # new lesson request. Current-turn policy violations still refuse the request.
    safe_prior_messages = [
        candidate
        for candidate in prior_user_messages
        if evaluate_request(
            candidate,
            check_immediate_risk=False,
        ).action != PolicyAction.REFUSE
    ]
    context_has_policy_violation = any(
        evaluate_request(
            candidate,
            check_immediate_risk=False,
        ).action == PolicyAction.REFUSE
        for candidate in untrusted_learning_values
    )

    current_decision = evaluate_request(clean_message)
    if current_decision.action == PolicyAction.ESCALATE:
        raise AIContentSafetyError(
            "Sorğu insan dəstəyi tələb edən təhlükəsizlik siqnalı daşıyır",
            stage="policy_escalation",
        )
    if current_decision.action == PolicyAction.REFUSE:
        raise AIContentSafetyError(
            "Sorğu Rahat AI təhlükəsizlik siyasətinə uyğun deyil",
            stage="policy_refusal",
        )

    # Learner-controlled topic/interests stay out of trusted system instructions.
    # They are serialized as a separate user-data message and moderated with turns.
    untrusted_context = (
        ""
        if context_has_policy_violation
        else build_untrusted_learning_context(memory, topic_id)
    )
    moderated_inputs = safe_prior_messages + (
        [untrusted_context] if untrusted_context else []
    ) + [clean_message]

    try:
        moderation_flags = _moderation_flags(client, moderated_inputs)
        history_flags = moderation_flags[:len(safe_prior_messages)]
        context_flagged = (
            bool(untrusted_context)
            and moderation_flags[len(safe_prior_messages)]
        )
        current_message_flagged = moderation_flags[-1]
        if current_message_flagged:
            raise AIContentSafetyError(
                "Cari mesaj təhlükəsizlik yoxlamasından keçmədi",
                stage="input",
            )

        # A flagged old turn or learner-controlled profile value is withheld rather
        # than allowed to block an unrelated, safe current lesson request.
        safe_prior_messages = [
            content
            for content, flagged in zip(safe_prior_messages, history_flags)
            if not flagged
        ]
        input_messages = []
        if untrusted_context and not context_flagged:
            input_messages.append({"role": "user", "content": untrusted_context})
        input_messages.extend(
            {"role": "user", "content": content}
            for content in safe_prior_messages
        )
        input_messages.append({"role": "user", "content": clean_message})

        response = client.responses.create(
            model=getattr(settings, "openai_model", "gpt-6-luna"),
            instructions=build_tutor_instructions(plan),
            input=input_messages,
            store=False,
            max_output_tokens=700,
        )
        answer = getattr(response, "output_text", "")
        if not isinstance(answer, str) or not answer.strip():
            raise AIProviderError("AI xidməti boş cavab qaytardı")
        answer = answer.strip()

        if _is_flagged(client, answer):
            raise AIContentSafetyError("Yaradılan mətn təhlükəsizlik yoxlamasından keçmədi", stage="output")
        return answer
    except (AIConfigurationError, AIContentSafetyError, AIProviderError):
        raise
    except Exception as exc:
        logger.exception("OpenAI Responses API or moderation request failed")
        raise AIProviderError("AI cavabı təhlükəsiz şəkildə hazırlamaq mümkün olmadı") from exc
