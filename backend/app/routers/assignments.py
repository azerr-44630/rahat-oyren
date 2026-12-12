import csv
import io
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import and_, select
from sqlalchemy.orm import Session

from app.audit import record_audit_log
from app.deps import (
    get_class_for_user,
    get_current_user,
    get_db,
    is_class_teacher,
    require_class_teacher,
)
from app.models import Assignment, ClassMember, Submission, User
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
        topic_code=(payload.topic_code.strip().lower() if payload.topic_code and payload.topic_code.strip() else None),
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
    topic_code: str | None = Query(default=None, max_length=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[Assignment]:
    classroom = get_class_for_user(class_id, current_user, db)
    stmt = select(Assignment).where(Assignment.class_id == class_id)
    if topic_code and topic_code.strip():
        stmt = stmt.where(Assignment.topic_code == topic_code.strip().lower())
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
    if "topic_code" in changes:
        topic_code = changes["topic_code"]
        assignment.topic_code = topic_code.strip().lower() if topic_code and topic_code.strip() else None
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



def _safe_csv_cell(value) -> str:
    text_value = "" if value is None else str(value)
    # Prevent spreadsheet formula execution when exported cells are opened.
    if text_value.lstrip(" \t\r\n")[:1] in {"=", "+", "-", "@", "\t", "\r"}:
        return "'" + text_value
    return text_value


@router.get("/api/v1/classes/{class_id}/gradebook.csv")
def export_class_gradebook(
    class_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    classroom = require_class_teacher(class_id, current_user, db)
    statement = (
        select(
            Assignment.title,
            Assignment.max_score,
            User.display_name,
            Submission.status,
            Submission.score,
            Submission.feedback,
            Submission.submitted_at,
            Submission.reviewed_at,
        )
        .select_from(Assignment)
        .join(ClassMember, ClassMember.class_id == Assignment.class_id)
        .join(User, User.id == ClassMember.user_id)
        .outerjoin(
            Submission,
            and_(
                Submission.assignment_id == Assignment.id,
                Submission.student_id == User.id,
            ),
        )
        .where(
            Assignment.class_id == class_id,
            Assignment.is_published.is_(True),
            ClassMember.role == "student",
        )
        .order_by(Assignment.created_at, User.display_name)
    )
    rows = db.execute(statement).all()

    output = io.StringIO(newline="")
    writer = csv.writer(output, lineterminator="\r\n")
    writer.writerow(
        [
            "Tapşırıq",
            "Şagird",
            "Təhvil statusu",
            "Bal",
            "Maksimum bal",
            "Müəllim rəyi",
            "Göndərilmə vaxtı",
            "Qiymətləndirmə vaxtı",
        ]
    )
    for row in rows:
        writer.writerow(
            [
                _safe_csv_cell(row.title),
                _safe_csv_cell(row.display_name),
                _safe_csv_cell(row.status or "not_submitted"),
                _safe_csv_cell(row.score),
                _safe_csv_cell(row.max_score),
                _safe_csv_cell(row.feedback),
                _safe_csv_cell(row.submitted_at.isoformat() if row.submitted_at else None),
                _safe_csv_cell(row.reviewed_at.isoformat() if row.reviewed_at else None),
            ]
        )

    record_audit_log(
        db,
        actor_id=current_user.id,
        action="class.gradebook.export",
        target_type="class",
        target_id=class_id,
        organization_id=classroom.organization_id,
        details={"row_count": len(rows), "export_format": "csv"},
    )
    db.commit()

    content = "\ufeff" + output.getvalue()
    return Response(
        content=content,
        media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": f'attachment; filename="gradebook-{class_id}.csv"',
            "Cache-Control": "no-store",
            "Pragma": "no-cache",
        },
    )
