"""Transactional, request-idempotent daily quota accounting.

The ledger is the source of truth for reservation/commit/refund transitions.
The aggregate counter is updated in the same PostgreSQL transaction to keep
quota checks cheap and race-safe.
"""
from dataclasses import dataclass
from datetime import date, datetime, timezone
import uuid

from sqlalchemy import case, select, text, update
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.orm import Session

from app.models import RahatAIQuotaLedger, RahatAIUsageCounter, User


class QuotaLimitExceeded(Exception):
    """The learner has no remaining quota for the UTC day."""


@dataclass
class DuplicateQuotaRequest(Exception):
    request_id: uuid.UUID
    status: str

    def __str__(self) -> str:
        return f"Idempotency key already exists in state {self.status}"


def _insert_for_session(db: Session, model):
    dialect = db.get_bind().dialect.name
    if dialect == "postgresql":
        return pg_insert(model)
    if dialect == "sqlite":
        return sqlite_insert(model)
    raise RuntimeError(f"Quota ledger requires PostgreSQL or SQLite tests; got {dialect}")


def _set_transaction_timeouts(db: Session) -> None:
    """Bound lock waits and statements so a stuck row lock cannot pin workers."""
    if db.get_bind().dialect.name == "postgresql":
        db.execute(text("SET LOCAL lock_timeout = '1500ms'"))
        db.execute(text("SET LOCAL statement_timeout = '5000ms'"))


def reserve_daily_quota(
    db: Session,
    user: User,
    daily_limit: int,
    idempotency_key: str,
    *,
    now: datetime | None = None,
) -> RahatAIQuotaLedger:
    """Reserve one daily slot exactly once for (learner, idempotency key)."""
    key = idempotency_key.strip()
    if not key or len(key) > 128:
        raise ValueError("Idempotency-Key must contain 1 to 128 characters")
    if daily_limit <= 0:
        raise ValueError("daily_limit must be positive")

    current_time = now or datetime.now(timezone.utc)
    quota_date: date = current_time.astimezone(timezone.utc).date()
    request_id = uuid.uuid4()
    try:
        _set_transaction_timeouts(db)
        ledger_insert = _insert_for_session(db, RahatAIQuotaLedger)
        inserted_id = db.scalar(
            ledger_insert.values(
                id=uuid.uuid4(),
                learner_id=user.id,
                request_id=request_id,
                idempotency_key=key,
                quota_date=quota_date,
                status="reserved",
                reserved_at=current_time,
                updated_at=current_time,
            )
            .on_conflict_do_nothing(
                index_elements=["learner_id", "idempotency_key"]
            )
            .returning(RahatAIQuotaLedger.id)
        )
        if inserted_id is None:
            existing = db.scalar(
                select(RahatAIQuotaLedger).where(
                    RahatAIQuotaLedger.learner_id == user.id,
                    RahatAIQuotaLedger.idempotency_key == key,
                )
            )
            db.rollback()
            if existing is None:
                raise RuntimeError("Conflicting quota ledger row disappeared")
            raise DuplicateQuotaRequest(existing.request_id, existing.status)

        counter_insert = _insert_for_session(db, RahatAIUsageCounter)
        count = db.scalar(
            counter_insert.values(
                id=uuid.uuid4(),
                learner_id=user.id,
                usage_date=quota_date,
                request_count=1,
                updated_at=current_time,
            )
            .on_conflict_do_update(
                index_elements=["learner_id", "usage_date"],
                set_={
                    "request_count": RahatAIUsageCounter.request_count + 1,
                    "updated_at": current_time,
                },
                where=RahatAIUsageCounter.request_count < daily_limit,
            )
            .returning(RahatAIUsageCounter.request_count)
        )
        if count is None:
            db.rollback()
            raise QuotaLimitExceeded()

        db.commit()
        ledger = db.scalar(
            select(RahatAIQuotaLedger).where(RahatAIQuotaLedger.id == inserted_id)
        )
        if ledger is None:
            raise RuntimeError("Quota reservation committed but ledger row is missing")
        return ledger
    except (QuotaLimitExceeded, DuplicateQuotaRequest):
        raise
    except Exception:
        db.rollback()
        raise


def commit_quota_reservation(
    db: Session,
    request_id: uuid.UUID,
    *,
    now: datetime | None = None,
) -> bool:
    """Commit only a currently reserved request; terminal states never change."""
    current_time = now or datetime.now(timezone.utc)
    try:
        _set_transaction_timeouts(db)
        changed = db.execute(
            update(RahatAIQuotaLedger)
            .where(
                RahatAIQuotaLedger.request_id == request_id,
                RahatAIQuotaLedger.status == "reserved",
            )
            .values(
                status="committed",
                committed_at=current_time,
                updated_at=current_time,
            )
            .returning(RahatAIQuotaLedger.id)
        ).scalar_one_or_none()
        db.commit()
        return changed is not None
    except Exception:
        db.rollback()
        raise


def refund_quota_reservation(
    db: Session,
    request_id: uuid.UUID,
    *,
    now: datetime | None = None,
) -> bool:
    """Refund exactly once and decrement the aggregate in the same transaction."""
    current_time = now or datetime.now(timezone.utc)
    try:
        _set_transaction_timeouts(db)
        refunded = db.execute(
            update(RahatAIQuotaLedger)
            .where(
                RahatAIQuotaLedger.request_id == request_id,
                RahatAIQuotaLedger.status == "reserved",
            )
            .values(
                status="refunded",
                refunded_at=current_time,
                updated_at=current_time,
            )
            .returning(
                RahatAIQuotaLedger.learner_id,
                RahatAIQuotaLedger.quota_date,
            )
        ).one_or_none()
        if refunded is None:
            db.commit()
            return False

        db.execute(
            update(RahatAIUsageCounter)
            .where(
                RahatAIUsageCounter.learner_id == refunded.learner_id,
                RahatAIUsageCounter.usage_date == refunded.quota_date,
            )
            .values(
                request_count=case(
                    (RahatAIUsageCounter.request_count > 0,
                     RahatAIUsageCounter.request_count - 1),
                    else_=0,
                ),
                updated_at=current_time,
            )
        )
        db.commit()
        return True
    except Exception:
        db.rollback()
        raise
