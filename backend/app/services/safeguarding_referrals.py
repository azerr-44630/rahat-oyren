"""Privacy-minimizing creation of AI-triggered school safeguarding referrals."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
import uuid

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.services.safeguarding_notifications import (
    enqueue_safeguarding_notification,
    enqueue_school_lead_notifications,
)
from app.models import (
    Classroom,
    Organization,
    OrganizationMembership,
    SafeguardingReferral,
    SafeguardingSystemEvent,
    User,
)


_OPEN_STATUSES = (
    "pending_assignment", "pending", "acknowledged", "in_progress", "escalated"
)
_LEVEL_RANK = {"support": 1, "serious": 2, "urgent": 3}


def _school_for_learner(
    db: Session,
    learner: User,
    class_id: uuid.UUID | None,
) -> uuid.UUID | None:
    """Resolve one school only; never fan a child's referral out across schools."""
    memberships = list(db.scalars(
        select(OrganizationMembership.organization_id)
        .join(Organization, Organization.id == OrganizationMembership.organization_id)
        .where(
            OrganizationMembership.user_id == learner.id,
            OrganizationMembership.role == "student",
            OrganizationMembership.is_active.is_(True),
            OrganizationMembership.ended_at.is_(None),
            Organization.organization_type == "school",
            Organization.is_active.is_(True),
        )
        .distinct()
    ).all())
    if class_id is not None:
        classroom = db.get(Classroom, class_id)
        if classroom is None or classroom.organization_id not in memberships:
            return None
        return classroom.organization_id
    return memberships[0] if len(memberships) == 1 else None


def _active_psychologists(db: Session, organization_id: uuid.UUID) -> list[uuid.UUID]:
    return list(db.scalars(
        select(OrganizationMembership.user_id)
        .join(User, User.id == OrganizationMembership.user_id)
        .where(
            OrganizationMembership.organization_id == organization_id,
            OrganizationMembership.role == "psychologist",
            OrganizationMembership.is_active.is_(True),
            OrganizationMembership.ended_at.is_(None),
            User.role == "teacher",
            User.is_active.is_(True),
            User.email_verified.is_(True),
        )
        .order_by(OrganizationMembership.joined_at, OrganizationMembership.user_id)
    ).all())


def create_or_update_ai_safeguarding_referral(
    db: Session,
    learner: User,
    risk,
    *,
    class_id: uuid.UUID | None,
    retention_days: int,
) -> SafeguardingReferral | None:
    """Persist only structured risk metadata after the safeguarding flag is enabled.

    No learner message, transcript, free-text explanation, diagnosis, or model
    output is stored. Ambiguous multi-school membership is deliberately not
    broadcast; an explicitly selected class can resolve the school.
    """
    organization_id = _school_for_learner(db, learner, class_id)
    if organization_id is None:
        return None

    level_value = getattr(risk.level, "value", str(risk.level))
    level = (
        "urgent" if level_value == "critical"
        else "serious" if level_value == "high"
        else "support"
    )
    categories = sorted({str(value)[:60] for value in (risk.categories or []) if value})
    reason_codes = sorted({str(value)[:100] for value in (risk.reason_codes or []) if value})
    psychologists = _active_psychologists(db, organization_id)
    now = datetime.now(timezone.utc)

    case = db.scalar(
        select(SafeguardingReferral)
        .where(
            SafeguardingReferral.organization_id == organization_id,
            SafeguardingReferral.learner_id == learner.id,
            SafeguardingReferral.status.in_(_OPEN_STATUSES),
        )
        .with_for_update()
    )
    previous_assignee = case.assigned_to if case is not None else None
    previous_level = case.risk_level if case is not None else None

    if case is not None:
        if _LEVEL_RANK[level] > _LEVEL_RANK[case.risk_level]:
            case.risk_level = level
        case.categories = sorted(set(case.categories or []).union(categories))
        case.reason_codes = sorted(set(case.reason_codes or []).union(reason_codes))
        if case.assigned_to not in psychologists:
            case.assigned_to = psychologists[0] if len(psychologists) == 1 else None
            if case.assigned_to is None:
                case.status = "pending_assignment"
                case.assigned_at = None
                case.acknowledged_at = None
            else:
                case.assigned_at = now
                case.acknowledged_at = None
                if case.status in {"pending_assignment", "escalated"}:
                    case.status = "pending"
        existing_expiry = case.expires_at
        if existing_expiry.tzinfo is None:
            existing_expiry = existing_expiry.replace(tzinfo=timezone.utc)
        case.expires_at = max(existing_expiry, now + timedelta(days=retention_days))
        action = "safeguarding.referral.update"
    else:
        case = SafeguardingReferral(
            organization_id=organization_id,
            learner_id=learner.id,
            created_by=learner.id,
            assigned_to=psychologists[0] if len(psychologists) == 1 else None,
            source="ai_signal",
            risk_level=level,
            categories=categories,
            reason_codes=reason_codes,
            status="pending" if len(psychologists) == 1 else "pending_assignment",
            assigned_at=now if len(psychologists) == 1 else None,
            expires_at=now + timedelta(days=retention_days),
        )
        try:
            with db.begin_nested():
                db.add(case)
                db.flush()
        except IntegrityError:
            case = db.scalar(
                select(SafeguardingReferral)
                .where(
                    SafeguardingReferral.organization_id == organization_id,
                    SafeguardingReferral.learner_id == learner.id,
                    SafeguardingReferral.status.in_(_OPEN_STATUSES),
                )
                .with_for_update()
            )
            if case is None:
                raise
            previous_assignee = case.assigned_to
            previous_level = case.risk_level
            if _LEVEL_RANK[level] > _LEVEL_RANK[case.risk_level]:
                case.risk_level = level
            case.categories = sorted(set(case.categories or []).union(categories))
            case.reason_codes = sorted(set(case.reason_codes or []).union(reason_codes))
            if case.assigned_to not in psychologists:
                case.assigned_to = psychologists[0] if len(psychologists) == 1 else None
                if case.assigned_to is not None:
                    case.assigned_at = now
                    case.acknowledged_at = None
                    if case.status in {"pending_assignment", "escalated"}:
                        case.status = "pending"
                else:
                    case.status = "pending_assignment"
                    case.assigned_at = None
                    case.acknowledged_at = None
            existing_expiry = case.expires_at
            if existing_expiry.tzinfo is None:
                existing_expiry = existing_expiry.replace(tzinfo=timezone.utc)
            case.expires_at = max(existing_expiry, now + timedelta(days=retention_days))
            action = "safeguarding.referral.update"
        else:
            action = "safeguarding.referral.create"

    # Keep AI-created audit events outside the general school audit log:
    # a learner actor_id there would reveal the child's identity to directors.
    db.add(
        SafeguardingSystemEvent(
            organization_id=organization_id,
            referral_id=case.id,
            actor_kind="system",
            actor_id=None,
            action=action,
            details={"risk_level": case.risk_level, "source": "ai_signal"},
        )
    )
    if action == "safeguarding.referral.create":
        if case.assigned_to is not None:
            enqueue_safeguarding_notification(db, case, case.assigned_to, "assignment")
        if case.risk_level == "urgent":
            enqueue_school_lead_notifications(db, case, "urgent")
        elif case.assigned_to is None:
            enqueue_school_lead_notifications(db, case, "new_referral")
    else:
        if case.risk_level == "urgent" and previous_level != "urgent":
            enqueue_school_lead_notifications(db, case, "urgent")
        if case.assigned_to is not None and case.assigned_to != previous_assignee:
            enqueue_safeguarding_notification(db, case, case.assigned_to, "assignment")
        elif (
            previous_assignee is not None
            and case.assigned_to is None
            and not (case.risk_level == "urgent" and previous_level != "urgent")
        ):
            enqueue_school_lead_notifications(db, case, "escalation")
    db.commit()
    db.refresh(case)
    return case
