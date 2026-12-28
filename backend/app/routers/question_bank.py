from datetime import datetime, timezone
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.audit import record_audit_log
from app.deps import get_current_user, get_db, require_org_role
from app.models import QuestionBankItem, User
from app.schemas import (
    QuestionBankItemCreate,
    QuestionBankItemRead,
    QuestionBankPedagogicalReview,
    QuestionBankRightsReview,
)

router = APIRouter(prefix="/api/v1/question-bank/items", tags=["question-bank"])


@router.post("", response_model=QuestionBankItemRead, status_code=status.HTTP_201_CREATED)
def create_question_bank_item(
    payload: QuestionBankItemCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> QuestionBankItem:
    require_org_role(
        payload.organization_id,
        ("director", "teacher"),
        current_user,
        db,
    )
    prompt = payload.prompt.strip()
    if not prompt:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Sual mətni boş ola bilməz",
        )

    item = QuestionBankItem(
        organization_id=payload.organization_id,
        created_by=current_user.id,
        subject_code="az-math",
        grade_level=payload.grade_level,
        topic_code=payload.topic_code.strip() if payload.topic_code and payload.topic_code.strip() else None,
        learning_outcome_code=(
            payload.learning_outcome_code.strip()
            if payload.learning_outcome_code and payload.learning_outcome_code.strip()
            else None
        ),
        question_type=payload.question_type,
        prompt=prompt,
        options=[option.model_dump() for option in payload.options] if payload.options else None,
        answer_key=payload.answer_key,
        source_reference=payload.source_reference.strip() if payload.source_reference else None,
        license_reference=payload.license_reference.strip() if payload.license_reference else None,
        rights_status="review_required",
        review_status="draft",
    )
    db.add(item)
    db.flush()
    record_audit_log(
        db,
        actor_id=current_user.id,
        action="question_bank_item.create",
        target_type="question_bank_item",
        target_id=item.id,
        organization_id=item.organization_id,
        details={
            "grade_level": item.grade_level,
            "topic_code": item.topic_code,
            "learning_outcome_code": item.learning_outcome_code,
            "question_type": item.question_type,
            "rights_status": item.rights_status,
            "review_status": item.review_status,
        },
    )
    db.commit()
    db.refresh(item)
    return item


@router.get("", response_model=list[QuestionBankItemRead])
def list_question_bank_items(
    organization_id: uuid.UUID = Query(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict]:
    roles = require_org_role(
        organization_id,
        ("director", "deputy", "teacher"),
        current_user,
        db,
    )
    statement = select(QuestionBankItem).where(
        QuestionBankItem.organization_id == organization_id
    )
    statement = statement.order_by(QuestionBankItem.created_at.desc())
    items = list(db.scalars(statement).all())
    return [
        {
            **QuestionBankItemRead.model_validate(item).model_dump(),
            "can_review_pedagogy": (
                "teacher" in roles
                and item.created_by != current_user.id
                and item.review_status == "draft"
            ),
            "can_review_rights": (
                (current_user.role == "admin" or "director" in roles)
                and item.created_by != current_user.id
                and item.review_status != "retired"
            ),
        }
        for item in items
    ]


@router.post("/{item_id}/pedagogical-review", response_model=QuestionBankItemRead)
def review_question_pedagogy(
    item_id: uuid.UUID,
    payload: QuestionBankPedagogicalReview,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> QuestionBankItem:
    item = db.scalar(
        select(QuestionBankItem).where(QuestionBankItem.id == item_id).with_for_update()
    )
    if item is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Sual tapılmadı")

    roles = require_org_role(
        item.organization_id,
        ("teacher",),
        current_user,
        db,
    )
    if "teacher" not in roles:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Müəllim səlahiyyəti tələb olunur")
    if item.created_by == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Sualı yaradan şəxs həmin sualın pedaqoji yoxlayıcısı ola bilməz",
        )
    if item.review_status == "retired":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Arxivləşdirilmiş sual yenidən təsdiqlənə bilməz",
        )

    now = datetime.now(timezone.utc)
    if payload.decision == "reject":
        item.review_status = "retired"
        item.pedagogical_reviewed_by = current_user.id
        item.pedagogical_reviewed_at = now
    else:
        item.pedagogical_reviewed_by = current_user.id
        item.pedagogical_reviewed_at = now
        item.review_status = (
            "approved"
            if item.rights_status == "verified_commercial"
            and item.rights_verified_by is not None
            else "teacher_reviewed"
        )

    db.add(item)
    record_audit_log(
        db,
        actor_id=current_user.id,
        action="question_bank_item.pedagogical_review",
        target_type="question_bank_item",
        target_id=item.id,
        organization_id=item.organization_id,
        details={
            "decision": payload.decision,
            "review_status": item.review_status,
            "comment": payload.comment,
        },
    )
    db.commit()
    db.refresh(item)
    return item


@router.post("/{item_id}/rights-review", response_model=QuestionBankItemRead)
def review_question_rights(
    item_id: uuid.UUID,
    payload: QuestionBankRightsReview,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> QuestionBankItem:
    item = db.scalar(
        select(QuestionBankItem).where(QuestionBankItem.id == item_id).with_for_update()
    )
    if item is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Sual tapılmadı")

    roles = require_org_role(
        item.organization_id,
        ("director",),
        current_user,
        db,
    )
    if current_user.role != "admin" and "director" not in roles:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Lisenziya hüquqlarını təsdiqləmək üçün direktor səlahiyyəti tələb olunur",
        )
    if item.created_by == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Sualı yaradan şəxs həmin sualın hüquq yoxlayıcısı ola bilməz",
        )
    if item.review_status == "retired":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Arxivləşdirilmiş sualın hüquq statusu dəyişdirilə bilməz",
        )

    if payload.source_reference is not None:
        item.source_reference = payload.source_reference.strip()
    license_reference = (
        payload.license_reference.strip()
        if payload.license_reference is not None
        else (item.license_reference or "").strip()
    )
    if payload.rights_status == "verified_commercial":
        if not item.source_reference or not item.source_reference.strip():
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Kommersiya hüququ təsdiqi üçün mənbə istinadı tələb olunur",
            )
        if not license_reference:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Kommersiya hüququ təsdiqi üçün lisenziya istinadı tələb olunur",
            )

    now = datetime.now(timezone.utc)
    item.rights_status = payload.rights_status
    item.license_reference = license_reference or None
    if payload.rights_status == "verified_commercial":
        item.rights_verified_by = current_user.id
        item.rights_verified_at = now
    else:
        item.rights_verified_by = None
        item.rights_verified_at = None

    if item.rights_status == "verified_commercial" and item.pedagogical_reviewed_by is not None:
        item.review_status = "approved"
    elif item.pedagogical_reviewed_by is not None:
        item.review_status = "teacher_reviewed"
    else:
        item.review_status = "draft"

    db.add(item)
    record_audit_log(
        db,
        actor_id=current_user.id,
        action="question_bank_item.rights_review",
        target_type="question_bank_item",
        target_id=item.id,
        organization_id=item.organization_id,
        details={
            "rights_status": item.rights_status,
            "review_status": item.review_status,
            "license_reference_present": bool(item.license_reference),
            "source_reference_present": bool(item.source_reference),
        },
    )
    db.commit()
    db.refresh(item)
    return item
