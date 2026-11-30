import secrets
import uuid

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.deps import (
    get_class_for_user,
    get_current_user,
    get_db,
    require_class_teacher,
    require_teacher,
)
from app.models import ClassMember, Classroom, User
from app.schemas import ClassCreate, ClassMemberAdd, ClassRead

router = APIRouter(prefix="/api/v1/classes", tags=["classes"])


def _generate_join_code() -> str:
    return secrets.token_hex(4).upper()


@router.post("", response_model=ClassRead, status_code=status.HTTP_201_CREATED)
def create_class(
    payload: ClassCreate,
    current_user: User = Depends(require_teacher),
    db: Session = Depends(get_db),
) -> Classroom:
    code = (payload.join_code or _generate_join_code()).strip().upper()
    existing_code = db.scalar(select(Classroom).where(Classroom.join_code == code))
    if existing_code is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Bu qoşulma kodu artıq istifadə olunur",
        )

    classroom = Classroom(
        name=payload.name.strip(),
        description=payload.description,
        join_code=code,
        teacher_id=current_user.id,
    )
    db.add(classroom)
    db.commit()
    db.refresh(classroom)
    return classroom


@router.get("", response_model=list[ClassRead])
def list_classes(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[Classroom]:
    if current_user.role == "teacher":
        return list(db.scalars(select(Classroom).where(Classroom.teacher_id == current_user.id)).all())

    stmt = (
        select(Classroom)
        .join(ClassMember, ClassMember.class_id == Classroom.id)
        .where(ClassMember.user_id == current_user.id)
    )
    return list(db.scalars(stmt).all())


@router.get("/{class_id}", response_model=ClassRead)
def get_class(
    class_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Classroom:
    return get_class_for_user(class_id, current_user, db)


@router.post("/{class_id}/members", status_code=status.HTTP_201_CREATED)
def add_member(
    class_id: uuid.UUID,
    payload: ClassMemberAdd,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    require_class_teacher(class_id, current_user, db)
    target_user = db.get(User, payload.user_id)
    if target_user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="İstifadəçi tapılmadı")

    existing = db.scalar(
        select(ClassMember).where(
            ClassMember.class_id == class_id,
            ClassMember.user_id == payload.user_id,
        )
    )
    if existing is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="İstifadəçi artıq sinifdədir")

    member = ClassMember(class_id=class_id, user_id=payload.user_id, role=payload.role)
    db.add(member)
    db.commit()
    return {
        "class_id": str(class_id),
        "user_id": str(payload.user_id),
        "role": payload.role,
        "status": "added",
    }


@router.delete("/{class_id}/members/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_member(
    class_id: uuid.UUID,
    user_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    require_class_teacher(class_id, current_user, db)
    db.execute(
        delete(ClassMember).where(
            ClassMember.class_id == class_id,
            ClassMember.user_id == user_id,
        )
    )
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
