"""Typed, privacy-conscious domain models for Rahat AI adaptation."""
from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import StrEnum

class LearningStatus(StrEnum):
    NOT_STARTED = "not_started"
    INTRODUCED = "introduced"
    PRACTICING = "practicing"
    DEVELOPING = "developing"
    MASTERED = "mastered"

class SupportNeed(StrEnum):
    CONTINUE = "continue"
    SIMPLER_EXPLANATION = "simpler_explanation"
    ALTERNATE_EXAMPLE = "alternate_example"
    GUIDED_PRACTICE = "guided_practice"
    REVIEW_PREREQUISITE = "review_prerequisite"
    OPTIONAL_BREAK = "optional_break"
    EXTENSION = "extension"

@dataclass(frozen=True, slots=True)
class TopicProgress:
    topic_id: str
    status: LearningStatus = LearningStatus.NOT_STARTED
    independent_successes: int = 0
    supported_successes: int = 0
    recent_errors: int = 0
    last_seen: datetime | None = None
    prerequisite_topic_ids: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not self.topic_id.strip():
            raise ValueError("topic_id boş ola bilməz")
        for name in ("independent_successes", "supported_successes", "recent_errors"):
            if getattr(self, name) < 0:
                raise ValueError(f"{name} mənfi ola bilməz")

@dataclass(frozen=True, slots=True)
class LearningMemory:
    """Minimal learning state; excludes inferred mood, diagnosis and sensitive traits."""
    learner_id: str
    topics: tuple[TopicProgress, ...] = ()
    helpful_explanation_styles: tuple[str, ...] = ()
    learner_stated_interests: tuple[str, ...] = ()
    humor_preference: str = "unknown"  # unknown | welcome | avoid
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def __post_init__(self) -> None:
        if not self.learner_id.strip():
            raise ValueError("learner_id boş ola bilməz")
        if self.humor_preference not in {"unknown", "welcome", "avoid"}:
            raise ValueError("humor_preference unknown, welcome və ya avoid olmalıdır")

@dataclass(frozen=True, slots=True)
class LearningSignal:
    """Observable lesson signal; contains no mood label or psychological data."""
    kind: str
    topic_id: str | None = None
    explanation_style: str | None = None
    count: int = 1
    ALLOWED_KINDS = frozenset({
        "independent_success", "supported_success", "incorrect_attempt",
        "asked_for_reexplanation", "requested_simpler_example",
        "learner_requested_break", "learner_opted_out_of_humor",
        "learner_welcomed_humor",
        "learner_self_reported_understood",
    })

    def __post_init__(self) -> None:
        if self.kind not in self.ALLOWED_KINDS:
            raise ValueError("Dəstəklənməyən müşahidə siqnalı")
        if self.count < 1:
            raise ValueError("count ən azı 1 olmalıdır")

@dataclass(frozen=True, slots=True)
class DailyTeachingPlan:
    support_need: SupportNeed
    explanation_style: str
    motivation_style: str
    use_humor: bool
    career_context: str | None
    opening_message: str
    next_step: str
    rationale_codes: tuple[str, ...] = ()

def latest_topic(memory: LearningMemory, topic_id: str) -> TopicProgress | None:
    return next((topic for topic in memory.topics if topic.topic_id == topic_id), None)
