"""OpenAI Responses API adapter; conversation text is not persisted locally."""
import logging
from typing import Any

from app.services.rahat_ai.models import DailyTeachingPlan, LearningMemory
from app.services.rahat_ai.prompting import build_tutor_instructions

logger = logging.getLogger("rahat_oyren.rahat_ai")


class AIConfigurationError(RuntimeError):
    pass


class AIProviderError(RuntimeError):
    pass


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
    """Generate a tutor answer with the Responses API and storage disabled."""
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

    input_messages = []
    for item in recent_messages[-8:]:
        role = item.get("role")
        content = item.get("content", "")
        if role in {"user", "assistant"} and isinstance(content, str) and content.strip():
            input_messages.append({"role": role, "content": content[:2000]})
    input_messages.append({"role": "user", "content": message[:3000]})

    try:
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
        return answer.strip()
    except AIProviderError:
        raise
    except Exception as exc:
        logger.exception("OpenAI Responses API request failed")
        raise AIProviderError("AI cavabı hazırlamaq mümkün olmadı") from exc
