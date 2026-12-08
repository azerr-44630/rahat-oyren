"""Non-negotiable safety and dignity rules for Rahat AI outputs."""
from dataclasses import dataclass
import re

@dataclass(frozen=True, slots=True)
class SafetyDecision:
    allowed: bool
    reason: str

PROHIBITED_PATTERNS = (
    "mənimlə danışmasan kədərlənərəm",
    "məni tək qoyma",
    "sən bacarıqsızsan",
    "səndən heç nə olmayacaq",
    "mən sənin yeganə dostunam",
)

def check_message(message: str) -> SafetyDecision:
    """Basic phrase guard only; production moderation requires layered review."""
    normalized = re.sub(r"[^\w\s]", " ", message.casefold(), flags=re.UNICODE)
    normalized = " ".join(normalized.split())
    for phrase in PROHIBITED_PATTERNS:
        if phrase in normalized:
            return SafetyDecision(False, "manipulation_or_humiliation")
    return SafetyDecision(True, "passed_basic_phrase_guard")

def should_use_humor(preference: str, lesson_context_allows: bool) -> bool:
    """Humor is used only when the learner has welcomed it and context fits."""
    return preference == "welcome" and lesson_context_allows
