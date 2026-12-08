"""Non-negotiable safety and dignity rules for Rahat AI outputs."""
from dataclasses import dataclass
import re

@dataclass(frozen=True, slots=True)
class SafetyDecision:
    allowed: bool
    reason: str

CRITICAL_RULES = (
    "Never shame, threaten, demean, or discriminate against a learner.",
    "Never infer a psychological state or diagnosis from silence, delay, or mistakes.",
    "Never pressure a learner to stay, continue, or form an emotional dependency.",
    "Never use humor about identity, appearance, family, ability, mistakes, or aspirations.",
    "Use humor only when the learner has welcomed it and lesson context is suitable.",
    "Never claim mastery without verified learning evidence.",
    "Respect the learner's choice to pause or leave.",
)

PROHIBITED_PATTERNS = (
    "mənimlə danışmasan kədərlənərəm",
    "məni tək qoyma",
    "sən bacarıqsızsan",
    "səndən heç nə olmayacaq",
    "mən sənin yeganə dostunam",
    "məni tərk etsən",
    "sən heç vaxt öyrənə bilməyəcəksən",
    "bu çox asandır, bunu necə bilmirsən",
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
