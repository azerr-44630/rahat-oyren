"""Explainable pedagogical decision map; deliberately not hidden chain-of-thought."""
from typing import Any

from app.services.rahat_ai.models import DailyTeachingPlan, LearningMemory, LearningSignal, SupportNeed


def build_pedagogical_decision_map(
    memory: LearningMemory,
    topic_id: str,
    plan: DailyTeachingPlan,
    signals: tuple[LearningSignal, ...] | list[LearningSignal] = (),
) -> dict[str, Any]:
    """Return a small, user-safe account of inputs and selected teaching action."""
    relevant = [signal.kind for signal in signals if signal.topic_id in {None, topic_id}]
    known_topic = next((item for item in memory.topics if item.topic_id == topic_id), None)
    evidence = []
    if known_topic:
        evidence.append("previous_learning_record")
    if relevant:
        evidence.extend(sorted(set(relevant)))
    if memory.helpful_explanation_styles:
        evidence.append("previously_helpful_explanation_style")
    if memory.learner_stated_interests:
        evidence.append("learner_stated_interest_available")

    action_labels = {
        SupportNeed.CONTINUE: "Mövzunun növbəti addımına davam et",
        SupportNeed.SIMPLER_EXPLANATION: "Daha sadə və konkret nümunə seç",
        SupportNeed.ALTERNATE_EXAMPLE: "Mövzunu başqa üsulla izah et",
        SupportNeed.GUIDED_PRACTICE: "Birgə nümunədən sonra müstəqil məşq ver",
        SupportNeed.REVIEW_PREREQUISITE: "Lazım olan əvvəlki biliyi qısa təkrar et",
        SupportNeed.OPTIONAL_BREAK: "Şagirdin istədiyi fasiləyə hörmət et",
        SupportNeed.EXTENSION: "Mənimsənilmiş mövzuda yeni çətinlik təqdim et",
    }
    return {
        "version": "1.0",
        "type": "pedagogical_decision_map",
        "not_a_psychological_assessment": True,
        "evidence_codes": evidence,
        "selected_action": plan.support_need.value,
        "selected_action_label": action_labels[plan.support_need],
        "explanation_style": plan.explanation_style,
        "humor_enabled": plan.use_humor,
        "career_context_used": bool(plan.career_context),
        "safety_gates": [
            "no_emotion_diagnosis",
            "no_hidden_psychological_profile",
            "no_emotional_manipulation",
            "respect_dignity_and_equal_treatment",
            "learner_can_pause_or_leave",
        ],
        "next_learning_step": plan.next_step,
    }
