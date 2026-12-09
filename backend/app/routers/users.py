from typing import Literal
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.deps import get_current_user, get_db, require_org_role
from app.models import OrganizationMembership, User
from app.schemas import UserLookupRead, UserRead, UserUpdate

router = APIRouter(prefix="/api/v1/users", tags=["users"])


@router.get("/me", response_model=UserRead)
def read_me(current_user: User = Depends(get_current_user)) -> User:
    return current_user


@router.patch("/me", response_model=UserRead)
def update_me(
    payload: UserUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> User:
    changes = payload.model_dump(exclude_unset=True)
    if not changes:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="PATCH sorğusunda ən azı bir sahə göstərilməlidir",
        )

    if "display_name" in changes:
        display_name = changes["display_name"]
        if display_name is None or not display_name.strip():
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Ad boş ola bilməz",
            )
        current_user.display_name = display_name.strip()
    db.add(current_user)
    db.commit()
    db.refresh(current_user)
    return current_user


@router.get("/lookup", response_model=list[UserLookupRead])
def lookup_users(
    q: str = Query(min_length=2, max_length=120),
    organization_id: uuid.UUID | None = Query(default=None),
    role: Literal["teacher", "student"] | None = Query(default=None),
    include_unassigned: bool = Query(default=False),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[User]:
    normalized_query = q.strip()
    if len(normalized_query) < 2:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Axtarış üçün ən azı 2 qeyri-boş simvol daxil edin",
        )

    stmt = select(User).where(User.is_active.is_(True))

    if current_user.role != "admin":
        if organization_id is None or role is None:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="İstifadəçi axtarışı üçün təşkilat və hesab rolu konteksti tələb olunur",
            )

        caller_roles = require_org_role(
            organization_id,
            ("director", "deputy", "teacher"),
            current_user,
            db,
        )
        if include_unassigned and not caller_roles.intersection({"director", "deputy"}):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Təyin edilməmiş hesabları yalnız məktəb rəhbərliyi axtara bilər",
            )

        allowed_membership_roles = (
            ("director", "deputy", "teacher") if role == "teacher" else ("student",)
        )
        organization_user_ids = (
            select(OrganizationMembership.user_id)
            .where(
                OrganizationMembership.organization_id == organization_id,
                OrganizationMembership.role.in_(allowed_membership_roles),
                OrganizationMembership.is_active.is_(True),
                OrganizationMembership.ended_at.is_(None),
            )
        )
        if include_unassigned:
            # Never expose an account associated with another tenant, including old memberships.
            any_organization_user_ids = select(OrganizationMembership.user_id)
            stmt = stmt.where(
                User.id.in_(organization_user_ids)
                | ~User.id.in_(any_organization_user_ids)
            )
        else:
            stmt = stmt.where(User.id.in_(organization_user_ids))

        stmt = stmt.where(User.role == role)

    elif role is not None:
        stmt = stmt.where(User.role == role)

    pattern = f"%{normalized_query}%"
    stmt = (
        stmt.where(
            User.is_active.is_(True),
            (User.email.ilike(pattern) | User.display_name.ilike(pattern)),
        )
        .order_by(User.display_name.asc())
        .limit(10)
    )
    return list(db.scalars(stmt).all())
