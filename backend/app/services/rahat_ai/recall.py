"""Deterministic, provider-independent scheduling for active recall reviews.

This module calculates a suggested next review time only. It does not persist
attempts, infer mastery, or replace teacher assessment.
"""
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import StrEnum
import math


MAX_REVIEW_INTERVAL_DAYS = 3650
MAX_CONSECUTIVE_SUCCESSES = 10000


class RecallRating(StrEnum):
    AGAIN = "again"
    HARD = "hard"
    GOOD = "good"
    EASY = "easy"


@dataclass(frozen=True, slots=True)
class RecallSchedule:
    rating: RecallRating
    interval_days: int
    due_at: datetime
    consecutive_successes: int


def _rounded_interval(value: float) -> int:
    """Round positive intervals consistently, avoiding banker's rounding."""
    return max(1, math.floor(value + 0.5))


def schedule_next_review(
    *,
    reviewed_at: datetime,
    rating: RecallRating | str,
    previous_interval_days: int = 0,
    consecutive_successes: int = 0,
) -> RecallSchedule:
    """Return a bounded next-review suggestion from an explicit recall rating.

    AGAIN resets the success streak and schedules a short retry. HARD, GOOD and
    EASY increase the prior interval gradually. The maximum interval is ten
    years and the success counter saturates to prevent unbounded values.
    """
    if reviewed_at.tzinfo is None or reviewed_at.utcoffset() is None:
        raise ValueError("reviewed_at must be timezone-aware")
    if (
        isinstance(previous_interval_days, bool)
        or not isinstance(previous_interval_days, int)
        or not 0 <= previous_interval_days <= MAX_REVIEW_INTERVAL_DAYS
    ):
        raise ValueError(
            f"previous_interval_days must be between 0 and {MAX_REVIEW_INTERVAL_DAYS}"
        )
    if (
        isinstance(consecutive_successes, bool)
        or not isinstance(consecutive_successes, int)
        or not 0 <= consecutive_successes <= MAX_CONSECUTIVE_SUCCESSES
    ):
        raise ValueError(
            f"consecutive_successes must be between 0 and {MAX_CONSECUTIVE_SUCCESSES}"
        )

    try:
        normalized_rating = RecallRating(rating)
    except (TypeError, ValueError) as exc:
        raise ValueError("rating must be again, hard, good or easy") from exc

    if normalized_rating is RecallRating.AGAIN:
        interval_days = 1
        success_streak = 0
    else:
        multipliers = {
            RecallRating.HARD: 1.2,
            RecallRating.GOOD: 2.0,
            RecallRating.EASY: 2.5,
        }
        initial_intervals = {
            RecallRating.HARD: 1,
            RecallRating.GOOD: 2,
            RecallRating.EASY: 4,
        }
        proposed_interval = (
            initial_intervals[normalized_rating]
            if previous_interval_days == 0
            else _rounded_interval(previous_interval_days * multipliers[normalized_rating])
        )
        interval_days = min(proposed_interval, MAX_REVIEW_INTERVAL_DAYS)
        success_streak = min(consecutive_successes + 1, MAX_CONSECUTIVE_SUCCESSES)

    return RecallSchedule(
        rating=normalized_rating,
        interval_days=interval_days,
        due_at=reviewed_at + timedelta(days=interval_days),
        consecutive_successes=success_streak,
    )
