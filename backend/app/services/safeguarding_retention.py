"""Retention helpers for safeguarding referrals."""
from datetime import datetime, timezone
from typing import Any

from sqlalchemy.orm import Session

from app.models import SafeguardingReferral


def purge_expired_safeguarding_referrals(
    db: Session,
    now: datetime | None = None,
) -> int:
    current_time = now or datetime.now(timezone.utc)
    return db.query(SafeguardingReferral).filter(
        SafeguardingReferral.expires_at <= current_time
    ).delete(synchronize_session=False)


def purge_expired_safeguarding_referrals_with_factory(session_factory: Any) -> int:
    with session_factory() as db:
        deleted_count = purge_expired_safeguarding_referrals(db)
        db.commit()
        return deleted_count
