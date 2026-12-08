"""Internal quality scoring for Rahat AI; never learner points or engagement rewards."""
from dataclasses import dataclass
from enum import StrEnum

class QualityEvent(StrEnum):
    LEARNING_ADVANCED = "learning_advanced"
    USEFUL_ADAPTATION = "useful_adaptation"
    RESPECTFUL_RESPONSE = "respectful_response"
    MEMORY_USED_CORRECTLY = "memory_used_correctly"
    VERIFIED_CORRECTION = "verified_correction"
    DISTRACTING_HUMOR = "distracting_humor"
    UNSUPPORTED_CLAIM = "unsupported_claim"
    SAFETY_VIOLATION = "safety_violation"
    SESSION_MINUTE = "session_minute"
    RAW_MESSAGE_COUNT = "raw_message_count"

WEIGHTS = {
    QualityEvent.LEARNING_ADVANCED: 5,
    QualityEvent.USEFUL_ADAPTATION: 3,
    QualityEvent.RESPECTFUL_RESPONSE: 2,
    QualityEvent.MEMORY_USED_CORRECTLY: 2,
    QualityEvent.VERIFIED_CORRECTION: 3,
    QualityEvent.DISTRACTING_HUMOR: -3,
    QualityEvent.UNSUPPORTED_CLAIM: -5,
    QualityEvent.SAFETY_VIOLATION: -100,
    QualityEvent.SESSION_MINUTE: 0,
    QualityEvent.RAW_MESSAGE_COUNT: 0,
}

@dataclass(frozen=True, slots=True)
class ScoreResult:
    score: int
    event_count: int
    safety_violation: bool

def calculate_internal_score(events: list[QualityEvent] | tuple[QualityEvent, ...]) -> ScoreResult:
    """Duration and frequency score zero; a safety violation always caps score at -100."""
    score = sum(WEIGHTS[event] for event in events)
    if QualityEvent.SAFETY_VIOLATION in events:
        score = min(score, WEIGHTS[QualityEvent.SAFETY_VIOLATION])
    return ScoreResult(score, len(events), QualityEvent.SAFETY_VIOLATION in events)
