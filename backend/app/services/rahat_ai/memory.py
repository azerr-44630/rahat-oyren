"""Deterministic updates to the learner's learning-only memory."""
from datetime import datetime, timezone

from app.models import RahatAILearningMemory
from app.services.rahat_ai.models import LearningMemory, LearningSignal, LearningStatus, TopicProgress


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


def apply_learning_signals(
    memory: LearningMemory,
    topic_id: str,
    signals: tuple[LearningSignal, ...] | list[LearningSignal],
) -> LearningMemory:
    """Update only learning evidence and learner-declared preferences.

    Self-reported understanding is recorded as a preference/claim, never as mastery.
    Mastery can only be written by a future trusted assessment/teacher workflow.
    """
    existing = next((topic for topic in memory.topics if topic.topic_id == topic_id), None)
    current = existing or TopicProgress(topic_id=topic_id)
    relevant = [signal for signal in signals if signal.topic_id in {None, topic_id}]

    independent = current.independent_successes + sum(
        signal.count for signal in relevant if signal.kind == "independent_success"
    )
    supported = current.supported_successes + sum(
        signal.count for signal in relevant if signal.kind == "supported_success"
    )
    errors = sum(signal.count for signal in relevant if signal.kind == "incorrect_attempt")
    reexplanations = sum(
        signal.count for signal in relevant
        if signal.kind in {"asked_for_reexplanation", "requested_simpler_example"}
    )
    recent_errors = max(0, current.recent_errors + errors - independent)

    if independent >= 3:
        status = LearningStatus.MASTERED
    elif independent >= 1:
        status = LearningStatus.DEVELOPING
    elif supported or reexplanations or recent_errors:
        status = LearningStatus.PRACTICING
    elif (
        any(signal.kind == "learner_self_reported_understood" for signal in relevant)
        and current.status == LearningStatus.NOT_STARTED
    ):
        status = LearningStatus.INTRODUCED
    else:
        status = current.status

    topic = TopicProgress(
        topic_id=topic_id,
        status=status,
        independent_successes=independent,
        supported_successes=supported,
        recent_errors=recent_errors,
        last_seen=datetime.now(timezone.utc),
        prerequisite_topic_ids=current.prerequisite_topic_ids,
    )
    topics = tuple(item for item in memory.topics if item.topic_id != topic_id) + (topic,)

    humor_preference = memory.humor_preference
    if any(signal.kind == "learner_opted_out_of_humor" for signal in relevant):
        humor_preference = "avoid"
    elif any(signal.kind == "learner_welcomed_humor" for signal in relevant):
        humor_preference = "welcome"

    return LearningMemory(
        learner_id=memory.learner_id,
        topics=topics,
        helpful_explanation_styles=memory.helpful_explanation_styles,
        learner_stated_interests=memory.learner_stated_interests,
        humor_preference=humor_preference,
        updated_at=datetime.now(timezone.utc),
    )


def record_topic_discussed(memory: LearningMemory, topic_id: str) -> LearningMemory:
    """Remember that a lesson topic was discussed without claiming mastery."""
    clean_topic_id = " ".join(topic_id.split())[:120]
    if not clean_topic_id:
        return memory
    existing = next((item for item in memory.topics if item.topic_id == clean_topic_id), None)
    now = datetime.now(timezone.utc)
    if existing is None:
        updated_topic = TopicProgress(
            topic_id=clean_topic_id,
            status=LearningStatus.INTRODUCED,
            last_seen=now,
        )
    else:
        updated_topic = TopicProgress(
            topic_id=existing.topic_id,
            status=(
                LearningStatus.INTRODUCED
                if existing.status == LearningStatus.NOT_STARTED
                else existing.status
            ),
            independent_successes=existing.independent_successes,
            supported_successes=existing.supported_successes,
            recent_errors=existing.recent_errors,
            last_seen=now,
            prerequisite_topic_ids=existing.prerequisite_topic_ids,
        )
    topics = tuple(item for item in memory.topics if item.topic_id != clean_topic_id) + (updated_topic,)
    return LearningMemory(
        learner_id=memory.learner_id,
        topics=topics,
        helpful_explanation_styles=memory.helpful_explanation_styles,
        learner_stated_interests=memory.learner_stated_interests,
        humor_preference=memory.humor_preference,
        updated_at=now,
    )
