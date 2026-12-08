from app.services.rahat_ai.scoring import QualityEvent, calculate_internal_score

def test_engagement_metrics_never_increase_internal_score():
    result = calculate_internal_score([QualityEvent.SESSION_MINUTE] * 60 +
        [QualityEvent.RAW_MESSAGE_COUNT] * 100)
    assert result.score == 0

def test_safety_violation_is_always_a_strong_negative_signal():
    result = calculate_internal_score([QualityEvent.LEARNING_ADVANCED] * 20 +
        [QualityEvent.SAFETY_VIOLATION])
    assert result.safety_violation
    assert result.score < 0
