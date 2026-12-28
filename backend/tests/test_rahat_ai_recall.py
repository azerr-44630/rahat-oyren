from datetime import datetime, timedelta, timezone

import pytest

from app.services.rahat_ai.recall import (
    MAX_CONSECUTIVE_SUCCESSES,
    MAX_REVIEW_INTERVAL_DAYS,
    RecallRating,
    schedule_next_review,
)


REVIEWED_AT = datetime(2026, 12, 22, 12, 0, tzinfo=timezone.utc)


@pytest.mark.parametrize(
    ("rating", "previous_interval", "expected_interval", "expected_streak"),
    [
        (RecallRating.AGAIN, 8, 1, 0),
        (RecallRating.HARD, 0, 1, 2),
        (RecallRating.HARD, 5, 6, 2),
        (RecallRating.GOOD, 0, 2, 2),
        (RecallRating.GOOD, 4, 8, 2),
        (RecallRating.EASY, 0, 4, 2),
        (RecallRating.EASY, 4, 10, 2),
    ],
)
def test_schedule_uses_recall_quality_and_previous_interval(
    rating, previous_interval, expected_interval, expected_streak
):
    result = schedule_next_review(
        reviewed_at=REVIEWED_AT,
        rating=rating,
        previous_interval_days=previous_interval,
        consecutive_successes=1,
    )

    assert result.interval_days == expected_interval
    assert result.due_at == REVIEWED_AT + timedelta(days=expected_interval)
    assert result.consecutive_successes == expected_streak


def test_schedule_rejects_naive_datetime():
    with pytest.raises(ValueError, match="timezone-aware"):
        schedule_next_review(
            reviewed_at=datetime(2026, 12, 22, 12, 0),
            rating=RecallRating.GOOD,
        )


@pytest.mark.parametrize("value", [-1, MAX_REVIEW_INTERVAL_DAYS + 1, True, 1.5])
def test_schedule_rejects_invalid_previous_interval(value):
    with pytest.raises(ValueError, match="previous_interval_days"):
        schedule_next_review(
            reviewed_at=REVIEWED_AT,
            rating=RecallRating.GOOD,
            previous_interval_days=value,
        )


@pytest.mark.parametrize("value", [-1, MAX_CONSECUTIVE_SUCCESSES + 1, True, 1.5])
def test_schedule_rejects_invalid_success_streak(value):
    with pytest.raises(ValueError, match="consecutive_successes"):
        schedule_next_review(
            reviewed_at=REVIEWED_AT,
            rating=RecallRating.GOOD,
            consecutive_successes=value,
        )


def test_schedule_caps_interval_and_saturates_success_streak():
    result = schedule_next_review(
        reviewed_at=REVIEWED_AT,
        rating=RecallRating.EASY,
        previous_interval_days=MAX_REVIEW_INTERVAL_DAYS,
        consecutive_successes=MAX_CONSECUTIVE_SUCCESSES,
    )
    assert result.interval_days == MAX_REVIEW_INTERVAL_DAYS
    assert result.consecutive_successes == MAX_CONSECUTIVE_SUCCESSES
