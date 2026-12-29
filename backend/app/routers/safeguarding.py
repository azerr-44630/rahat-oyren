"""School psychologist workspace with assignment-scoped student access."""
from datetime import datetime, timezone
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.audit import record_audit_log
from app.deps import get_current_user, get_db, require_org_role
from app.models import Organization, OrganizationMembership, SafeguardingReferral, User
from app.services.safeguarding_notifications import (
    enqueue_safeguarding_notification,
    enqueue_school_lead_notifications,
)
from app.schemas import (
    SafeguardingAssignmentRequest,
    SafeguardingCaseStatusUpdate,
    SafeguardingDispatchRead,
    SafeguardingPsychologistCaseRead,
)

router = APIRouter(prefix="/api/v1/safeguarding", tags=["safeguarding"])


def _require_psychologist(organization_id: uuid.UUID, user: User, db: Session) -> None:
    # Platform admins and ordinary teachers deliberately cannot inspect case data.
    if user.role != "teacher":
        raise HTTPException(status_code=403, detail="Bu məlumatlara yalnız təyin edilmiş məktəb psixoloqu daxil ola bilər")
    roles = require_org_role(organization_id, ("psychologist",), user, db)
    if "psychologist" not in roles:
        raise HTTPException(status_code=403, detail="Bu məktəbdə psixoloq səlahiyyətiniz yoxdur")


def _require_dispatcher(organization_id: uuid.UUID, user: User, db: Session) -> None:
    # Directors can route an anonymous referral, but cannot see the learner identity.
    if user.role != "teacher":
        raise HTTPException(status_code=403, detail="Yönləndirmə səlahiyyəti yoxdur")
    roles = require_org_role(organization_id, ("director", "deputy"), user, db)
    if not roles.intersection({"director", "deputy"}):
        raise HTTPException(status_code=403, detail="Yönləndirmə səlahiyyəti yoxdur")


def _dispatch_read(case: SafeguardingReferral) -> dict:
    return {
        "id": case.id,
        "risk_level": case.risk_level,
        "categories": list(case.categories or []),
        "created_at": case.created_at,
        "status": case.status,
    }


def _psychologist_read(case: SafeguardingReferral, learner_name: str) -> dict:
    return {
        "id": case.id,
        "organization_id": case.organization_id,
        "learner_id": case.learner_id,
        "learner_display_name": learner_name,
        "risk_level": case.risk_level,
        "categories": list(case.categories or []),
        "status": case.status,
        "assigned_at": case.assigned_at,
        "created_at": case.created_at,
        "updated_at": case.updated_at,
        "acknowledged_at": case.acknowledged_at,
        "closed_at": case.closed_at,
        "resolution_code": case.resolution_code,
        "expires_at": case.expires_at,
    }


@router.get("/cases", response_model=list[SafeguardingPsychologistCaseRead])
def list_assigned_safeguarding_cases(
    organization_id: uuid.UUID = Query(...),
    case_status: str = Query(default="pending", pattern="^(pending|acknowledged|in_progress|escalated|closed)$"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_psychologist(organization_id, current_user, db)
    now = datetime.now(timezone.utc)
    rows = db.execute(
        select(SafeguardingReferral, User.display_name)
        .join(User, User.id == SafeguardingReferral.learner_id)
        .where(
            SafeguardingReferral.organization_id == organization_id,
            SafeguardingReferral.assigned_to == current_user.id,
            SafeguardingReferral.status == case_status,
            SafeguardingReferral.expires_at > now,
        )
        .order_by(SafeguardingReferral.created_at.desc())
        .limit(100)
    ).all()
    result = []
    for case, learner_name in rows:
        record_audit_log(
            db,
            actor_id=current_user.id,
            action="safeguarding.referral.read",
            target_type="safeguarding_referral",
            target_id=case.id,
            organization_id=organization_id,
            details={"scope": "assigned_case"},
        )
        result.append(_psychologist_read(case, learner_name))
    db.commit()
    return result


@router.get("/dispatch-queue", response_model=list[SafeguardingDispatchRead])
def list_unassigned_safeguarding_cases(
    organization_id: uuid.UUID = Query(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_dispatcher(organization_id, current_user, db)
    now = datetime.now(timezone.utc)
    cases = list(db.scalars(
        select(SafeguardingReferral)
        .where(
            SafeguardingReferral.organization_id == organization_id,
            SafeguardingReferral.assigned_to.is_(None),
            SafeguardingReferral.status.in_(("pending_assignment", "escalated")),
            SafeguardingReferral.expires_at > now,
        )
        .order_by(SafeguardingReferral.created_at.asc())
        .limit(100)
    ).all())
    for case in cases:
        record_audit_log(
            db,
            actor_id=current_user.id,
            action="safeguarding.referral.dispatch_read",
            target_type="safeguarding_referral",
            target_id=case.id,
            organization_id=organization_id,
            details={"scope": "anonymous_dispatch"},
        )
    db.commit()
    return [_dispatch_read(case) for case in cases]


@router.post("/dispatch-queue/{case_id}/assign", response_model=SafeguardingDispatchRead)
def assign_safeguarding_case(
    case_id: uuid.UUID,
    organization_id: uuid.UUID,
    payload: SafeguardingAssignmentRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_dispatcher(organization_id, current_user, db)
    target = db.scalar(
        select(OrganizationMembership)
        .join(User, User.id == OrganizationMembership.user_id)
        .where(
            OrganizationMembership.organization_id == organization_id,
            OrganizationMembership.user_id == payload.psychologist_user_id,
            OrganizationMembership.role == "psychologist",
            OrganizationMembership.is_active.is_(True),
            OrganizationMembership.ended_at.is_(None),
            User.role == "teacher",
            User.is_active.is_(True),
            User.email_verified.is_(True),
        )
    )
    if target is None:
        raise HTTPException(status_code=404, detail="Aktiv məktəb psixoloqu tapılmadı")
    case = db.scalar(
        select(SafeguardingReferral)
        .where(
            SafeguardingReferral.id == case_id,
            SafeguardingReferral.organization_id == organization_id,
            SafeguardingReferral.assigned_to.is_(None),
            SafeguardingReferral.status.in_(("pending_assignment", "escalated")),
            SafeguardingReferral.expires_at > datetime.now(timezone.utc),
        )
        .with_for_update()
    )
    if case is None:
        raise HTTPException(status_code=404, detail="Yönləndiriləcək müraciət tapılmadı")
    case.assigned_to = payload.psychologist_user_id
    case.status = "pending"
    case.assigned_at = datetime.now(timezone.utc)
    case.acknowledged_at = None
    enqueue_safeguarding_notification(db, case, payload.psychologist_user_id, "assignment")
    record_audit_log(
        db,
        actor_id=current_user.id,
        action="safeguarding.referral.assign",
        target_type="safeguarding_referral",
        target_id=case.id,
        organization_id=organization_id,
        details={"assigned_to": str(payload.psychologist_user_id)},
    )
    db.commit()
    db.refresh(case)
    # The director receives no learner identifier, name, or conversation data.
    return _dispatch_read(case)


@router.patch("/cases/{case_id}", response_model=SafeguardingPsychologistCaseRead)
def update_assigned_safeguarding_case(
    case_id: uuid.UUID,
    organization_id: uuid.UUID,
    payload: SafeguardingCaseStatusUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_psychologist(organization_id, current_user, db)
    case = db.scalar(
        select(SafeguardingReferral)
        .where(
            SafeguardingReferral.id == case_id,
            SafeguardingReferral.organization_id == organization_id,
            SafeguardingReferral.assigned_to == current_user.id,
            SafeguardingReferral.expires_at > datetime.now(timezone.utc),
        )
        .with_for_update()
    )
    if case is None:
        raise HTTPException(status_code=404, detail="Sizə təyin edilmiş müraciət tapılmadı")
    if case.status == "closed":
        raise HTTPException(status_code=409, detail="Bağlanmış müraciət yenidən açıla bilməz")
    allowed = {
        "pending": {"acknowledged", "in_progress", "escalated"},
        "acknowledged": {"in_progress", "escalated", "closed"},
        "in_progress": {"escalated", "closed"},
        "escalated": {"in_progress", "closed"},
    }
    if payload.status not in allowed.get(case.status, set()):
        raise HTTPException(status_code=409, detail="Bu müraciət üçün status keçidi icazəli deyil")
    now = datetime.now(timezone.utc)
    case.status = payload.status
    if payload.status == "escalated":
        case.assigned_to = None
        case.assigned_at = None
        enqueue_school_lead_notifications(db, case, "escalation")
    if payload.status in {"acknowledged", "in_progress"} and case.acknowledged_at is None:
        case.acknowledged_at = now
    if payload.status == "closed":
        case.closed_at = now
        case.resolution_code = payload.resolution_code
    learner = db.get(User, case.learner_id)
    record_audit_log(
        db,
        actor_id=current_user.id,
        action="safeguarding.referral.status_update",
        target_type="safeguarding_referral",
        target_id=case.id,
        organization_id=organization_id,
        details={"status": case.status, "resolution_code": case.resolution_code},
    )
    db.commit()
    db.refresh(case)
    return _psychologist_read(case, learner.display_name if learner else "Şagird")


