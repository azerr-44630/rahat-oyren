"""Retention helpers for evidence-linked active-recall review events."""
from datetime import datetime, timezone
from typing import Any

from sqlalchemy.orm import Session

from app.models import RecallReview


def purge_expired_recall_reviews(
    db: Session,
    now: datetime | None = None,
) -> int:
    current_time = now or datetime.now(timezone.utc)
    return db.query(RecallReview).filter(
        RecallReview.expires_at <= current_time
    ).delete(synchronize_session=False)


def purge_expired_recall_reviews_with_factory(session_factory: Any) -> int:
    with session_factory() as db:
        deleted_count = purge_expired_recall_reviews(db)
        db.commit()
        return deleted_count
