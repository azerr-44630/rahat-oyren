from datetime import datetime, timezone
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import and_, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.audit import record_audit_log
from app.deps import (
    get_active_org_roles,
    get_active_organization,
    get_current_user,
    get_db,
    require_admin,
    require_org_role,
)
from app.models import AuditLog, Organization, OrganizationMembership, User
from app.schemas import (
    AuditLogRead,
    OrganizationCreate,
    OrganizationMembershipCreate,
    OrganizationMembershipRead,
    OrganizationRead,
)

router = APIRouter(prefix="/api/v1/organizations", tags=["organizations"])


@router.post("", response_model=OrganizationRead, status_code=status.HTTP_201_CREATED)
def create_organization(
    payload: OrganizationCreate,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> Organization:
    slug = payload.slug.strip().lower()
    existing = db.scalar(select(Organization).where(Organization.slug == slug))
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Bu slug artıq istifadə olunur",
        )

    org = Organization(
        name=payload.name.strip(),
        slug=slug,
        organization_type=payload.organization_type,
    )
    db.add(org)
    db.flush()
    record_audit_log(
        db,
        actor_id=admin.id,
        action="organization.create",
        target_type="organization",
        target_id=org.id,
        organization_id=org.id,
        details={"slug": org.slug, "organization_type": org.organization_type},
    )
    db.commit()
    db.refresh(org)
    return org


@router.get("", response_model=list[OrganizationRead])
def list_organizations(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[Organization]:
    if current_user.role == "admin":
        return list(db.scalars(select(Organization)).all())

    stmt = (
        select(Organization)
        .join(
            OrganizationMembership,
            OrganizationMembership.organization_id == Organization.id,
        )
        .join(User, User.id == OrganizationMembership.user_id)
        .where(
            Organization.is_active.is_(True),
            OrganizationMembership.user_id == current_user.id,
            OrganizationMembership.is_active.is_(True),
            OrganizationMembership.ended_at.is_(None),
            or_(
                and_(
                    User.role == "teacher",
                    OrganizationMembership.role.in_(("director", "deputy", "teacher")),
                ),
                and_(
                    User.role == "student",
                    OrganizationMembership.role == "student",
                ),
            ),
        )
        .distinct()
    )
    return list(db.scalars(stmt).all())


@router.get("/{organization_id}", response_model=OrganizationRead)
def get_organization(
    organization_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Organization:
    org = get_active_organization(organization_id, db)
    if current_user.role == "admin":
        return org
    roles = get_active_org_roles(current_user.id, organization_id, db)
    if not roles:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Bu təşkilata giriş icazəniz yoxdur",
        )
    return org


@router.get("/{organization_id}/members", response_model=list[OrganizationMembershipRead])
def list_organization_members(
    organization_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict]:
    require_org_role(organization_id, ("director", "deputy"), current_user, db)
    stmt = (
        select(OrganizationMembership, User.display_name, User.email)
        .join(User, User.id == OrganizationMembership.user_id)
        .where(
            OrganizationMembership.organization_id == organization_id,
            OrganizationMembership.is_active.is_(True),
            OrganizationMembership.ended_at.is_(None),
        )
    )
    return [
        {
            "id": m.id,
            "organization_id": m.organization_id,
            "user_id": m.user_id,
            "user_display_name": display_name,
            "user_email": email,
            "role": m.role,
            "is_active": m.is_active,
            "joined_at": m.joined_at,
            "ended_at": m.ended_at,
        }
        for m, display_name, email in db.execute(stmt).all()
    ]


@router.post(
    "/{organization_id}/members",
    response_model=OrganizationMembershipRead,
    status_code=status.HTTP_201_CREATED,
)
def add_organization_member(
    organization_id: uuid.UUID,
    payload: OrganizationMembershipCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> OrganizationMembership:
    caller_roles = require_org_role(
        organization_id, ("director", "deputy"), current_user, db
    )

    if current_user.role != "admin":
        if payload.role == "director":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Direktor rolu yalnız admin tərəfindən verilə bilər",
            )
        if "director" in caller_roles:
            if payload.role == "deputy" and payload.user_id == current_user.id:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Direktor özünə müavin rolu təyin edə bilməz",
                )
        elif "deputy" in caller_roles:
            if payload.role != "student":
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Müavin yalnız şagird üzvlüyü əlavə edə bilər",
                )

    target_user = db.get(User, payload.user_id)
    if target_user is None or not target_user.is_active:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="İstifadəçi tapılmadı və ya aktiv deyil",
        )

    expected_account_role = "student" if payload.role == "student" else "teacher"
    if target_user.role != expected_account_role:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                "Təşkilat rolu hesabın əsas rolu ilə uyğun gəlmir. "
                "Şagird üzvlüyü üçün şagird, rəhbərlik və müəllim rolları üçün "
                "müəllim hesabı tələb olunur."
            ),
        )

    existing = db.scalar(
        select(OrganizationMembership).where(
            OrganizationMembership.organization_id == organization_id,
            OrganizationMembership.user_id == payload.user_id,
            OrganizationMembership.role == payload.role,
            OrganizationMembership.is_active.is_(True),
            OrganizationMembership.ended_at.is_(None),
        )
    )
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="İstifadəçinin bu təşkilatda həmin rolu artıq aktivdir",
        )

    membership = OrganizationMembership(
        organization_id=organization_id,
        user_id=payload.user_id,
        role=payload.role,
        is_active=True,
    )
    db.add(membership)
    try:
        db.flush()
        record_audit_log(
            db,
            actor_id=current_user.id,
            action="organization_member.add",
            target_type="organization_membership",
            target_id=membership.id,
            organization_id=organization_id,
            details={"user_id": str(payload.user_id), "role": payload.role},
        )
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Təşkilat üzvlüyü qaydası pozuldu (məktəb rəhbərliyi məhdudiyyəti)",
        ) from exc
    db.refresh(membership)
    return membership


@router.delete(
    "/{organization_id}/members/{membership_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def end_organization_member(
    organization_id: uuid.UUID,
    membership_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    caller_roles = require_org_role(
        organization_id, ("director",), current_user, db
    )
    membership = db.get(OrganizationMembership, membership_id)
    if (
        membership is None
        or membership.organization_id != organization_id
        or not membership.is_active
        or membership.ended_at is not None
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Aktiv üzvlük tapılmadı",
        )

    if "admin" not in caller_roles and membership.role == "director":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Direktor üzvlüyü yalnız admin tərəfindən bitirilə bilər",
        )

    membership.is_active = False
    membership.ended_at = datetime.now(timezone.utc)
    db.add(membership)
    record_audit_log(
        db,
        actor_id=current_user.id,
        action="organization_member.end",
        target_type="organization_membership",
        target_id=membership.id,
        organization_id=organization_id,
        details={"user_id": str(membership.user_id), "role": membership.role},
    )
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/{organization_id}/audit-logs", response_model=list[AuditLogRead])
def list_organization_audit_logs(
    organization_id: uuid.UUID,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[AuditLog]:
    require_org_role(organization_id, ("director",), current_user, db)
    stmt = (
        select(AuditLog)
        .where(AuditLog.organization_id == organization_id)
        .order_by(AuditLog.created_at.desc())
        .limit(limit)
        .offset(offset)
    )
    return list(db.scalars(stmt).all())
