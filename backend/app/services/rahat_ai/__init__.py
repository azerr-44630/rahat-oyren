"""Rahat AI adaptive teaching foundation and decision services."""
from app.services.rahat_ai.brain_map import build_pedagogical_decision_map
from app.services.rahat_ai.memory import apply_learning_signals, record_topic_discussed
from app.services.rahat_ai.models import (
    DailyTeachingPlan, LearningMemory, LearningSignal, LearningStatus,
    SupportNeed, TopicProgress,
)
from app.services.rahat_ai.opportunities import list_ai_opportunities
from app.services.rahat_ai.planner import build_daily_plan
from app.services.rahat_ai.recall import RecallRating, RecallSchedule, schedule_next_review
from app.services.rahat_ai.scoring import QualityEvent, ScoreResult, calculate_internal_score
from app.services.rahat_ai.safety import CRITICAL_RULES, SafetyDecision, check_message

__all__ = [
    "CRITICAL_RULES", "DailyTeachingPlan", "LearningMemory", "LearningSignal",
    "LearningStatus", "QualityEvent", "RecallRating", "RecallSchedule",
    "SafetyDecision", "ScoreResult", "SupportNeed", "TopicProgress",
    "apply_learning_signals", "record_topic_discussed", "build_daily_plan",
    "build_pedagogical_decision_map", "calculate_internal_score", "check_message",
    "list_ai_opportunities", "schedule_next_review",
]
