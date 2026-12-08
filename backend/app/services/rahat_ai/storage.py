"""Serialization helpers for privacy-limited learning memory."""
from app.models import RahatAILearningMemory
from app.services.rahat_ai.models import LearningMemory, LearningStatus, TopicProgress


def memory_record_to_domain(record: RahatAILearningMemory, learner_id: str) -> LearningMemory:
    topics = []
    raw_topics = record.topics if isinstance(record.topics, dict) else {}
    for topic_id, item in raw_topics.items():
        if not isinstance(item, dict):
            continue
        try:
            status = LearningStatus(item.get("status", LearningStatus.NOT_STARTED.value))
        except ValueError:
            status = LearningStatus.NOT_STARTED
        topics.append(TopicProgress(
            topic_id=topic_id,
            status=status,
            independent_successes=max(0, int(item.get("independent_successes", 0))),
            supported_successes=max(0, int(item.get("supported_successes", 0))),
            recent_errors=max(0, int(item.get("recent_errors", 0))),
        ))
    return LearningMemory(
        learner_id=learner_id,
        topics=tuple(topics),
        helpful_explanation_styles=tuple(record.helpful_explanation_styles or []),
        learner_stated_interests=tuple(record.learner_stated_interests or []),
        humor_preference=record.humor_preference or "unknown",
    )


def domain_to_memory_record(memory: LearningMemory, record: RahatAILearningMemory) -> None:
    record.topics = {
        topic.topic_id: {
            "status": topic.status.value,
            "independent_successes": topic.independent_successes,
            "supported_successes": topic.supported_successes,
            "recent_errors": topic.recent_errors,
        }
        for topic in memory.topics
    }
    record.helpful_explanation_styles = list(memory.helpful_explanation_styles)
    record.learner_stated_interests = list(memory.learner_stated_interests)
    record.humor_preference = memory.humor_preference
