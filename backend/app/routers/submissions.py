from datetime import datetime, timezone
import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import and_, case, distinct, func, select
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
    AnswerAttempt,
    Assignment,
    AssignmentQuestionSnapshot,
    ClassMember,
    Submission,
    User,
)
from app.schemas import (
    AnswerAttemptCreate,
    AnswerAttemptRead,
    ClassLearningAnalyticsRead,
    ClassLearningAnalyticsStudent,
    StudentLearningHistoryItem,
    SubmissionCreate,
    SubmissionGrade,
    SubmissionRead,
    SubmissionUpdate,
)
from app.services.answer_checker import check_answer

router = APIRouter(tags=["submissions"])


def _require_student(user: User) -> None:
    if user.role != "student":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Bu əməliyyat yalnız şagird hesabı üçündür",
        )


@router.post(
    "/api/v1/assignments/{assignment_id}/questions/{snapshot_id}/answer",
    response_model=AnswerAttemptRead,
    status_code=status.HTTP_201_CREATED,
)
def submit_question_answer(
    assignment_id: uuid.UUID,
    snapshot_id: uuid.UUID,
    payload: AnswerAttemptCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AnswerAttempt:
    """Grade a learner's answer against the immutable server-side snapshot."""
    _require_student(current_user)
    assignment = db.get(Assignment, assignment_id)
    if assignment is None or not assignment.is_published:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tapşırıq tapılmadı")
    classroom = get_class_for_user(assignment.class_id, current_user, db)

    snapshot = db.scalar(
        select(AssignmentQuestionSnapshot)
        .where(
            AssignmentQuestionSnapshot.id == snapshot_id,
            AssignmentQuestionSnapshot.assignment_id == assignment_id,
        )
        .with_for_update()
    )
    if snapshot is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Sual tapılmadı")

    attempts = int(
        db.scalar(
            select(func.count(AnswerAttempt.id)).where(
                AnswerAttempt.snapshot_id == snapshot_id,
                AnswerAttempt.student_id == current_user.id,
            )
        ) or 0
    )
    latest = db.scalar(
        select(AnswerAttempt)
        .where(
            AnswerAttempt.snapshot_id == snapshot_id,
            AnswerAttempt.student_id == current_user.id,
        )
        .order_by(AnswerAttempt.attempt_number.desc())
        .limit(1)
    )
    if attempts >= 3 or (
        latest is not None and latest.result_status in {"correct", "manual_review"}
    ):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Bu sual üzrə cavab cəhdləri tamamlanıb",
        )

    snapshot_data = snapshot.snapshot if isinstance(snapshot.snapshot, dict) else {}
    result = check_answer(
        question_type=str(snapshot_data.get("question_type", "")),
        answer_key=snapshot_data.get("answer_key"),
        submitted_answer=payload.answer,
        options=snapshot_data.get("options"),
    )
    attempt = AnswerAttempt(
        assignment_id=assignment_id,
        snapshot_id=snapshot_id,
        student_id=current_user.id,
        attempt_number=attempts + 1,
        submitted_answer=payload.answer,
        result_status=result.status.value,
        reason_code=result.reason_code,
    )
    db.add(attempt)
    db.flush()
    record_audit_log(
        db,
        actor_id=current_user.id,
        action="answer_attempt.create",
        target_type="answer_attempt",
        target_id=attempt.id,
        organization_id=classroom.organization_id,
        details={
            "assignment_id": str(assignment_id),
            "snapshot_id": str(snapshot_id),
            "attempt_number": attempt.attempt_number,
            "result_status": attempt.result_status,
        },
    )
    db.commit()
    db.refresh(attempt)
    attempts_remaining = max(0, 3 - attempt.attempt_number)
    if attempt.result_status in {"correct", "manual_review"}:
        attempts_remaining = 0
    return AnswerAttemptRead(
        id=attempt.id,
        snapshot_id=attempt.snapshot_id,
        attempt_number=attempt.attempt_number,
        result_status=attempt.result_status,
        attempts_remaining=attempts_remaining,
        created_at=attempt.created_at,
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



@router.get(
    "/api/v1/students/me/learning-history",
    response_model=list[StudentLearningHistoryItem],
)
def get_my_learning_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict]:
    """Return only the authenticated student's own graded question history."""
    _require_student(current_user)
    rows = db.execute(
        select(AnswerAttempt, AssignmentQuestionSnapshot, Assignment)
        .join(
            AssignmentQuestionSnapshot,
            AssignmentQuestionSnapshot.id == AnswerAttempt.snapshot_id,
        )
        .join(Assignment, Assignment.id == AnswerAttempt.assignment_id)
        .where(AnswerAttempt.student_id == current_user.id)
        .order_by(AnswerAttempt.created_at.desc(), AnswerAttempt.id.desc())
        .limit(200)
    ).all()
    history: list[dict] = []
    for attempt, snapshot, assignment in rows:
        data = snapshot.snapshot if isinstance(snapshot.snapshot, dict) else {}
        history.append(
            {
                "attempt_id": attempt.id,
                "assignment_id": assignment.id,
                "assignment_title": assignment.title,
                "snapshot_id": snapshot.id,
                "subject_code": data.get("subject_code"),
                "topic_code": data.get("topic_code"),
                "prompt": data.get("prompt"),
                "question_type": data.get("question_type"),
                "attempt_number": attempt.attempt_number,
                "result_status": attempt.result_status,
                "created_at": attempt.created_at,
            }
        )
    return history


@router.get(
    "/api/v1/classes/{class_id}/learning-analytics",
    response_model=ClassLearningAnalyticsRead,
)
def get_class_learning_analytics(
    class_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ClassLearningAnalyticsRead:
    """Aggregate server-graded outcomes for one class; never expose raw answers."""
    classroom = require_class_teacher(class_id, current_user, db)
    rows = db.execute(
        select(
            User.id.label("student_id"),
            User.display_name.label("student_name"),
            func.count(AnswerAttempt.id).label("attempt_count"),
            func.count(distinct(AnswerAttempt.snapshot_id)).label("questions_attempted"),
            func.coalesce(
                func.sum(case((AnswerAttempt.result_status == "correct", 1), else_=0)),
                0,
            ).label("correct_count"),
            func.coalesce(
                func.sum(case((AnswerAttempt.result_status == "incorrect", 1), else_=0)),
                0,
            ).label("incorrect_count"),
            func.coalesce(
                func.sum(case((AnswerAttempt.result_status == "manual_review", 1), else_=0)),
                0,
            ).label("manual_review_count"),
        )
        .select_from(ClassMember)
        .join(User, User.id == ClassMember.user_id)
        .outerjoin(Assignment, Assignment.class_id == class_id)
        .outerjoin(
            AnswerAttempt,
            and_(
                AnswerAttempt.assignment_id == Assignment.id,
                AnswerAttempt.student_id == User.id,
            ),
        )
        .where(
            ClassMember.class_id == class_id,
            ClassMember.role == "student",
            User.is_active.is_(True),
        )
        .group_by(User.id, User.display_name)
        .order_by(User.display_name, User.id)
    ).all()

    students: list[ClassLearningAnalyticsStudent] = []
    totals = {
        "attempt_count": 0,
        "correct_count": 0,
        "incorrect_count": 0,
        "manual_review_count": 0,
    }
    for row in rows:
        attempt_count = int(row.attempt_count or 0)
        correct_count = int(row.correct_count or 0)
        incorrect_count = int(row.incorrect_count or 0)
        manual_review_count = int(row.manual_review_count or 0)
        graded_count = correct_count + incorrect_count
        students.append(
            ClassLearningAnalyticsStudent(
                student_id=row.student_id,
                student_name=row.student_name,
                attempt_count=attempt_count,
                questions_attempted=int(row.questions_attempted or 0),
                correct_count=correct_count,
                incorrect_count=incorrect_count,
                manual_review_count=manual_review_count,
                accuracy_percent=(
                    round(correct_count * 100 / graded_count, 2)
                    if graded_count
                    else None
                ),
            )
        )
        totals["attempt_count"] += attempt_count
        totals["correct_count"] += correct_count
        totals["incorrect_count"] += incorrect_count
        totals["manual_review_count"] += manual_review_count

    graded_total = totals["correct_count"] + totals["incorrect_count"]
    return ClassLearningAnalyticsRead(
        class_id=class_id,
        student_count=len(students),
        attempt_count=totals["attempt_count"],
        correct_count=totals["correct_count"],
        incorrect_count=totals["incorrect_count"],
        manual_review_count=totals["manual_review_count"],
        accuracy_percent=(
            round(totals["correct_count"] * 100 / graded_total, 2)
            if graded_total
            else None
        ),
        students=students,
    )
