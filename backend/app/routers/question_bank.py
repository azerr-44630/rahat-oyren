import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.audit import record_audit_log
from app.deps import get_current_user, get_db, require_org_role
from app.models import QuestionBankItem, User
from app.schemas import QuestionBankItemCreate, QuestionBankItemRead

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
) -> list[QuestionBankItem]:
    roles = require_org_role(
        organization_id,
        ("director", "deputy", "teacher"),
        current_user,
        db,
    )
    statement = select(QuestionBankItem).where(
        QuestionBankItem.organization_id == organization_id
    )
    if current_user.role != "admin" and "director" not in roles:
        statement = statement.where(QuestionBankItem.created_by == current_user.id)
    statement = statement.order_by(QuestionBankItem.created_at.desc())
    return list(db.scalars(statement).all())
