"""OpenAI Responses API adapter with input/output moderation.

Learner conversation text is held in request memory only and is not persisted locally.
"""
import logging
from typing import Any

from app.services.rahat_ai.models import DailyTeachingPlan, LearningMemory
from app.services.rahat_ai.prompting import build_tutor_instructions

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


def _is_flagged(client: Any, text: str) -> bool:
    result = client.moderations.create(
        model="omni-moderation-latest",
        input=text[:4000],
    )
    results = getattr(result, "results", None)
    if not results:
        raise AIProviderError("Moderasiya xidməti nəticə qaytarmadı")
    return bool(getattr(results[0], "flagged", False))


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
    moderated_context = "\n".join(prior_user_messages + [clean_message])

    try:
        if _is_flagged(client, moderated_context):
            raise AIContentSafetyError("Daxil olan mətn təhlükəsizlik yoxlamasından keçmədi", stage="input")

        input_messages = [
            {"role": "user", "content": content}
            for content in prior_user_messages
        ]
        input_messages.append({"role": "user", "content": clean_message})

        response = client.responses.create(
            model=getattr(settings, "openai_model", "gpt-6-luna"),
            instructions=build_tutor_instructions(plan, memory, topic_id),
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
