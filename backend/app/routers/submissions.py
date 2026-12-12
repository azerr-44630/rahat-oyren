from datetime import datetime, timezone
import uuid

from fastapi import APIRouter, Depends, HTTPException, status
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
from app.models import Assignment, Submission, User
from app.schemas import SubmissionCreate, SubmissionGrade, SubmissionRead, SubmissionUpdate

router = APIRouter(tags=["submissions"])


def _require_student(user: User) -> None:
    if user.role != "student":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Bu əməliyyat yalnız şagird hesabı üçündür",
        )


@router.post(
    "/api/v1/assignments/{assignment_id}/submissions",
    response_model=SubmissionRead,
    status_code=status.HTTP_201_CREATED,
)
def create_submission(
    assignment_id: uuid.UUID,
    payload: SubmissionCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Submission:
    _require_student(current_user)
    assignment = db.get(Assignment, assignment_id)
    if assignment is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tapşırıq tapılmadı")
    classroom = get_class_for_user(assignment.class_id, current_user, db)
    if not assignment.is_published and not is_class_teacher(classroom, current_user, db):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tapşırıq tapılmadı")

    existing = db.scalar(
        select(Submission).where(
            Submission.assignment_id == assignment_id,
            Submission.student_id == current_user.id,
        )
    )
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Bu tapşırıq üçün artıq təhvil mövcuddur; yeniləmək üçün PATCH istifadə edin",
        )

    now = datetime.now(timezone.utc)
    sub_status = "submitted" if payload.submit else "draft"
    submission = Submission(
        assignment_id=assignment_id,
        student_id=current_user.id,
        content=payload.content,
        status=sub_status,
        submitted_at=now if payload.submit else None,
    )
    db.add(submission)
    db.flush()
    record_audit_log(
        db,
        actor_id=current_user.id,
        action="submission.create",
        target_type="submission",
        target_id=submission.id,
        organization_id=classroom.organization_id,
        details={
            "assignment_id": str(assignment_id),
            "status": submission.status,
        },
    )
    db.commit()
    db.refresh(submission)
    return submission


@router.get(
    "/api/v1/assignments/{assignment_id}/submissions",
    response_model=list[SubmissionRead],
)
def list_assignment_submissions(
    assignment_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[Submission]:
    assignment = db.get(Assignment, assignment_id)
    if assignment is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tapşırıq tapılmadı")
    require_class_teacher(assignment.class_id, current_user, db)
    return list(db.scalars(select(Submission).where(Submission.assignment_id == assignment_id)).all())


@router.get(
    "/api/v1/assignments/{assignment_id}/submissions/me",
    response_model=SubmissionRead,
)
def get_my_submission(
    assignment_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Submission:
    _require_student(current_user)
    assignment = db.get(Assignment, assignment_id)
    if assignment is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tapşırıq tapılmadı")
    get_class_for_user(assignment.class_id, current_user, db)

    submission = db.scalar(
        select(Submission).where(
            Submission.assignment_id == assignment_id,
            Submission.student_id == current_user.id,
        )
    )
    if submission is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Təhvil işiniz tapılmadı")
    return submission


@router.patch("/api/v1/submissions/{submission_id}", response_model=SubmissionRead)
def update_submission(
    submission_id: uuid.UUID,
    payload: SubmissionUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Submission:
    _require_student(current_user)
    submission = db.scalar(
        select(Submission)
        .where(Submission.id == submission_id)
        .with_for_update()
    )
    if submission is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Təhvil işi tapılmadı")
    if submission.student_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Yalnız öz təhvil işinizi yeniləyə bilərsiniz",
        )
    if submission.status == "reviewed":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Qiymətləndirilmiş təhvil işi artıq dəyişdirilə bilməz",
        )
    assignment = db.get(Assignment, submission.assignment_id)
    if assignment is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tapşırıq tapılmadı")
    classroom = get_class_for_user(assignment.class_id, current_user, db)

    changes = payload.model_dump(exclude_unset=True)
    if not changes:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="PATCH sorğusunda ən azı bir sahə göstərilməlidir",
        )
    if "submit" in changes and changes["submit"] is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Təhvil statusu boş ola bilməz",
        )

    if submission.status == "submitted" and changes.get("submit") is not False:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Göndərilmiş cavabı dəyişmək üçün əvvəlcə qaralamaya qaytarın",
        )

    previous_status = submission.status
    if "content" in changes:
        submission.content = changes["content"]

    if changes.get("submit") is False:
        submission.status = "draft"
        submission.submitted_at = None
    elif changes.get("submit") is True and submission.status == "draft":
        submission.status = "submitted"
        submission.submitted_at = datetime.now(timezone.utc)

    db.add(submission)
    record_audit_log(
        db,
        actor_id=current_user.id,
        action="submission.update",
        target_type="submission",
        target_id=submission.id,
        organization_id=classroom.organization_id,
        details={
            "assignment_id": str(assignment.id),
            "status_before": previous_status,
            "status_after": submission.status,
            "content_changed": "content" in changes,
        },
    )
    db.commit()
    db.refresh(submission)
    return submission


@router.post("/api/v1/submissions/{submission_id}/grade", response_model=SubmissionRead)
def grade_submission(
    submission_id: uuid.UUID,
    payload: SubmissionGrade,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Submission:
    submission = db.scalar(
        select(Submission)
        .where(Submission.id == submission_id)
        .with_for_update()
    )
    if submission is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Təhvil işi tapılmadı")
    assignment = db.get(Assignment, submission.assignment_id)
    if assignment is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tapşırıq tapılmadı")

    classroom = require_class_teacher(assignment.class_id, current_user, db)
    is_correction = submission.status == "reviewed"
    if submission.status not in {"submitted", "reviewed"}:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Yalnız göndərilmiş və ya qiymətləndirilmiş təhvil işi qiymətləndirilə bilər",
        )
    if assignment.max_score is not None and payload.score > assignment.max_score:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Qiymət tapşırığın maksimum balından çox ola bilməz",
        )

    correction_reason = (payload.correction_reason or "").strip()
    if is_correction and not correction_reason:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Qiymət düzəlişi üçün səbəb mütləqdir",
        )
    if not is_correction and payload.correction_reason is not None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Düzəliş səbəbi yalnız əvvəl qiymətləndirilmiş iş üçün verilir",
        )

    now = datetime.now(timezone.utc)
    previous_score = submission.score
    submission.score = payload.score
    submission.feedback = payload.feedback
    submission.status = "reviewed"
    submission.reviewed_at = now
    submission.reviewed_by = current_user.id
    if submission.submitted_at is None:
        submission.submitted_at = now

    db.add(submission)
    record_audit_log(
        db,
        actor_id=current_user.id,
        action="submission.grade.correct" if is_correction else "submission.grade",
        target_type="submission",
        target_id=submission.id,
        organization_id=classroom.organization_id,
        details={
            "assignment_id": str(assignment.id),
            "is_correction": is_correction,
            "score_before": previous_score,
            "score_after": payload.score,
            "correction_reason": correction_reason if is_correction else None,
            "grade_changed_at": now.isoformat(),
        },
    )
    db.commit()
    db.refresh(submission)
    return submission
