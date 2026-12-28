"""Retention helpers for learner-owned Rahat AI chat transcripts."""
from datetime import datetime, timezone
from typing import Any

from sqlalchemy.orm import Session

from app.models import RahatAIChatSession


def purge_expired_chat_sessions(
    db: Session,
    now: datetime | None = None,
) -> int:
    """Delete transcripts whose inactivity deadline has passed."""
    current_time = now or datetime.now(timezone.utc)
    return db.query(RahatAIChatSession).filter(
        RahatAIChatSession.expires_at <= current_time
    ).delete(synchronize_session=False)


def purge_expired_chat_sessions_with_factory(session_factory: Any) -> int:
    """Run one committed retention sweep using the application's session factory."""
    with session_factory() as db:
        deleted_count = purge_expired_chat_sessions(db)
        db.commit()
        return deleted_count
