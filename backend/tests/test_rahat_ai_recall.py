from datetime import datetime, timedelta, timezone

import pytest

from app.services.rahat_ai.recall import RecallRating, schedule_next_review


REVIEWED_AT = datetime(2026, 12, 22, 12, 0, tzinfo=timezone.utc)


@pytest.mark.parametrize(
    ("rating", "previous_interval", "expected_interval", "expected_streak"),
    [
        (RecallRating.AGAIN, 8, 1, 0),
        (RecallRating.HARD, 0, 1, 1),
        (RecallRating.HARD, 5, 6, 2),
        (RecallRating.GOOD, 0, 2, 1),
        (RecallRating.GOOD, 4, 8, 2),
        (RecallRating.EASY, 0, 4, 1),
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


def test_schedule_rejects_negative_previous_interval():
    with pytest.raises(ValueError, match="non-negative"):
        schedule_next_review(
            reviewed_at=REVIEWED_AT,
            rating=RecallRating.GOOD,
            previous_interval_days=-1,
        )


def test_schedule_rejects_negative_success_streak():
    with pytest.raises(ValueError, match="non-negative"):
        schedule_next_review(
            reviewed_at=REVIEWED_AT,
            rating=RecallRating.GOOD,
            consecutive_successes=-1,
        )
