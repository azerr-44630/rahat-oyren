import uuid

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.audit import record_audit_log
from app.deps import (
    get_class_for_user,
    get_current_user,
    get_db,
    is_class_teacher,
    require_class_teacher,
)
from app.models import Assignment, User
from app.schemas import AssignmentCreate, AssignmentRead, AssignmentUpdate

router = APIRouter(tags=["assignments"])


@router.post(
    "/api/v1/classes/{class_id}/assignments",
    response_model=AssignmentRead,
    status_code=status.HTTP_201_CREATED,
)
def create_assignment(
    class_id: uuid.UUID,
    payload: AssignmentCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Assignment:
    classroom = require_class_teacher(class_id, current_user, db)
    assignment = Assignment(
        class_id=class_id,
        created_by=current_user.id,
        title=payload.title.strip(),
        instructions=payload.instructions,
        max_score=payload.max_score,
        due_at=payload.due_at,
        is_published=payload.is_published,
    )
    db.add(assignment)
    db.flush()
    record_audit_log(
        db,
        actor_id=current_user.id,
        action="assignment.create",
        target_type="assignment",
        target_id=assignment.id,
        organization_id=classroom.organization_id,
        details={"class_id": str(class_id), "is_published": assignment.is_published},
    )
    db.commit()
    db.refresh(assignment)
    return assignment


@router.get("/api/v1/classes/{class_id}/assignments", response_model=list[AssignmentRead])
def list_assignments(
    class_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[Assignment]:
    classroom = get_class_for_user(class_id, current_user, db)
    stmt = select(Assignment).where(Assignment.class_id == class_id)
    if not is_class_teacher(classroom, current_user, db):
        stmt = stmt.where(Assignment.is_published.is_(True))
    return list(db.scalars(stmt).all())


@router.get("/api/v1/assignments/{assignment_id}", response_model=AssignmentRead)
def get_assignment(
    assignment_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Assignment:
    assignment = db.get(Assignment, assignment_id)
    if assignment is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tapşırıq tapılmadı")
    classroom = get_class_for_user(assignment.class_id, current_user, db)
    if not is_class_teacher(classroom, current_user, db) and not assignment.is_published:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tapşırıq tapılmadı")
    return assignment


@router.patch("/api/v1/assignments/{assignment_id}", response_model=AssignmentRead)
def update_assignment(
    assignment_id: uuid.UUID,
    payload: AssignmentUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Assignment:
    assignment = db.get(Assignment, assignment_id)
    if assignment is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tapşırıq tapılmadı")
    classroom = require_class_teacher(assignment.class_id, current_user, db)

    changes = payload.model_dump(exclude_unset=True)
    if not changes:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="PATCH sorğusunda ən azı bir sahə göstərilməlidir",
        )

    if "title" in changes:
        title = changes["title"]
        if title is None or not title.strip():
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Tapşırıq başlığı boş ola bilməz",
            )
        assignment.title = title.strip()
    if "instructions" in changes:
        assignment.instructions = changes["instructions"]
    if "max_score" in changes:
        assignment.max_score = changes["max_score"]
    if "due_at" in changes:
        assignment.due_at = changes["due_at"]
    if "is_published" in changes:
        if changes["is_published"] is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Dərc statusu boş ola bilməz",
            )
        assignment.is_published = changes["is_published"]

    db.add(assignment)
    record_audit_log(
        db,
        actor_id=current_user.id,
        action="assignment.update",
        target_type="assignment",
        target_id=assignment.id,
        organization_id=classroom.organization_id,
        details={"class_id": str(assignment.class_id), "is_published": assignment.is_published},
    )
    db.commit()
    db.refresh(assignment)
    return assignment


@router.delete("/api/v1/assignments/{assignment_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_assignment(
    assignment_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    assignment = db.get(Assignment, assignment_id)
    if assignment is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tapşırıq tapılmadı")
    classroom = require_class_teacher(assignment.class_id, current_user, db)
    class_id_str = str(assignment.class_id)
    db.delete(assignment)
    record_audit_log(
        db,
        actor_id=current_user.id,
        action="assignment.delete",
        target_type="assignment",
        target_id=assignment_id,
        organization_id=classroom.organization_id,
        details={"class_id": class_id_str},
    )
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
