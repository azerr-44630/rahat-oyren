import csv
import io
import uuid

from fastapi import APIRouter, Depends, HTTPException, Response, status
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
from app.models import (
    Assignment,
    AssignmentQuestionSnapshot,
    ClassMember,
    QuestionBankItem,
    Submission,
    User,
)
from app.schemas import (
    AssignmentCreate,
    AssignmentQuestionAttach,
    AssignmentQuestionRead,
    AssignmentRead,
    AssignmentUpdate,
)

router = APIRouter(tags=["assignments"])


def _public_question_snapshot(row: AssignmentQuestionSnapshot) -> dict:
    """Return only fields safe for learners and teacher assignment views."""
    return {
        "id": row.id,
        "position": row.position,
        "question_id": row.question_id,
        **{
            key: row.snapshot.get(key)
            for key in (
                "subject_code",
                "grade_level",
                "topic_code",
                "learning_outcome_code",
                "question_type",
                "prompt",
                "options",
            )
        },
    }


@router.post(
    "/api/v1/assignments/{assignment_id}/questions",
    response_model=list[AssignmentQuestionRead],
    status_code=status.HTTP_201_CREATED,
)
def attach_assignment_questions(
    assignment_id: uuid.UUID,
    payload: AssignmentQuestionAttach,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[AssignmentQuestionSnapshot]:
    assignment = db.scalar(
        select(Assignment).where(Assignment.id == assignment_id).with_for_update()
    )
    if assignment is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tapşırıq tapılmadı")
    classroom = require_class_teacher(assignment.class_id, current_user, db)
    if assignment.is_published:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Dərc edilmiş tapşırığa sual əlavə etmək olmaz",
        )
    existing = db.scalar(
        select(AssignmentQuestionSnapshot.id)
        .where(AssignmentQuestionSnapshot.assignment_id == assignment_id)
        .limit(1)
    )
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Tapşırıq üçün sual dəsti artıq yaradılıb; başqa dəst üçün yeni tapşırıq yaradın",
        )

    questions = list(
        db.scalars(
            select(QuestionBankItem).where(
                QuestionBankItem.id.in_(payload.question_ids)
            )
        ).all()
    )
    by_id = {item.id: item for item in questions}
    if len(by_id) != len(payload.question_ids):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Suallardan biri tapılmadı")

    snapshots: list[AssignmentQuestionSnapshot] = []
    for position, question_id in enumerate(payload.question_ids):
        item = by_id[question_id]
        if (
            classroom.organization_id is None
            or item.organization_id != classroom.organization_id
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Sual yalnız aid olduğu təşkilatın sinfinə əlavə edilə bilər",
            )
        if item.review_status != "approved" or item.rights_status != "verified_commercial":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Yalnız pedaqoji və kommersiya hüquqları təsdiqlənmiş suallar əlavə edilə bilər",
            )
        if classroom.grade_level is not None and item.grade_level != classroom.grade_level:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Sualın sinif səviyyəsi tapşırığın sinfi ilə uyğun deyil",
            )
        snapshots.append(
            AssignmentQuestionSnapshot(
                assignment_id=assignment.id,
                question_id=item.id,
                position=position,
                source_updated_at=item.updated_at,
                snapshot={
                    "subject_code": item.subject_code,
                    "grade_level": item.grade_level,
                    "topic_code": item.topic_code,
                    "learning_outcome_code": item.learning_outcome_code,
                    "question_type": item.question_type,
                    "prompt": item.prompt,
                    "options": item.options,
                    "answer_key": item.answer_key,
                    "source_reference": item.source_reference,
                    "license_reference": item.license_reference,
                    "rights_status": item.rights_status,
                    "review_status": item.review_status,
                },
            )
        )
    db.add_all(snapshots)
    db.flush()
    record_audit_log(
        db,
        actor_id=current_user.id,
        action="assignment.questions.attach",
        target_type="assignment",
        target_id=assignment.id,
        organization_id=classroom.organization_id,
        details={"question_count": len(snapshots), "snapshot_ids": [str(x.id) for x in snapshots]},
    )
    db.commit()
    for snapshot in snapshots:
        db.refresh(snapshot)
    return [_public_question_snapshot(snapshot) for snapshot in snapshots]


@router.get(
    "/api/v1/assignments/{assignment_id}/questions",
    response_model=list[AssignmentQuestionRead],
)
def list_assignment_questions(
    assignment_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict]:
    assignment = db.get(Assignment, assignment_id)
    if assignment is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tapşırıq tapılmadı")
    classroom = get_class_for_user(assignment.class_id, current_user, db)
    if not is_class_teacher(classroom, current_user, db) and not assignment.is_published:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tapşırıq tapılmadı")
    rows = db.scalars(
        select(AssignmentQuestionSnapshot)
        .where(AssignmentQuestionSnapshot.assignment_id == assignment_id)
        .order_by(AssignmentQuestionSnapshot.position)
    ).all()
    # Explicit allow-list: answer keys, license/source evidence and review metadata
    # never cross the student-facing API boundary.
    return [_public_question_snapshot(row) for row in rows]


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
