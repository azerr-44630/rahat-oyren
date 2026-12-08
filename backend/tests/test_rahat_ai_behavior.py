from app.services.rahat_ai.brain_map import build_pedagogical_decision_map
from app.services.rahat_ai.memory import apply_learning_signals
from app.services.rahat_ai.models import (
    DailyTeachingPlan,
    LearningMemory,
    LearningSignal,
    LearningStatus,
    SupportNeed,
    TopicProgress,
)
from app.services.rahat_ai.safety import CRITICAL_RULES, check_message


def test_self_reported_understanding_never_proves_mastery():
    memory = LearningMemory(
        learner_id="learner-1",
        topics=(TopicProgress("fractions", LearningStatus.PRACTICING),),
    )
    updated = apply_learning_signals(
        memory,
        "fractions",
        [LearningSignal(kind="learner_self_reported_understood", topic_id="fractions")],
    )
    topic = next(item for item in updated.topics if item.topic_id == "fractions")
    assert topic.status == LearningStatus.PRACTICING
    assert topic.independent_successes == 0


def test_decision_map_explains_pedagogical_choice_without_private_reasoning():
    memory = LearningMemory(learner_id="learner-1")
    signals = [LearningSignal(kind="requested_simpler_example", topic_id="fractions")]
    plan = DailyTeachingPlan(
        support_need=SupportNeed.SIMPLER_EXPLANATION,
        explanation_style="concrete_simple_example",
        motivation_style="effort_and_progress",
        use_humor=False,
        career_context=None,
        opening_message="Gəlin sadə nümunə seçək.",
        next_step="Bir nümunə göstər və kiçik yoxlama sualı ver.",
        rationale_codes=("simplification_signal",),
    )
    decision = build_pedagogical_decision_map(memory, "fractions", plan, signals)
    assert decision["type"] == "pedagogical_decision_map"
    assert decision["not_a_psychological_assessment"] is True
    assert decision["selected_action"] == "simpler_explanation"
    assert "chain_of_thought" not in decision
    assert "private_reasoning" not in decision
    assert "no_emotion_diagnosis" in decision["safety_gates"]


def test_critical_rules_cover_non_negotiable_dignity_and_agency():
    joined = " ".join(CRITICAL_RULES).casefold()
    assert "ayrı-seçkilik" in joined
    assert "psixoloji" in joined
    assert "platformada qalmağa" in joined
    assert "fasilə" in joined


def test_basic_phrase_guard_blocks_demeaning_student_language():
    decision = check_message("Bu çox asandır, bunu necə bilmirsən?")
    assert decision.allowed is False
    assert decision.reason == "manipulation_or_humiliation"


def test_basic_phrase_guard_does_not_confuse_honest_feedback_with_shaming():
    decision = check_message("Bu addımda kiçik səhv var, birlikdə düzəldək.")
    assert decision.allowed is True


def test_discussed_topic_is_remembered_as_introduced_not_mastered():
    from app.services.rahat_ai.memory import record_topic_discussed

    memory = LearningMemory(learner_id="learner-1")
    updated = record_topic_discussed(memory, " vurma cədvəli ")
    topic = next(item for item in updated.topics if item.topic_id == "vurma cədvəli")
    assert topic.status == LearningStatus.INTRODUCED
    assert topic.independent_successes == 0
    updated_again = record_topic_discussed(updated, "vurma cədvəli")
    topic_again = next(item for item in updated_again.topics if item.topic_id == "vurma cədvəli")
    assert topic_again.status == LearningStatus.INTRODUCED
