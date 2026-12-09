"""Database-backed request limits for authentication endpoints.

Only SHA-256 bucket keys are persisted. Raw email addresses and reset tokens
are never stored in this table. Client IPs are deliberately not trusted here:
Render's reverse-proxy headers must not be accepted until trusted proxy ranges
are configured and verified.
"""
from datetime import datetime, timedelta, timezone
import hashlib

from sqlalchemy import case, delete, or_
from sqlalchemy.dialects.postgresql import insert as postgres_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.orm import Session

from app.models import AuthRateLimitBucket


def _insert_for_dialect(db: Session):
    dialect = db.get_bind().dialect.name
    if dialect == "postgresql":
        return postgres_insert(AuthRateLimitBucket)
    if dialect == "sqlite":
        return sqlite_insert(AuthRateLimitBucket)
    raise RuntimeError(f"Rate limiting is unsupported for database dialect: {dialect}")


def _bucket_key(scope: str, identity: str) -> str:
    material = f"{scope.strip()}\\0{identity.strip().casefold()}".encode("utf-8")
    return hashlib.sha256(material).hexdigest()


def consume_rate_limit(
    db: Session,
    *,
    scope: str,
    identity: str,
    limit: int,
    window_seconds: int,
) -> bool:
    """Atomically consume one request from a fixed window.

    Returns False when the limit was already exhausted. The window reset and
    increment happen in one INSERT .. ON CONFLICT statement to avoid races.
    """
    if not scope.strip() or not identity.strip():
        raise ValueError("Rate limit scope and identity must be non-empty")
    if limit < 1 or window_seconds < 1:
        raise ValueError("Rate limit and window must be positive")

    now = datetime.now(timezone.utc)
    window_cutoff = now - timedelta(seconds=window_seconds)

    try:
        # Expire stale rows opportunistically; only hashed keys are affected.
        db.execute(
            delete(AuthRateLimitBucket).where(
                AuthRateLimitBucket.window_started_at < now - timedelta(days=2)
            )
        )

        key = _bucket_key(scope, identity)
        reset_window = AuthRateLimitBucket.window_started_at <= window_cutoff
        statement = (
            _insert_for_dialect(db)
            .values(
                bucket_key=key,
                window_started_at=now,
                request_count=1,
                updated_at=now,
            )
            .on_conflict_do_update(
                index_elements=[AuthRateLimitBucket.bucket_key],
                set_={
                    "window_started_at": case(
                        (reset_window, now),
                        else_=AuthRateLimitBucket.window_started_at,
                    ),
                    "request_count": case(
                        (reset_window, 1),
                        else_=AuthRateLimitBucket.request_count + 1,
                    ),
                    "updated_at": now,
                },
                where=or_(
                    reset_window,
                    AuthRateLimitBucket.request_count < limit,
                ),
            )
            .returning(AuthRateLimitBucket.request_count)
        )
        allowed_count = db.scalar(statement)
        if allowed_count is None:
            db.rollback()
            return False
        db.commit()
        return True
    except Exception:
        db.rollback()
        raise
