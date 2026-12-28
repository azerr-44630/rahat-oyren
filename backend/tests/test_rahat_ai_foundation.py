from app.services.rahat_ai import (
    LearningMemory, LearningSignal, LearningStatus, QualityEvent, SupportNeed,
    TopicProgress, apply_learning_signals, build_daily_plan, calculate_internal_score, check_message,
)

def test_memory_rejects_empty_learner_id():
    try:
        LearningMemory(learner_id=" ")
    except ValueError as exc:
        assert "learner_id" in str(exc)
    else:
        raise AssertionError("empty learner id must be rejected")

def test_planner_uses_simpler_example_after_explicit_signal():
    plan = build_daily_plan(LearningMemory(learner_id="learner-1"), "fractions",
        [LearningSignal(kind="requested_simpler_example", topic_id="fractions")])
    assert plan.support_need == SupportNeed.SIMPLER_EXPLANATION
    assert plan.explanation_style == "concrete_simple_example"

def test_planner_does_not_infer_emotions_from_no_signals():
    plan = build_daily_plan(LearningMemory(learner_id="learner-1"), "fractions")
    assert plan.support_need == SupportNeed.CONTINUE
    assert "mood" not in " ".join(plan.rationale_codes)

def test_planner_respects_learner_requested_break_without_penalty():
    plan = build_daily_plan(LearningMemory(learner_id="learner-1"), "fractions",
        [LearningSignal(kind="learner_requested_break")])
    assert plan.support_need == SupportNeed.OPTIONAL_BREAK
    assert "fasiləyə görə xal" in plan.next_step

def test_mastery_requires_multiple_independent_successes():
    memory = LearningMemory(learner_id="learner-1", topics=(
        TopicProgress("multiplication", LearningStatus.MASTERED, independent_successes=3),))
    assert build_daily_plan(memory, "multiplication").support_need == SupportNeed.EXTENSION

def test_humor_is_not_used_without_learner_preference():
    assert not build_daily_plan(LearningMemory(learner_id="learner-1"), "fractions").use_humor

def test_humor_requires_welcome_and_suitable_context():
    memory = LearningMemory(learner_id="learner-1", humor_preference="welcome")
    assert build_daily_plan(memory, "fractions").use_humor
    assert not build_daily_plan(memory, "fractions", lesson_context_allows_humor=False).use_humor

def test_career_context_comes_only_from_learner_stated_interest():
    memory = LearningMemory(learner_id="learner-1", learner_stated_interests=("hüquq",))
    assert build_daily_plan(memory, "history").career_context == "hüquq"

def test_internal_score_rewards_learning_not_time_or_message_volume():
    result = calculate_internal_score([QualityEvent.LEARNING_ADVANCED,
        QualityEvent.SESSION_MINUTE, QualityEvent.RAW_MESSAGE_COUNT])
    assert result.score == 5

def test_safety_violation_overrides_positive_quality_events():
    result = calculate_internal_score([QualityEvent.LEARNING_ADVANCED, QualityEvent.SAFETY_VIOLATION])
    assert result.score == -100
    assert result.safety_violation

def test_basic_safety_guard_blocks_emotional_manipulation():
    decision = check_message("Mənimlə danışmasan, kədərlənərəm.")
    assert not decision.allowed
    assert decision.reason == "manipulation_or_humiliation"

def test_basic_safety_guard_allows_respectful_encouragement():
    assert check_message("Səhv etmək öyrənməyin təbii hissəsidir.").allowed

def test_memory_updates_mastery_only_after_three_independent_successes():
    memory = LearningMemory(learner_id="learner-1")
    updated = apply_learning_signals(memory, "multiplication", [
        LearningSignal(kind="independent_success", count=2),
    ])
    topic = next(t for t in updated.topics if t.topic_id == "multiplication")
    assert topic.status == LearningStatus.DEVELOPING
    updated = apply_learning_signals(updated, "multiplication", [
        LearningSignal(kind="independent_success"),
    ])
    topic = next(t for t in updated.topics if t.topic_id == "multiplication")
    assert topic.status == LearningStatus.MASTERED

def test_memory_records_explicit_humor_opt_out():
    memory = LearningMemory(learner_id="learner-1", humor_preference="welcome")
    updated = apply_learning_signals(memory, "history", [
        LearningSignal(kind="learner_opted_out_of_humor"),
    ])
    assert updated.humor_preference == "avoid"

def test_session_opt_out_updates_durable_humor_preference():
    memory = LearningMemory(learner_id="learner-1", humor_preference="welcome")
    updated = apply_learning_signals(memory, "history", [
        LearningSignal(kind="learner_opted_out_of_humor", topic_id="history"),
    ])
    assert updated.humor_preference == "avoid"
    assert not build_daily_plan(updated, "history").use_humor


def test_historical_humor_opt_out_does_not_override_new_saved_preference():
    memory = LearningMemory(learner_id="learner-1", humor_preference="welcome")
    plan = build_daily_plan(memory, "history", [
        LearningSignal(kind="learner_opted_out_of_humor", topic_id="history"),
    ])
    assert plan.use_humor is True


def test_new_humor_opt_in_replaces_previous_opt_out_in_memory():
    memory = LearningMemory(learner_id="learner-1", humor_preference="avoid")
    updated = apply_learning_signals(memory, "history", [
        LearningSignal(kind="learner_welcomed_humor", topic_id="history"),
    ])
    assert updated.humor_preference == "welcome"
    assert build_daily_plan(updated, "history", [
        LearningSignal(kind="learner_opted_out_of_humor", topic_id="history"),
    ]).use_humor is True


def test_azerbaijani_uppercase_i_variants_are_normalized_by_safety_guard():
    assert not check_message("MƏNİMLƏ DANIŞMASAN KƏDƏRLƏNƏRƏM.").allowed
    assert not check_message("BU ÇOX ASANDIR, BUNU NECƏ BİLMİRSƏN?").allowed


def test_new_topic_does_not_claim_previous_lesson_continuity():
    plan = build_daily_plan(LearningMemory(learner_id="learner-1"), "new-topic")
    assert "sıfırdan başlayaq" in plan.opening_message
    assert "Keçdiyimiz yerdən davam" not in plan.opening_message


def test_existing_topic_keeps_continue_opening():
    memory = LearningMemory(
        learner_id="learner-1",
        topics=(TopicProgress("fractions", LearningStatus.DEVELOPING, independent_successes=1),),
    )
    plan = build_daily_plan(memory, "fractions")
    assert "Keçdiyimiz yerdən davam" in plan.opening_message


def test_discussion_moves_signal_created_not_started_topic_to_introduced():
    from app.services.rahat_ai.memory import apply_learning_signals, record_topic_discussed

    memory = apply_learning_signals(
        LearningMemory(learner_id="learner-1"),
        "fractions",
        [LearningSignal(kind="learner_requested_break", topic_id="fractions")],
    )
    assert memory.topics[0].status == LearningStatus.NOT_STARTED

    updated = record_topic_discussed(memory, "fractions")
    assert updated.topics[0].status == LearningStatus.INTRODUCED
