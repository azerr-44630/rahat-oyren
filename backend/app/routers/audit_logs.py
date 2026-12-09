import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.deps import get_active_org_roles, get_current_user, get_db, require_org_role
from app.models import AuditLog, OrganizationMembership, User
from app.schemas import AuditLogRead

router = APIRouter(prefix="/api/v1/audit-logs", tags=["audit-logs"])


@router.get("", response_model=list[AuditLogRead])
def list_audit_logs(
    organization_id: uuid.UUID | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[AuditLog]:
    if current_user.role == "admin":
        stmt = select(AuditLog)
        if organization_id is not None:
            stmt = stmt.where(AuditLog.organization_id == organization_id)
        stmt = stmt.order_by(AuditLog.created_at.desc()).limit(limit).offset(offset)
        return list(db.scalars(stmt).all())

    if organization_id is not None:
        require_org_role(organization_id, ("director",), current_user, db)
        stmt = (
            select(AuditLog)
            .where(AuditLog.organization_id == organization_id)
            .order_by(AuditLog.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        return list(db.scalars(stmt).all())

    director_org_ids = list(
        db.scalars(
            select(OrganizationMembership.organization_id)
            .join(User, User.id == OrganizationMembership.user_id)
            .where(
                OrganizationMembership.user_id == current_user.id,
                OrganizationMembership.role == "director",
                OrganizationMembership.is_active.is_(True),
                OrganizationMembership.ended_at.is_(None),
                User.role == "teacher",
            )
        ).all()
    )
    if not director_org_ids:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Audit qeydlərinə baxmaq icazəniz yoxdur",
        )

    stmt = (
        select(AuditLog)
        .where(AuditLog.organization_id.in_(director_org_ids))
        .order_by(AuditLog.created_at.desc())
        .limit(limit)
        .offset(offset)
    )
    return list(db.scalars(stmt).all())


@router.get("/{log_id}", response_model=AuditLogRead)
def get_audit_log(
    log_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AuditLog:
    entry = db.get(AuditLog, log_id)
    if entry is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Audit qeydi tapılmadı"
        )

    if current_user.role == "admin":
        return entry

    if entry.organization_id is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Bu audit qeydinə baxmaq icazəniz yoxdur",
        )

    roles = get_active_org_roles(current_user.id, entry.organization_id, db)
    if "director" not in roles:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Bu audit qeydinə baxmaq icazəniz yoxdur",
        )
    return entry
