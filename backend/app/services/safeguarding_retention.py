"""Retention helpers for safeguarding referrals."""
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import OrganizationMembership, SafeguardingReferral, SafeguardingSystemEvent, User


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


def requeue_unstaffed_safeguarding_referrals(
    db: Session,
    now: datetime | None = None,
) -> int:
    """Return open cases to anonymous director dispatch if the assignee is unavailable."""
    current_time = now or datetime.now(timezone.utc)
    cases = list(db.scalars(
        select(SafeguardingReferral).where(
            SafeguardingReferral.assigned_to.is_not(None),
            SafeguardingReferral.status.in_((
                "pending", "acknowledged", "in_progress", "escalated"
            )),
            SafeguardingReferral.expires_at > current_time,
        ).with_for_update()
    ).all())
    requeued = 0
    for case in cases:
        assignee = db.get(User, case.assigned_to)
        membership = db.scalar(
            select(OrganizationMembership.id).where(
                OrganizationMembership.organization_id == case.organization_id,
                OrganizationMembership.user_id == case.assigned_to,
                OrganizationMembership.role == "psychologist",
                OrganizationMembership.is_active.is_(True),
                OrganizationMembership.ended_at.is_(None),
            )
        )
        if assignee is not None and assignee.is_active and assignee.email_verified and membership is not None:
            continue
        case.assigned_to = None
        case.status = "pending_assignment"
        db.add(
            SafeguardingSystemEvent(
                organization_id=case.organization_id,
                referral_id=case.id,
                actor_kind="system",
                actor_id=None,
                action="safeguarding.referral.unassign",
                details={"reason": "assignee_unavailable"},
            )
        )
        requeued += 1
    return requeued


def requeue_unstaffed_safeguarding_referrals_with_factory(session_factory: Any) -> int:
    with session_factory() as db:
        count = requeue_unstaffed_safeguarding_referrals(db)
        db.commit()
        return count
