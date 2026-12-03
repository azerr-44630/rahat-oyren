from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.deps import get_current_user, get_db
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
    if payload.display_name is not None:
        current_user.display_name = payload.display_name.strip()
    db.add(current_user)
    db.commit()
    db.refresh(current_user)
    return current_user


@router.get("/lookup", response_model=list[UserLookupRead])
def lookup_users(
    q: str = Query(min_length=2, max_length=120),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[User]:
    if current_user.role != "admin":
        has_staff_role = db.scalar(
            select(OrganizationMembership.id).where(
                OrganizationMembership.user_id == current_user.id,
                OrganizationMembership.is_active.is_(True),
                OrganizationMembership.ended_at.is_(None),
                OrganizationMembership.role.in_(("director", "deputy", "teacher")),
            )
        )
        if has_staff_role is None and current_user.role != "teacher":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="İstifadəçi axtarışı üçün icazəniz yoxdur",
            )

    pattern = f"%{q.strip()}%"
    stmt = (
        select(User)
        .where(
            User.is_active.is_(True),
            or_(User.email.ilike(pattern), User.display_name.ilike(pattern)),
        )
        .order_by(User.display_name.asc())
        .limit(10)
    )
    return list(db.scalars(stmt).all())
