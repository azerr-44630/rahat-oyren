import uuid

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.deps import get_class_for_user, get_current_user, get_db, require_class_teacher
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
    require_class_teacher(class_id, current_user, db)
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
    if classroom.teacher_id != current_user.id:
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
    if classroom.teacher_id != current_user.id and not assignment.is_published:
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
    require_class_teacher(assignment.class_id, current_user, db)

    if payload.title is not None:
        assignment.title = payload.title.strip()
    if payload.instructions is not None:
        assignment.instructions = payload.instructions
    if payload.max_score is not None:
        assignment.max_score = payload.max_score
    if payload.due_at is not None:
        assignment.due_at = payload.due_at
    if payload.is_published is not None:
        assignment.is_published = payload.is_published

    db.add(assignment)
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
    require_class_teacher(assignment.class_id, current_user, db)
    db.delete(assignment)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
