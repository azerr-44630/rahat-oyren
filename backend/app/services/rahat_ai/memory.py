"""Deterministic updates to the learner's learning-only memory."""
from datetime import datetime, timezone
from app.services.rahat_ai.models import LearningMemory, LearningSignal, LearningStatus, TopicProgress

def apply_learning_signals(memory: LearningMemory, topic_id: str,
                           signals: tuple[LearningSignal, ...] | list[LearningSignal]) -> LearningMemory:
    """Update learning evidence and explicit preferences; never infer emotions."""
    existing = next((t for t in memory.topics if t.topic_id == topic_id), None)
    current = existing or TopicProgress(topic_id=topic_id)
    relevant = [s for s in signals if s.topic_id in {None, topic_id}]
    independent = current.independent_successes + sum(s.count for s in relevant if s.kind == "independent_success")
    supported = current.supported_successes + sum(s.count for s in relevant if s.kind == "supported_success")
    errors = sum(s.count for s in relevant if s.kind == "incorrect_attempt")
    reexplains = sum(s.count for s in relevant if s.kind in {"asked_for_reexplanation", "requested_simpler_example"})
    recent_errors = max(0, current.recent_errors + errors - independent)
    if independent >= 3:
        status = LearningStatus.MASTERED
    elif independent >= 1:
        status = LearningStatus.DEVELOPING
    elif supported or reexplains or recent_errors:
        status = LearningStatus.PRACTICING
    else:
        status = current.status
    topic = TopicProgress(
        topic_id=topic_id, status=status, independent_successes=independent,
        supported_successes=supported, recent_errors=recent_errors,
        last_seen=datetime.now(timezone.utc),
        prerequisite_topic_ids=current.prerequisite_topic_ids,
    )
    topics = tuple(t for t in memory.topics if t.topic_id != topic_id) + (topic,)
    styles = list(memory.helpful_explanation_styles)
    for signal in relevant:
        if signal.kind == "supported_success" and signal.explanation_style and signal.explanation_style not in styles:
            styles.append(signal.explanation_style)
    humor_preference = memory.humor_preference
    if any(s.kind == "learner_opted_out_of_humor" for s in relevant):
        humor_preference = "avoid"
    elif any(s.kind == "learner_welcomed_humor" for s in relevant):
        humor_preference = "welcome"
    return LearningMemory(
        learner_id=memory.learner_id, topics=topics,
        helpful_explanation_styles=tuple(styles),
        learner_stated_interests=memory.learner_stated_interests,
        humor_preference=humor_preference, updated_at=datetime.now(timezone.utc),
    )
