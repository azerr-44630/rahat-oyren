"""Durable, privacy-minimized safeguarding email notifications."""
from datetime import datetime, timedelta, timezone
from typing import Any
import uuid

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.email_service import send_safeguarding_alert_email
from app.models import (
    OrganizationMembership,
    SafeguardingNotification,
    SafeguardingReferral,
    SafeguardingSystemEvent,
    User,
)


def enqueue_safeguarding_notification(
    db: Session,
    referral: SafeguardingReferral,
    recipient_user_id: uuid.UUID,
    kind: str,
) -> SafeguardingNotification | None:
    recipient = db.get(User, recipient_user_id)
    if recipient is None or not recipient.is_active or not recipient.email_verified:
        return None
    existing = db.scalar(
        select(SafeguardingNotification).where(
            SafeguardingNotification.referral_id == referral.id,
            SafeguardingNotification.recipient_user_id == recipient_user_id,
            SafeguardingNotification.kind == kind,
        )
    )
    now = datetime.now(timezone.utc)
    if existing is not None:
        # A later assignment is a new notification event even when the same
        # psychologist is selected again after escalation. Re-queue both
        # failed and previously sent rows; keep pending rows deduplicated.
        if existing.status in {"failed", "sent"}:
            existing.status = "pending"
            existing.attempts = 0
            existing.next_attempt_at = now
            existing.sent_at = None
            existing.last_error = None
        return existing
    notification = SafeguardingNotification(
        organization_id=referral.organization_id,
        referral_id=referral.id,
        recipient_user_id=recipient_user_id,
        kind=kind,
        status="pending",
        attempts=0,
        next_attempt_at=now,
    )
    try:
        with db.begin_nested():
            db.add(notification)
            db.flush()
    except IntegrityError:
        return db.scalar(
            select(SafeguardingNotification).where(
                SafeguardingNotification.referral_id == referral.id,
                SafeguardingNotification.recipient_user_id == recipient_user_id,
                SafeguardingNotification.kind == kind,
            )
        )
    return notification


def enqueue_school_lead_notifications(
    db: Session,
    referral: SafeguardingReferral,
    kind: str,
) -> int:
    recipients = list(db.scalars(
        select(OrganizationMembership.user_id)
        .join(User, User.id == OrganizationMembership.user_id)
        .where(
            OrganizationMembership.organization_id == referral.organization_id,
            OrganizationMembership.role.in_(("director", "deputy")),
            OrganizationMembership.is_active.is_(True),
            OrganizationMembership.ended_at.is_(None),
            User.role == "teacher",
            User.is_active.is_(True),
            User.email_verified.is_(True),
        )
        .distinct()
    ).all())
    queued = 0
    for recipient_id in recipients:
        if enqueue_safeguarding_notification(db, referral, recipient_id, kind) is not None:
            queued += 1
    if queued == 0:
        db.add(
            SafeguardingSystemEvent(
                organization_id=referral.organization_id,
                referral_id=referral.id,
                actor_kind="system",
                actor_id=None,
                action="safeguarding.notification.no_recipient",
                details={"kind": kind},
            )
        )
    return queued


def _fallback_failed_psychologist_assignment(
    db: Session,
    notification: SafeguardingNotification,
    reason: str,
) -> None:
    if notification.kind != "assignment":
        return
    case = db.get(SafeguardingReferral, notification.referral_id)
    if (
        case is None
        or case.assigned_to != notification.recipient_user_id
        or case.status != "pending"
        or case.acknowledged_at is not None
    ):
        return
    case.assigned_to = None
    case.assigned_at = None
    case.status = "escalated"
    db.add(
        SafeguardingSystemEvent(
            organization_id=case.organization_id,
            referral_id=case.id,
            actor_kind="system",
            actor_id=None,
            action="safeguarding.referral.notification_fallback",
            details={"reason": reason},
        )
    )
    enqueue_school_lead_notifications(db, case, "escalation")


def process_pending_safeguarding_notifications(
    db: Session,
    *,
    now: datetime | None = None,
    limit: int = 20,
) -> dict[str, int]:
    current_time = now or datetime.now(timezone.utc)
    pending = list(db.scalars(
        select(SafeguardingNotification)
        .where(
            SafeguardingNotification.status == "pending",
            SafeguardingNotification.next_attempt_at <= current_time,
        )
        .order_by(SafeguardingNotification.created_at.asc())
        .limit(limit)
        .with_for_update(skip_locked=True)
    ).all())
    sent = 0
    failed = 0
    for notification in pending:
        case = db.get(SafeguardingReferral, notification.referral_id)
        case_expiry = case.expires_at if case is not None else None
        if case_expiry is not None and case_expiry.tzinfo is None:
            case_expiry = case_expiry.replace(tzinfo=timezone.utc)
        if case is None or case_expiry <= current_time or case.status == "closed":
            notification.status = "failed"
            notification.last_error = "referral_not_active"
            failed += 1
            continue
        if (
            (notification.kind == "assignment"
             and (case.assigned_to != notification.recipient_user_id or case.status != "pending"))
            or (notification.kind == "new_referral"
                and case.status not in {"pending_assignment", "escalated"})
            or (notification.kind == "escalation"
                and (case.assigned_to is not None or case.status not in {"escalated", "pending_assignment"}))
            or (notification.kind == "urgent" and case.risk_level != "urgent")
        ):
            notification.status = "failed"
            notification.last_error = "notification_no_longer_relevant"
            failed += 1
            continue
        recipient = db.get(User, notification.recipient_user_id)
        if recipient is None or not recipient.is_active or not recipient.email_verified:
            notification.attempts += 1
            notification.status = "failed"
            notification.last_error = "recipient_unavailable"
            failed += 1
            db.add(
                SafeguardingSystemEvent(
                    organization_id=notification.organization_id,
                    referral_id=notification.referral_id,
                    actor_kind="system",
                    actor_id=None,
                    action="safeguarding.notification.failed",
                    details={"kind": notification.kind, "reason": "recipient_unavailable"},
                )
            )
            _fallback_failed_psychologist_assignment(
                db, notification, "recipient_unavailable"
            )
            continue
        try:
            send_safeguarding_alert_email(
                notification.kind,
                recipient.email,
                recipient.display_name,
            )
        except Exception as exc:
            notification.attempts += 1
            notification.last_error = type(exc).__name__[:80]
            if notification.attempts >= 5:
                notification.status = "failed"
                failed += 1
                db.add(
                    SafeguardingSystemEvent(
                        organization_id=notification.organization_id,
                        referral_id=notification.referral_id,
                        actor_kind="system",
                        actor_id=None,
                        action="safeguarding.notification.failed",
                        details={"kind": notification.kind, "reason": notification.last_error},
                    )
                )
                _fallback_failed_psychologist_assignment(
                    db, notification, notification.last_error or "delivery_failed"
                )
            else:
                notification.next_attempt_at = current_time + timedelta(
                    minutes=min(60, 2 ** notification.attempts)
                )
        else:
            notification.attempts += 1
            notification.status = "sent"
            notification.sent_at = current_time
            notification.last_error = None
            sent += 1
            db.add(
                SafeguardingSystemEvent(
                    organization_id=notification.organization_id,
                    referral_id=notification.referral_id,
                    actor_kind="system",
                    actor_id=None,
                    action="safeguarding.notification.sent",
                    details={"kind": notification.kind},
                )
            )
    return {"sent": sent, "failed": failed, "pending": len(pending) - sent - failed}


def process_pending_safeguarding_notifications_with_factory(session_factory: Any) -> dict[str, int]:
    with session_factory() as db:
        result = process_pending_safeguarding_notifications(db)
        db.commit()
        return result
