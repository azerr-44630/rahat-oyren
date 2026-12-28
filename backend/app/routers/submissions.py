from datetime import datetime, timedelta, timezone
import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import and_, case, distinct, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.audit import record_audit_log
from app.deps import (
    get_class_for_user,
    get_current_user,
    get_db,
    is_class_teacher,
    require_class_teacher,
)
from app.rate_limit import consume_rate_limit
from app.models import (
    AnswerAttempt,
    Assignment,
    AssignmentQuestionSnapshot,
    ClassMember,
    RecallReview,
    Submission,
    User,
)
from app.schemas import (
    AnswerAttemptCreate,
    AnswerAttemptRead,
    ClassLearningAnalyticsRead,
    ClassLearningAnalyticsStudent,
    ClassRecallAnalyticsItem,
    ClassRecallAnalyticsRead,
    ClassRecallAnalyticsStudent,
    RecallReviewComplete,
    RecallReviewCreate,
    RecallReviewDeleteRead,
    RecallReviewRead,
    StudentLearningHistoryItem,
    SubmissionCreate,
    SubmissionGrade,
    SubmissionRead,
    SubmissionUpdate,
)
from app.services.answer_checker import check_answer
from app.services.rahat_ai.recall import RecallRating, schedule_next_review

router = APIRouter(tags=["submissions"])


def _normalize_utc(value: datetime) -> datetime:
    """Normalize database datetimes (including SQLite's naive values) to UTC."""
    if value.tzinfo is None or value.utcoffset() is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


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


@router.get(
    "/api/v1/assignments/{assignment_id}/attempts/me",
    response_model=list[AnswerAttemptRead],
)
def list_my_assignment_answer_attempts(
    assignment_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[AnswerAttemptRead]:
    """Return only the current student's safe result history for this assignment."""
    _require_student(current_user)
    assignment = db.get(Assignment, assignment_id)
    if assignment is None or not assignment.is_published:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tapşırıq tapılmadı")
    get_class_for_user(assignment.class_id, current_user, db)
    rows = db.scalars(
        select(AnswerAttempt)
        .where(
            AnswerAttempt.assignment_id == assignment_id,
            AnswerAttempt.student_id == current_user.id,
        )
        .order_by(AnswerAttempt.snapshot_id, AnswerAttempt.attempt_number)
    ).all()
    history: list[AnswerAttemptRead] = []
    for attempt in rows:
        attempts_remaining = max(0, 3 - attempt.attempt_number)
        if attempt.result_status in {"correct", "manual_review"}:
            attempts_remaining = 0
        history.append(
            AnswerAttemptRead(
                id=attempt.id,
                snapshot_id=attempt.snapshot_id,
                attempt_number=attempt.attempt_number,
                result_status=attempt.result_status,
                attempts_remaining=attempts_remaining,
                created_at=attempt.created_at,
            )
        )
    return history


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



RECALL_RETENTION_DAYS = 365


@router.post(
    "/api/v1/students/me/recall/reviews",
    response_model=RecallReviewRead,
    status_code=status.HTTP_201_CREATED,
)
def create_recall_review(
    payload: RecallReviewCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """Schedule the next recall only from the student's latest server-graded answer."""
    _require_student(current_user)
    if not consume_rate_limit(
        db,
        scope="active_recall_review",
        identity=str(current_user.id),
        limit=20,
        window_seconds=60,
    ):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Təkrar cəhdləri çox sıxdır. Bir qədər sonra yenidən yoxlayın.",
        )

    evidence = db.scalar(
        select(AnswerAttempt)
        .where(
            AnswerAttempt.id == payload.evidence_attempt_id,
            AnswerAttempt.student_id == current_user.id,
        )
        .with_for_update()
    )
    if evidence is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cavab sübutu tapılmadı")

    assignment = db.get(Assignment, evidence.assignment_id)
    if assignment is None or not assignment.is_published:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tapşırıq tapılmadı")
    classroom = get_class_for_user(assignment.class_id, current_user, db)
    # Serialize this schedule decision with answer submissions, which lock the
    # same immutable snapshot row before creating a new attempt.
    snapshot = db.scalar(
        select(AssignmentQuestionSnapshot)
        .where(AssignmentQuestionSnapshot.id == evidence.snapshot_id)
        .with_for_update()
    )
    if snapshot is None or snapshot.assignment_id != assignment.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Sual tapılmadı")

    latest_evidence = db.scalar(
        select(AnswerAttempt)
        .where(
            AnswerAttempt.snapshot_id == evidence.snapshot_id,
            AnswerAttempt.student_id == current_user.id,
        )
        .order_by(AnswerAttempt.attempt_number.desc())
        .limit(1)
    )
    if latest_evidence is None or latest_evidence.id != evidence.id:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Təkrar planı üçün həmin sualın son cavab cəhdindən istifadə edin",
        )
    if evidence.result_status == "manual_review":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Müəllim yoxlaması tələb olunan cavab təkrar intervalını dəyişə bilməz",
        )

    existing_review = db.scalar(
        select(RecallReview.id).where(
            RecallReview.evidence_attempt_id == evidence.id
        )
    )
    if existing_review is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Bu cavab sübutu artıq təkrar planında istifadə olunub",
        )

    previous = db.scalar(
        select(RecallReview)
        .where(
            RecallReview.student_id == current_user.id,
            RecallReview.snapshot_id == snapshot.id,
            RecallReview.expires_at > datetime.now(timezone.utc),
        )
        .order_by(RecallReview.reviewed_at.desc(), RecallReview.id.desc())
        .limit(1)
    )
    self_rating = RecallRating(payload.rating)
    # A self-rating cannot turn a server-graded incorrect answer into evidence
    # of successful recall. Incorrect evidence always resets the schedule.
    applied_rating = (
        RecallRating.AGAIN
        if evidence.result_status == "incorrect"
        else self_rating
    )
    reviewed_at = datetime.now(timezone.utc)
    schedule = schedule_next_review(
        reviewed_at=reviewed_at,
        rating=applied_rating,
        previous_interval_days=previous.interval_days if previous else 0,
        consecutive_successes=previous.consecutive_successes if previous else 0,
    )
    expires_at = reviewed_at + timedelta(days=RECALL_RETENTION_DAYS)
    remaining_days = int(
        ((expires_at - timedelta(minutes=1)) - reviewed_at).total_seconds() // 86400
    )
    if remaining_days < 1:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Təkrar qeydlərinin saxlanma müddəti bitmək üzrədir",
        )
    interval_days = min(schedule.interval_days, remaining_days)
    due_at = reviewed_at + timedelta(days=interval_days)
    review = RecallReview(
        student_id=current_user.id,
        snapshot_id=snapshot.id,
        evidence_attempt_id=evidence.id,
        self_rating=self_rating.value,
        applied_rating=schedule.rating.value,
        evidence_result=evidence.result_status,
        interval_days=interval_days,
        consecutive_successes=schedule.consecutive_successes,
        reviewed_at=reviewed_at,
        due_at=due_at,
        expires_at=expires_at,
    )
    db.add(review)
    try:
        db.flush()
    except IntegrityError:
        # The unique evidence constraint also protects concurrent duplicate requests.
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Bu cavab sübutu artıq təkrar planında istifadə olunub",
        )
    record_audit_log(
        db,
        actor_id=current_user.id,
        action="active_recall.review.create",
        target_type="recall_review",
        target_id=review.id,
        organization_id=classroom.organization_id,
        details={
            "snapshot_id": str(snapshot.id),
            "evidence_attempt_id": str(evidence.id),
            "evidence_result": evidence.result_status,
            "self_rating": self_rating.value,
            "applied_rating": schedule.rating.value,
            "interval_days": schedule.interval_days,
        },
    )
    db.commit()
    db.refresh(review)
    data = snapshot.snapshot if isinstance(snapshot.snapshot, dict) else {}
    return {
        "id": review.id,
        "snapshot_id": review.snapshot_id,
        "prompt": data.get("prompt"),
        "question_type": data.get("question_type", ""),
        "options": data.get("options"),
        "subject_code": data.get("subject_code"),
        "topic_code": data.get("topic_code"),
        "self_rating": review.self_rating,
        "applied_rating": review.applied_rating,
        "evidence_result": review.evidence_result,
        "interval_days": review.interval_days,
        "consecutive_successes": review.consecutive_successes,
        "reviewed_at": review.reviewed_at,
        "due_at": review.due_at,
    }


@router.get(
    "/api/v1/students/me/recall",
    response_model=list[RecallReviewRead],
)
def list_my_recall_reviews(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict]:
    """Return the latest non-expired schedule per question for this student."""
    _require_student(current_user)
    now = datetime.now(timezone.utc)
    rows = db.scalars(
        select(RecallReview)
        .where(
            RecallReview.student_id == current_user.id,
            RecallReview.expires_at > now,
        )
        .order_by(RecallReview.reviewed_at.desc(), RecallReview.id.desc())
        .limit(2000)
    ).all()
    latest_by_snapshot: dict[uuid.UUID, RecallReview] = {}
    for row in rows:
        latest_by_snapshot.setdefault(row.snapshot_id, row)
    if not latest_by_snapshot:
        return []
    snapshots = {
        item.id: item
        for item in db.scalars(
            select(AssignmentQuestionSnapshot).where(
                AssignmentQuestionSnapshot.id.in_(list(latest_by_snapshot))
            )
        ).all()
    }
    result: list[dict] = []
    for snapshot_id, review in latest_by_snapshot.items():
        snapshot = snapshots.get(snapshot_id)
        data = snapshot.snapshot if snapshot and isinstance(snapshot.snapshot, dict) else {}
        result.append(
            {
                "id": review.id,
                "snapshot_id": review.snapshot_id,
                "prompt": data.get("prompt"),
                "question_type": data.get("question_type", ""),
                "options": data.get("options"),
                "subject_code": data.get("subject_code"),
                "topic_code": data.get("topic_code"),
                "self_rating": review.self_rating,
                "applied_rating": review.applied_rating,
                "evidence_result": review.evidence_result,
                "interval_days": review.interval_days,
                "consecutive_successes": review.consecutive_successes,
                "reviewed_at": review.reviewed_at,
                "due_at": review.due_at,
            }
        )
    return sorted(result, key=lambda item: (item["due_at"], str(item["snapshot_id"])))


@router.delete(
    "/api/v1/students/me/recall",
    response_model=RecallReviewDeleteRead,
)
def delete_my_recall_reviews(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> RecallReviewDeleteRead:
    """Delete this student's recall schedule and event history on request."""
    _require_student(current_user)
    deleted_count = (
        db.query(RecallReview)
        .filter(RecallReview.student_id == current_user.id)
        .delete(synchronize_session=False)
    )
    record_audit_log(
        db,
        actor_id=current_user.id,
        action="active_recall.review.delete_own",
        target_type="recall_review",
        organization_id=None,
        details={"deleted_count": deleted_count},
    )
    db.commit()
    return RecallReviewDeleteRead(deleted_count=deleted_count)


@router.post(
    "/api/v1/students/me/recall/{review_id}/complete",
    response_model=RecallReviewRead,
    status_code=status.HTTP_201_CREATED,
)
def complete_due_recall_review(
    review_id: uuid.UUID,
    payload: RecallReviewComplete,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """Re-answer a due recall question and append the next schedule event."""
    _require_student(current_user)
    if not consume_rate_limit(
        db,
        scope="active_recall_answer",
        identity=str(current_user.id),
        limit=20,
        window_seconds=60,
    ):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Təkrar cavabları çox sıxdır. Bir qədər sonra yenidən yoxlayın.",
        )

    now = datetime.now(timezone.utc)
    review = db.scalar(
        select(RecallReview)
        .where(
            RecallReview.id == review_id,
            RecallReview.student_id == current_user.id,
            RecallReview.expires_at > now,
        )
        .with_for_update()
    )
    if review is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Təkrar tapşırığı tapılmadı")
    review_due_at = _normalize_utc(review.due_at)
    review_expires_at = _normalize_utc(review.expires_at)
    if review_due_at > now:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Bu sualın təkrar vaxtı hələ çatmayıb",
        )

    snapshot = db.scalar(
        select(AssignmentQuestionSnapshot)
        .where(AssignmentQuestionSnapshot.id == review.snapshot_id)
        .with_for_update()
    )
    if snapshot is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Sual tapılmadı")
    assignment = db.get(Assignment, snapshot.assignment_id)
    if assignment is None or not assignment.is_published:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tapşırıq tapılmadı")
    classroom = get_class_for_user(assignment.class_id, current_user, db)

    latest_review = db.scalar(
        select(RecallReview)
        .where(
            RecallReview.student_id == current_user.id,
            RecallReview.snapshot_id == snapshot.id,
            RecallReview.expires_at > now,
        )
        .order_by(RecallReview.reviewed_at.desc(), RecallReview.id.desc())
        .limit(1)
    )
    if latest_review is None or latest_review.id != review.id:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Bu sual üçün daha yeni təkrar planı mövcuddur",
        )

    completed = db.scalar(
        select(RecallReview.id).where(
            RecallReview.previous_review_id == review.id
        )
    )
    if completed is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Bu təkrar tapşırığı artıq tamamlanıb",
        )

    data = snapshot.snapshot if isinstance(snapshot.snapshot, dict) else {}
    result = check_answer(
        question_type=str(data.get("question_type", "")),
        answer_key=data.get("answer_key"),
        submitted_answer=payload.answer,
        options=data.get("options"),
    )
    if result.status.value == "manual_review":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Bu cavab avtomatik yoxlanıla bilmir və müəllim yoxlaması tələb edir",
        )

    self_rating = RecallRating(payload.rating)
    applied_rating = (
        RecallRating.AGAIN
        if result.status.value == "incorrect"
        else self_rating
    )
    schedule = schedule_next_review(
        reviewed_at=now,
        rating=applied_rating,
        previous_interval_days=review.interval_days,
        consecutive_successes=review.consecutive_successes,
    )
    # Keep the whole event chain within the same provisional retention window.
    # Never schedule a due date beyond the date on which the chain is purged.
    latest_due_at = review_expires_at - timedelta(minutes=1)
    remaining_days = int((latest_due_at - now).total_seconds() // 86400)
    if remaining_days < 1:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Təkrar qeydlərinin saxlanma müddəti bitmək üzrədir",
        )
    interval_days = min(schedule.interval_days, remaining_days)
    due_at = now + timedelta(days=interval_days)

    next_review = RecallReview(
        student_id=current_user.id,
        snapshot_id=snapshot.id,
        evidence_attempt_id=None,
        previous_review_id=review.id,
        self_rating=self_rating.value,
        applied_rating=applied_rating.value,
        evidence_result=result.status.value,
        interval_days=interval_days,
        consecutive_successes=schedule.consecutive_successes,
        reviewed_at=now,
        due_at=due_at,
        expires_at=review_expires_at,
    )
    db.add(next_review)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Bu təkrar tapşırığı artıq tamamlanıb",
        )
    record_audit_log(
        db,
        actor_id=current_user.id,
        action="active_recall.review.complete",
        target_type="recall_review",
        target_id=next_review.id,
        organization_id=classroom.organization_id,
        details={
            "previous_review_id": str(review.id),
            "snapshot_id": str(snapshot.id),
            "result_status": result.status.value,
            "self_rating": self_rating.value,
            "applied_rating": applied_rating.value,
            "interval_days": interval_days,
        },
    )
    db.commit()
    db.refresh(next_review)
    return {
        "id": next_review.id,
        "snapshot_id": next_review.snapshot_id,
        "prompt": data.get("prompt"),
        "question_type": data.get("question_type", ""),
        "options": data.get("options"),
        "subject_code": data.get("subject_code"),
        "topic_code": data.get("topic_code"),
        "self_rating": next_review.self_rating,
        "applied_rating": next_review.applied_rating,
        "evidence_result": next_review.evidence_result,
        "interval_days": next_review.interval_days,
        "consecutive_successes": next_review.consecutive_successes,
        "reviewed_at": next_review.reviewed_at,
        "due_at": next_review.due_at,
    }



@router.get(
    "/api/v1/classes/{class_id}/recall-analytics",
    response_model=ClassRecallAnalyticsRead,
)
def get_class_recall_analytics(
    class_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ClassRecallAnalyticsRead:
    """Show teachers only the latest, non-expired recall schedule per learner/question."""
    require_class_teacher(class_id, current_user, db)
    now = datetime.now(timezone.utc)
    student_rows = db.execute(
        select(User.id, User.display_name)
        .join(ClassMember, ClassMember.user_id == User.id)
        .where(
            ClassMember.class_id == class_id,
            ClassMember.role == "student",
            User.is_active.is_(True),
        )
        .order_by(User.display_name, User.id)
    ).all()
    student_names = {row.id: row.display_name for row in student_rows}
    student_ids = list(student_names)
    if not student_ids:
        return ClassRecallAnalyticsRead(
            class_id=class_id,
            student_count=0,
            due_count=0,
            scheduled_count=0,
            students=[],
        )

    rows = db.execute(
        select(RecallReview, AssignmentQuestionSnapshot)
        .join(
            AssignmentQuestionSnapshot,
            AssignmentQuestionSnapshot.id == RecallReview.snapshot_id,
        )
        .join(Assignment, Assignment.id == AssignmentQuestionSnapshot.assignment_id)
        .where(
            Assignment.class_id == class_id,
            RecallReview.student_id.in_(student_ids),
            RecallReview.expires_at > now,
        )
        .order_by(RecallReview.reviewed_at.desc(), RecallReview.id.desc())
        .limit(2000)
    ).all()

    latest_by_student_question: dict[
        tuple[uuid.UUID, uuid.UUID], tuple[RecallReview, AssignmentQuestionSnapshot]
    ] = {}
    for review, snapshot in rows:
        latest_by_student_question.setdefault(
            (review.student_id, review.snapshot_id),
            (review, snapshot),
        )

    items_by_student: dict[uuid.UUID, list[ClassRecallAnalyticsItem]] = {
        student_id: [] for student_id in student_ids
    }
    due_total = 0
    scheduled_total = 0
    for (student_id, _snapshot_id), (review, snapshot) in latest_by_student_question.items():
        data = snapshot.snapshot if isinstance(snapshot.snapshot, dict) else {}
        due_at = _normalize_utc(review.due_at)
        is_due = due_at <= now
        if is_due:
            due_total += 1
        else:
            scheduled_total += 1
        items_by_student[student_id].append(
            ClassRecallAnalyticsItem(
                review_id=review.id,
                snapshot_id=snapshot.id,
                prompt=data.get("prompt"),
                subject_code=data.get("subject_code"),
                topic_code=data.get("topic_code"),
                evidence_result=review.evidence_result,
                applied_rating=review.applied_rating,
                interval_days=review.interval_days,
                consecutive_successes=review.consecutive_successes,
                reviewed_at=_normalize_utc(review.reviewed_at),
                due_at=due_at,
                status="due" if is_due else "scheduled",
            )
        )

    students = []
    for student_id, student_name in student_names.items():
        items = sorted(
            items_by_student[student_id],
            key=lambda item: (item.due_at, str(item.snapshot_id)),
        )
        student_due = sum(1 for item in items if item.status == "due")
        students.append(
            ClassRecallAnalyticsStudent(
                student_id=student_id,
                student_name=student_name,
                due_count=student_due,
                scheduled_count=len(items) - student_due,
                items=items,
            )
        )

    return ClassRecallAnalyticsRead(
        class_id=class_id,
        student_count=len(students),
        due_count=due_total,
        scheduled_count=scheduled_total,
        students=students,
    )
