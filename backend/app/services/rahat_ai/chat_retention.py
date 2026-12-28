"""Retention helpers for learner-owned Rahat AI chat transcripts."""
from datetime import datetime, timezone
from typing import Any

from sqlalchemy.orm import Session

from app.models import RahatAIChatSession, RahatAIReviewCase


def purge_expired_ai_records(
    db: Session,
    now: datetime | None = None,
) -> int:
    """Delete expired chat transcripts and learner-consented teacher review cases."""
    current_time = now or datetime.now(timezone.utc)
    deleted_sessions = db.query(RahatAIChatSession).filter(
        RahatAIChatSession.expires_at <= current_time
    ).delete(synchronize_session=False)
    deleted_review_cases = db.query(RahatAIReviewCase).filter(
        RahatAIReviewCase.expires_at <= current_time
    ).delete(synchronize_session=False)
    return deleted_sessions + deleted_review_cases


def purge_expired_ai_records_with_factory(session_factory: Any) -> int:
    """Run one committed retention sweep using the application's session factory."""
    with session_factory() as db:
        deleted_count = purge_expired_ai_records(db)
        db.commit()
        return deleted_count
