"""Authenticated student-facing Rahat AI endpoints."""
from datetime import datetime, timedelta, timezone
import hmac
import logging
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from app.audit import record_audit_log
from app.config import Settings
from app.deps import get_class_for_user, get_current_user, get_db, require_admin, require_org_role
from app.models import (
    RahatAILearningEvent,
    RahatAILearningMemory,
    RahatAIChatSession,
    RahatAIQualityRecord,
    RahatAIReviewCase,
    RahatAIUsageCounter,
    OrganizationMembership,
    Organization,
    RahatAIGuardianConsent,
    User,
)
from app.schemas import (
    RahatAIChatRequest,
    RahatAIChatResponse,
    RahatAIChatSessionCreate,
    RahatAIChatSessionRead,
    RahatAIFeedbackRequest,
    RahatAIFeedbackResponse,
    RahatAIReviewCaseRead,
    RahatAIReviewResolution,
    RahatAISourceRead,
    RahatAILearningSignalCreate,
    RahatAIMemoryUpdate,
    RahatAIPlanRequest,
)
from app.services.rahat_ai.arithmetic_verifier import verify_numeric_equalities
from app.services.rahat_ai.behavior_spec import BEHAVIOR_SPEC_VERSION
from app.services.rahat_ai.brain_map import build_pedagogical_decision_map
from app.services.rahat_ai.chat_retention import purge_expired_ai_records
from app.services.rahat_ai.memory import apply_learning_signals, record_topic_discussed
from app.services.rahat_ai.models import LearningSignal, SupportNeed
from app.services.rahat_ai.openai_service import (
    AIConfigurationError,
    AIContentSafetyError,
    AIProviderError,
    generate_tutor_answer,
)
from app.services.rahat_ai.opportunities import list_ai_opportunities
from app.services.rahat_ai.planner import build_daily_plan
from app.services.rahat_ai.routing import generate_routed_tutor_answer
from app.services.rahat_ai.review_integrity import (
    contains_contact_info,
    content_hmac,
    serialize_context_messages,
)
from app.services.rahat_ai.safety import check_message
from app.services.rahat_ai.scoring import QualityEvent, calculate_internal_score
from app.services.rahat_ai.source_claim_guard import check_unverified_authority_claims
from app.services.rahat_ai.storage import domain_to_memory_record, memory_record_to_domain

logger = logging.getLogger("rahat_oyren.rahat_ai")
router = APIRouter(prefix="/api/v1/ai", tags=["rahat-ai"])


def _require_student(user: User) -> None:
    if user.role != "student":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Rahat AI şagird hesabı üçün aktivdir",
        )


def _require_ai_pilot_access(
    user: User,
    db: Session,
    settings,
    organization_id: uuid.UUID | None = None,
    *,
    lock_consent: bool = False,
) -> uuid.UUID:
    """Fail closed unless exactly one selected active tenant and verified consent exist."""
    _require_student(user)
    if not getattr(settings, "rahat_ai_pilot_enabled", False):
        raise HTTPException(status_code=403, detail="Rahat AI pilotu hazırda aktiv deyil")

    memberships = list(db.scalars(
        select(OrganizationMembership)
        .join(Organization, Organization.id == OrganizationMembership.organization_id)
        .where(
            OrganizationMembership.user_id == user.id,
            OrganizationMembership.role == "student",
            OrganizationMembership.is_active.is_(True),
            OrganizationMembership.ended_at.is_(None),
            Organization.is_active.is_(True),
        )
    ).all())

    if organization_id is None:
        if not memberships:
            raise HTTPException(status_code=403, detail="Aktiv məktəb üzvlüyü tələb olunur")
        if len(memberships) != 1:
            raise HTTPException(
                status_code=400,
                detail="Bir neçə aktiv məktəb üzvlüyü var; organization_id seçilməlidir",
            )
        membership = memberships[0]
    else:
        membership = next(
            (item for item in memberships if item.organization_id == organization_id),
            None,
        )
        if membership is None:
            raise HTTPException(status_code=403, detail="Bu təşkilatda aktiv şagird üzvlüyün yoxdur")

    organization = db.get(Organization, membership.organization_id)
    if organization is None or not organization.ai_pilot_approved:
        raise HTTPException(status_code=403, detail="Təşkilat Rahat AI pilotu üçün təsdiqlənməyib")

    consent_statement = select(RahatAIGuardianConsent).where(
        RahatAIGuardianConsent.organization_id == membership.organization_id,
        RahatAIGuardianConsent.learner_id == user.id,
        RahatAIGuardianConsent.status == "active",
        RahatAIGuardianConsent.revoked_at.is_(None),
    )
    if lock_consent:
        consent_statement = consent_statement.with_for_update()
    consent = db.scalar(consent_statement)
    if consent is None:
        raise HTTPException(status_code=403, detail="Yoxlanılmış valideyn razılığı tələb olunur")
    return membership.organization_id


def require_ai_pilot_context(
    request: Request = None,
    organization_id: uuid.UUID | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> uuid.UUID:
    """FastAPI dependency so direct route unit tests do not need a Request mock."""
    return _require_ai_pilot_access(
        current_user,
        db,
        request.app.state.settings,
        organization_id,
    )


async def require_ai_feedback_context(
    request: Request,
    organization_id: uuid.UUID | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> uuid.UUID:
    """Preserve 503 teacher-sharing configuration semantics before pilot authorization."""
    try:
        body = await request.json()
    except ValueError:
        body = {}
    settings = request.app.state.settings
    if isinstance(body, dict) and body.get("share_with_teacher") is True:
        if not getattr(settings, "rahat_ai_teacher_review_enabled", False):
            raise HTTPException(
                status_code=503,
                detail="Müəllim yoxlamasına paylaşım valideyn/qəyyum razılığı və məktəb qaydaları təsdiqlənənədək bağlıdır",
            )
        if not getattr(settings, "jwt_secret_key", None):
            raise HTTPException(
                status_code=503,
                detail="Müəllim yoxlaması üçün təhlükəsiz təsdiq açarı konfiqurasiya edilməyib",
            )
    return _require_ai_pilot_access(current_user, db, settings, organization_id)



def _require_school_teacher_review_staff(
    organization_id: uuid.UUID,
    current_user: User,
    db: Session,
) -> None:
    """Require a school staff account with an active role in this organization."""
    if current_user.role != "teacher":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Müəllim yoxlamasına yalnız məktəb heyəti daxil ola bilər",
        )
    require_org_role(
        organization_id,
        ("director", "deputy", "teacher"),
        current_user,
        db,
    )


CHAT_SESSION_RETENTION_DAYS = 30
CHAT_SESSION_MAX_MESSAGES = 80


def _purge_expired_ai_records(db: Session, now: datetime | None = None) -> None:
    """Delete expired transcripts opportunistically on every session/chat access."""
    purge_expired_ai_records(db, now=now)


def _session_read(record: RahatAIChatSession) -> RahatAIChatSessionRead:
    return RahatAIChatSessionRead(
        session_id=record.id,
        topic_id=record.topic_id,
        messages=list(record.messages or []),
        created_at=record.created_at,
        expires_at=record.expires_at,
    )


def _session_recent_messages(record: RahatAIChatSession) -> list[dict[str, str]]:
    """Use only server-owned turns; browser-supplied assistant messages are ignored."""
    return list(record.messages or [])[-8:]


def _append_chat_session_turn(
    record: RahatAIChatSession,
    learner_message: str,
    assistant_message: str,
    now: datetime | None = None,
) -> None:
    current_time = now or datetime.now(timezone.utc)
    messages = list(record.messages or [])
    messages.extend([
        {"role": "user", "content": learner_message.strip()[:3000]},
        {"role": "assistant", "content": assistant_message.strip()[:2000]},
    ])
    record.messages = messages[-CHAT_SESSION_MAX_MESSAGES:]
    record.last_activity_at = current_time
    record.expires_at = current_time + timedelta(days=CHAT_SESSION_RETENTION_DAYS)


@router.post(
    "/chat/sessions",
    response_model=RahatAIChatSessionRead,
    status_code=status.HTTP_201_CREATED,
)
def create_rahat_ai_chat_session(
    payload: RahatAIChatSessionCreate,
    request: Request = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    organization_id: uuid.UUID = Depends(require_ai_pilot_context),
):
    """Create transcript storage only after an explicit persistent-storage opt-in."""
    topic_id = " ".join(payload.topic_id.split())[:120]
    if not topic_id:
        raise HTTPException(status_code=422, detail="Mövzu boş ola bilməz")
    now = datetime.now(timezone.utc)
    _purge_expired_ai_records(db, now)
    record = RahatAIChatSession(
        learner_id=current_user.id,
        organization_id=organization_id if isinstance(organization_id, uuid.UUID) else None,
        topic_id=topic_id,
        messages=[],
        last_activity_at=now,
        expires_at=now + timedelta(days=CHAT_SESSION_RETENTION_DAYS),
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return _session_read(record)


@router.get("/chat/sessions/{session_id}", response_model=RahatAIChatSessionRead)
def read_rahat_ai_chat_session(
    session_id: uuid.UUID,
    request: Request = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    organization_id: uuid.UUID = Depends(require_ai_pilot_context),
):
    """Return a transcript only to its owning learner."""
    _purge_expired_ai_records(db)
    record = db.scalar(
        select(RahatAIChatSession)
        .where(
            RahatAIChatSession.id == session_id,
            RahatAIChatSession.learner_id == current_user.id,
        )
        .with_for_update()
    )
    if record is None:
        db.commit()
        raise HTTPException(status_code=404, detail="Söhbət sessiyası tapılmadı")
    if isinstance(organization_id, uuid.UUID):
        if record.organization_id is None:
            # Bind legacy, previously unscoped transcripts to the first verified
            # organization context used to access them.
            record.organization_id = organization_id
        elif record.organization_id != organization_id:
            raise HTTPException(status_code=404, detail="Söhbət sessiyası tapılmadı")
    db.commit()
    return _session_read(record)


@router.delete("/chat/sessions/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_rahat_ai_chat_session(
    session_id: uuid.UUID,
    request: Request = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Permanently delete one learner-owned transcript."""
    record = db.scalar(
        select(RahatAIChatSession)
        .where(
            RahatAIChatSession.id == session_id,
            RahatAIChatSession.learner_id == current_user.id,
        )
        .with_for_update()
    )
    if record is None:
        raise HTTPException(status_code=404, detail="Söhbət sessiyası tapılmadı")
    record_audit_log(
        db,
        actor_id=current_user.id,
        action="rahat_ai.chat_session.delete",
        target_type="rahat_ai_chat_session",
        target_id=record.id,
        organization_id=record.organization_id,
        details={"topic_id": record.topic_id},
    )
    db.delete(record)
    db.commit()
    return None


def _get_or_create_memory(db: Session, user: User) -> RahatAILearningMemory:
    # Atomic insert avoids duplicate-memory races when a student opens two sessions.
    statement = (
        pg_insert(RahatAILearningMemory)
        .values(
            id=uuid.uuid4(),
            learner_id=user.id,
            topics={},
            helpful_explanation_styles=[],
            learner_stated_interests=[],
            humor_preference="unknown",
        )
        .on_conflict_do_nothing(index_elements=["learner_id"])
    )
    db.execute(statement)
    record = db.scalar(
        select(RahatAILearningMemory).where(RahatAILearningMemory.learner_id == user.id)
    )
    if record is None:
        raise RuntimeError("Rahat AI öyrənmə yaddaşı yaradıla bilmədi")
    return record


def _memory_response(record: RahatAILearningMemory, learner_id: str) -> dict:
    memory = memory_record_to_domain(record, learner_id)
    return {
        "topics": [
            {
                "topic_id": topic.topic_id,
                "status": topic.status.value,
                "independent_successes": topic.independent_successes,
                "supported_successes": topic.supported_successes,
                "recent_errors": topic.recent_errors,
            }
            for topic in memory.topics
        ],
        "helpful_explanation_styles": list(memory.helpful_explanation_styles),
        "learner_stated_interests": list(memory.learner_stated_interests),
        "humor_preference": memory.humor_preference,
        "updated_at": record.updated_at,
    }


def _load_topic_signals(db: Session, user: User, topic_id: str) -> list[LearningSignal]:
    rows = db.scalars(
        select(RahatAILearningEvent)
        .where(
            RahatAILearningEvent.learner_id == user.id,
            (RahatAILearningEvent.topic_id == topic_id)
            | (RahatAILearningEvent.topic_id.is_(None)),
        )
        .order_by(RahatAILearningEvent.created_at.desc())
        .limit(20)
    ).all()
    return [
        LearningSignal(kind=row.event_type, topic_id=row.topic_id or topic_id)
        for row in reversed(rows)
    ]


def _build_plan(db: Session, user: User, topic_id: str):
    record = _get_or_create_memory(db, user)
    memory = memory_record_to_domain(record, str(user.id))
    signals = _load_topic_signals(db, user, topic_id)
    plan = build_daily_plan(memory, topic_id, signals)
    decision_map = build_pedagogical_decision_map(memory, topic_id, plan, signals)
    return record, memory, signals, plan, decision_map


def _consume_daily_quota(db: Session, user: User, daily_limit: int) -> None:
    """Atomic PostgreSQL upsert; the quota is per learner and UTC day."""
    today = datetime.now(timezone.utc).date()
    statement = (
        pg_insert(RahatAIUsageCounter)
        .values(
            id=uuid.uuid4(),
            learner_id=user.id,
            usage_date=today,
            request_count=1,
        )
        .on_conflict_do_update(
            index_elements=["learner_id", "usage_date"],
            set_={"request_count": RahatAIUsageCounter.request_count + 1},
            where=RahatAIUsageCounter.request_count < daily_limit,
        )
        .returning(RahatAIUsageCounter.request_count)
    )
    count = db.scalar(statement)
    if count is None:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Gündəlik AI istifadə həddi tamamlanıb. Sabah yenidən davam edə bilərsən.",
        )
    db.commit()


@router.get("/me/memory")
def get_my_learning_memory(
    request: Request = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    organization_id: uuid.UUID = Depends(require_ai_pilot_context),
):
    record = _get_or_create_memory(db, current_user)
    db.commit()
    db.refresh(record)
    return _memory_response(record, str(current_user.id))


@router.patch("/me/memory")
def update_my_learning_preferences(
    payload: RahatAIMemoryUpdate,
    request: Request = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    organization_id: uuid.UUID = Depends(require_ai_pilot_context),
):
    changes = payload.model_dump(exclude_unset=True)
    if not changes:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="PATCH sorğusunda ən azı bir sahə göstərilməlidir",
        )

    record = _get_or_create_memory(db, current_user)
    if "learner_stated_interests" in changes:
        interests = []
        for value in changes["learner_stated_interests"]:
            cleaned = value.strip()
            if cleaned and cleaned not in interests:
                interests.append(cleaned[:60])
        record.learner_stated_interests = interests
    if "humor_preference" in changes:
        record.humor_preference = changes["humor_preference"]
    db.commit()
    db.refresh(record)
    return _memory_response(record, str(current_user.id))


@router.delete("/me/memory", status_code=status.HTTP_204_NO_CONTENT)
def delete_my_learning_memory(
    request: Request = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Erase learner memory and quality history without resetting the daily abuse quota.

    The usage counter is an account-scoped abuse-control record, not learning memory.
    It remains until the UTC quota window expires so deleting memory cannot mint more
    AI requests for the same account on the same day.
    """
    deleted_events = db.query(RahatAILearningEvent).filter(
        RahatAILearningEvent.learner_id == current_user.id
    ).delete(synchronize_session=False)
    deleted_quality = db.query(RahatAIQualityRecord).filter(
        RahatAIQualityRecord.learner_id == current_user.id
    ).delete(synchronize_session=False)
    deleted_memory = db.query(RahatAILearningMemory).filter(
        RahatAILearningMemory.learner_id == current_user.id
    ).delete(synchronize_session=False)
    record_audit_log(
        db,
        actor_id=current_user.id,
        action="rahat_ai.memory.delete",
        target_type="rahat_ai_learning_memory",
        target_id=current_user.id,
        organization_id=None,
        details={
            "learning_events_deleted": deleted_events,
            "quality_records_deleted": deleted_quality,
            "memory_records_deleted": deleted_memory,
        },
    )
    db.commit()
    return None


@router.post("/me/signals")
def record_learner_signal(
    payload: RahatAILearningSignalCreate,
    request: Request = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    organization_id: uuid.UUID = Depends(require_ai_pilot_context),
):
    topic_id = payload.topic_id.strip() if payload.topic_id else None
    event = RahatAILearningEvent(
        learner_id=current_user.id,
        topic_id=topic_id,
        event_type=payload.signal,
        source="learner_action",
    )
    db.add(event)
    record = _get_or_create_memory(db, current_user)
    memory = memory_record_to_domain(record, str(current_user.id))
    target_topic = topic_id or "general"
    updated = apply_learning_signals(
        memory,
        target_topic,
        [LearningSignal(kind=payload.signal, topic_id=target_topic)],
    )
    domain_to_memory_record(updated, record)
    db.commit()
    return {"recorded": True, "signal": payload.signal, "mastery_changed": False}


@router.post("/me/plan")
def get_my_daily_teaching_plan(
    payload: RahatAIPlanRequest,
    request: Request = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    organization_id: uuid.UUID = Depends(require_ai_pilot_context),
):
    topic_id = " ".join(payload.topic_id.split())[:120]
    if not topic_id:
        raise HTTPException(status_code=422, detail="Mövzu boş ola bilməz")
    record, memory, signals, plan, decision_map = _build_plan(db, current_user, topic_id)
    db.commit()
    return {
        "topic_id": topic_id,
        "support_need": plan.support_need.value,
        "explanation_style": plan.explanation_style,
        "motivation_style": plan.motivation_style,
        "use_humor": plan.use_humor,
        "opening_message": plan.opening_message,
        "next_step": plan.next_step,
        "decision_map": decision_map,
    }


@router.post("/chat", response_model=RahatAIChatResponse)
def chat_with_rahat_ai(
    payload: RahatAIChatRequest,
    request: Request = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    organization_id: uuid.UUID = Depends(require_ai_pilot_context),
):
    settings = request.app.state.settings if request is not None else Settings()
    topic_id = " ".join(payload.topic_id.split())[:120]
    if not topic_id:
        raise HTTPException(status_code=422, detail="Mövzu boş ola bilməz")
    if not getattr(settings, "openai_api_key", None):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Rahat AI hazırda aktiv deyil: serverdə OpenAI API açarı konfiqurasiya edilməyib.",
        )
    grade_level = None
    if payload.class_id is not None:
        class_context = get_class_for_user(payload.class_id, current_user, db)
        grade_level = class_context.grade_level

    _purge_expired_ai_records(db)
    chat_session = None
    if payload.session_id is not None:
        chat_session = db.scalar(
            select(RahatAIChatSession)
            .where(
                RahatAIChatSession.id == payload.session_id,
                RahatAIChatSession.learner_id == current_user.id,
            )
            .with_for_update()
        )
        if chat_session is None:
            db.commit()
            raise HTTPException(status_code=404, detail="Söhbət sessiyası tapılmadı")
        if (
            isinstance(organization_id, uuid.UUID)
            and chat_session.organization_id is not None
            and chat_session.organization_id != organization_id
        ):
            raise HTTPException(status_code=404, detail="Söhbət sessiyası tapılmadı")
        if (
            isinstance(organization_id, uuid.UUID)
            and chat_session.organization_id is None
        ):
            # One-time bind legacy learner-owned sessions to the selected tenant.
            chat_session.organization_id = organization_id
        if chat_session.topic_id != topic_id:
            db.commit()
            raise HTTPException(status_code=409, detail="Sessiya başqa dərs mövzusuna aiddir")

    record, memory, signals, plan, decision_map = _build_plan(db, current_user, topic_id)
    _consume_daily_quota(db, current_user, getattr(settings, "ai_daily_request_limit", 25))
    if payload.session_id is not None:
        # Re-lock and refresh after the quota transaction committed. Concurrent
        # turns are serialized so one learner reply cannot overwrite another.
        chat_session = db.scalar(
            select(RahatAIChatSession)
            .where(
                RahatAIChatSession.id == payload.session_id,
                RahatAIChatSession.learner_id == current_user.id,
            )
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        if chat_session is None:
            raise HTTPException(status_code=404, detail="Söhbət sessiyası tapılmadı")
        if (
            isinstance(organization_id, uuid.UUID)
            and chat_session.organization_id != organization_id
        ):
            raise HTTPException(status_code=404, detail="Söhbət sessiyası tapılmadı")
        recent_messages = _session_recent_messages(chat_session)
    else:
        recent_messages = [item.model_dump() for item in payload.recent_messages]

    request_id = uuid.uuid4()
    try:
        routed = generate_routed_tutor_answer(
            settings=settings,
            memory=memory,
            plan=plan,
            topic_id=topic_id,
            message=payload.message,
            recent_messages=recent_messages,
            grade_level=grade_level,
            subject_code=payload.subject_code,
            language=payload.language,
            fallback_generator=generate_tutor_answer,
        )
    except AIConfigurationError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except AIContentSafetyError as exc:
        if isinstance(organization_id, uuid.UUID):
            _require_ai_pilot_access(
                current_user,
                db,
                settings,
                organization_id,
                lock_consent=True,
            )
        event_code = "generated_output_moderated" if exc.stage == "output" else "learner_input_moderated"
        safety_violation = exc.stage == "output"
        quality = calculate_internal_score(
            [QualityEvent.SAFETY_VIOLATION] if safety_violation else []
        )
        db.add(RahatAIQualityRecord(
            id=request_id,
            learner_id=current_user.id,
            score=quality.score,
            event_codes=[event_code, "route_blocked", f"behavior_spec:{BEHAVIOR_SPEC_VERSION}"],
            safety_violation=safety_violation,
        ))
        db.commit()
        answer = (
            "Bu mesaj üçün təhlükəsiz cavab hazırlaya bilmədim. "
            "Dərs sualını başqa cür ifadə edib yenidən sınaya bilərik. "
            "Özünü təhlükədə hiss etdiyin vəziyyətdə güvəndiyin böyüklə danış."
        )
        return RahatAIChatResponse(
            answer=answer,
            topic_id=topic_id,
            support_need=plan.support_need.value,
            explanation_style=plan.explanation_style,
            use_humor=False,
            next_step="Mövzunu təhlükəsiz və dərsə uyğun formada yenidən ifadə et.",
            decision_map=decision_map,
            request_id=request_id,
            session_id=payload.session_id,
            grade_level=grade_level,
            subject_code=payload.subject_code,
            language=payload.language,
            route="blocked",
            fallback_reason=event_code,
        )
    except AIProviderError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    answer = routed.answer
    arithmetic_verification = verify_numeric_equalities(answer)
    arithmetic_verification_failed = not arithmetic_verification.passed
    source_claim_decision = check_unverified_authority_claims(
        answer,
        has_verified_sources=bool(routed.sources),
    )
    source_claim_failed = not source_claim_decision.allowed

    if arithmetic_verification_failed:
        answer = (
            "Cavabda hesablamanı yoxlayarkən uyğunsuzluq tapdım. "
            "Yanlış nəticə verməmək üçün bu hesablamanı müəllimlə birlikdə yoxlayaq."
        )
        route_name = "blocked"
        fallback_reason = "arithmetic_verification_failed"
        sources = []
    elif source_claim_failed:
        answer = (
            "Bu cavabda rəsmi kurikulum və ya mənbəyə aid iddia var, "
            "amma onu yoxlanmış mənbə ilə təsdiqləyə bilmirəm. "
            "Müəllimlə rəsmi materialdan yoxlayaq."
        )
        route_name = "blocked"
        fallback_reason = "unverified_authority_claim"
        sources = []
    else:
        route_name = routed.route
        fallback_reason = routed.fallback_reason
        sources = [
            RahatAISourceRead(
                record_id=item.record_id,
                source_id=item.source_id,
                source_reference=item.source_reference,
                topic_id=item.topic_id,
                lesson_id=item.lesson_id,
                license_id=item.license_id,
                license_version=item.license_version,
                review_audit_reference=item.review_audit_reference,
                reviewed_by=item.reviewed_by,
                reviewed_at=item.reviewed_at,
                grade_level=item.grade_level,
                subject_code=item.subject_code,
                language=item.language,
                curriculum_standard_code=item.curriculum_standard_code,
                curriculum_source_reference=item.curriculum_source_reference,
                retrieval_score=item.retrieval_score,
            )
            for item in routed.sources
        ]

    safety = check_message(answer)
    if not safety.allowed:
        quality_events = [QualityEvent.SAFETY_VIOLATION]
        answer = (
            "Bu cavabı uyğun və hörmətli formada təqdim edə bilmədim. "
            "Gəlin mövzunu başqa, daha sadə nümunə ilə öyrənək."
        )
        route_name = "blocked"
        fallback_reason = "basic_safety_guard_rejected"
        sources = []
    elif arithmetic_verification_failed or source_claim_failed:
        quality_events = [QualityEvent.UNSUPPORTED_CLAIM]
    else:
        quality_events = [QualityEvent.RESPECTFUL_RESPONSE]
        if "previous_learning_record" in decision_map["evidence_codes"]:
            quality_events.append(QualityEvent.MEMORY_USED_CORRECTLY)
        if plan.support_need != SupportNeed.CONTINUE:
            quality_events.append(QualityEvent.USEFUL_ADAPTATION)

    # Revalidate and lock consent after provider generation. The revocation
    # endpoint takes the same row lock, so response persistence and revocation
    # have a deterministic database ordering.
    if isinstance(organization_id, uuid.UUID):
        _require_ai_pilot_access(
            current_user,
            db,
            settings,
            organization_id,
            lock_consent=True,
        )

    if safety.allowed:
        if not arithmetic_verification_failed and not source_claim_failed:
            updated_memory = record_topic_discussed(memory, topic_id)
            domain_to_memory_record(updated_memory, record)
        if chat_session is not None:
            _append_chat_session_turn(chat_session, payload.message, answer)
    quality = calculate_internal_score(quality_events)
    audit_codes = list(routed.audit_codes)
    audit_codes.append(f"behavior_spec:{BEHAVIOR_SPEC_VERSION}")
    if grade_level is not None:
        audit_codes.append(f"class_grade_level:{grade_level}")
    if payload.subject_code:
        audit_codes.append(f"subject_code:{payload.subject_code}")
    audit_codes.append(f"answer_language:{payload.language}")
    if arithmetic_verification_failed:
        audit_codes.append(
            f"arithmetic_verification_failed:{arithmetic_verification.checked_equations}"
        )
    if source_claim_failed:
        audit_codes.extend(
            f"source_claim_blocked:{rule_id}"
            for rule_id in source_claim_decision.matched_rule_ids
        )
    if route_name == "blocked":
        audit_codes.append("route_blocked")
    review_hmac_key = getattr(settings, "jwt_secret_key", None)
    db.add(RahatAIQualityRecord(
        id=request_id,
        learner_id=current_user.id,
        topic_id=topic_id,
        question_hmac=content_hmac(review_hmac_key, payload.message.strip()[:3000]),
        answer_hmac=content_hmac(review_hmac_key, answer),
        context_hmac=content_hmac(review_hmac_key, serialize_context_messages(recent_messages)),
        score=quality.score,
        event_codes=[event.value for event in quality_events] + audit_codes,
        safety_violation=quality.safety_violation,
    ))
    db.commit()

    return RahatAIChatResponse(
        answer=answer,
        topic_id=topic_id,
        session_id=payload.session_id,
        grade_level=grade_level,
        subject_code=payload.subject_code,
        language=payload.language,
        support_need=plan.support_need.value,
        explanation_style=plan.explanation_style,
        use_humor=plan.use_humor if route_name != "blocked" else False,
        next_step=plan.next_step,
        decision_map=decision_map,
        request_id=request_id,
        route=route_name,
        posterior=routed.posterior,
        sources=sources,
        fallback_reason=fallback_reason,
        context_messages=recent_messages,
    )


@router.get("/teacher-review/availability")
def read_rahat_ai_teacher_review_availability(
    request: Request = None,
    current_user: User = Depends(get_current_user),
):
    """Expose the fail-closed deployment flag only to authenticated learners."""
    _require_student(current_user)
    settings = request.app.state.settings if request is not None else Settings()
    return {"enabled": bool(getattr(settings, "rahat_ai_teacher_review_enabled", False))}


@router.post("/chat/feedback", response_model=RahatAIFeedbackResponse)
def submit_rahat_ai_feedback(
    payload: RahatAIFeedbackRequest,
    request: Request = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    organization_id: uuid.UUID = Depends(require_ai_feedback_context),
):
    """Record learner feedback; share Q/A with a teacher only after explicit consent."""
    record = db.scalar(
        select(RahatAIQualityRecord)
        .where(
            RahatAIQualityRecord.id == payload.request_id,
            RahatAIQualityRecord.learner_id == current_user.id,
        )
        .with_for_update()
    )
    settings = request.app.state.settings if request is not None else Settings()
    if (
        payload.share_with_teacher
        and isinstance(organization_id, uuid.UUID)
        and payload.organization_id != organization_id
    ):
        raise HTTPException(status_code=403, detail="Rəyin məktəbi aktiv pilot təşkilatı ilə uyğun gəlmir")
    if record is None:
        raise HTTPException(status_code=404, detail="AI cavab qeydi tapılmadı")
    codes = list(record.event_codes or [])
    if "route_blocked" in codes or not any(
        code in {"route_local", "route_fallback"} for code in codes
    ):
        raise HTTPException(status_code=409, detail="Bu cavab üçün rəy qəbul edilmir")
    if "feedback_recorded" in codes or "feedback_pending_review" in codes:
        raise HTTPException(status_code=409, detail="Bu cavab üçün rəy artıq göndərilib")

    review_case = None
    now = datetime.now(timezone.utc)
    if payload.share_with_teacher:
        if not getattr(settings, "rahat_ai_teacher_review_enabled", False):
            raise HTTPException(
                status_code=503,
                detail="Müəllim yoxlamasına paylaşım valideyn/qəyyum razılığı və məktəb qaydaları təsdiqlənənədək bağlıdır",
            )
        hmac_key = getattr(settings, "jwt_secret_key", None)
        if not hmac_key:
            raise HTTPException(
                status_code=503,
                detail="Müəllim yoxlaması üçün təhlükəsiz təsdiq açarı konfiqurasiya edilməyib",
            )
        question_digest = content_hmac(hmac_key, payload.question_text or "")
        answer_digest = content_hmac(hmac_key, payload.answer_text or "")
        context_digest = content_hmac(
            hmac_key,
            serialize_context_messages(
                [item.model_dump() for item in payload.context_messages]
            ),
        )
        if (
            not record.question_hmac
            or not record.answer_hmac
            or not record.context_hmac
            or not question_digest
            or not answer_digest
            or not context_digest
            or not hmac.compare_digest(record.question_hmac, question_digest)
            or not hmac.compare_digest(record.answer_hmac, answer_digest)
            or not hmac.compare_digest(record.context_hmac, context_digest)
        ):
            raise HTTPException(
                status_code=409,
                detail="Paylaşılan sual və cavab bu AI sorğusunun orijinal məzmunu ilə uyğun gəlmir",
            )

        context_text = serialize_context_messages(
            [item.model_dump() for item in payload.context_messages]
        )
        shared_text = "\n".join((
            payload.question_text or "",
            payload.answer_text or "",
            context_text,
            payload.comment or "",
        ))
        if contains_contact_info(shared_text):
            raise HTTPException(
                status_code=422,
                detail="Müəllimlə paylaşmazdan əvvəl e-poçt və telefon kimi əlaqə məlumatlarını sil",
            )

        membership_id = db.scalar(
            select(OrganizationMembership.id).where(
                OrganizationMembership.organization_id == payload.organization_id,
                OrganizationMembership.user_id == current_user.id,
                OrganizationMembership.role == "student",
                OrganizationMembership.is_active.is_(True),
                OrganizationMembership.ended_at.is_(None),
            )
        )
        if membership_id is None:
            raise HTTPException(
                status_code=403,
                detail="Bu məktəb üçün aktiv şagird üzvlüyün yoxdur",
            )

        review_case = RahatAIReviewCase(
            request_id=record.id,
            learner_id=current_user.id,
            organization_id=payload.organization_id,
            topic_id=record.topic_id or "general",
            question_text=(payload.question_text or "").strip(),
            answer_text=(payload.answer_text or "").strip(),
            context_messages=[
                item.model_dump() for item in payload.context_messages
            ],
            learner_comment=payload.comment.strip() if payload.comment and payload.comment.strip() else None,
            consent_at=now,
            rating=payload.rating,
            expires_at=now + timedelta(days=30),
        )
        db.add(review_case)
        db.flush()
        record_audit_log(
            db,
            actor_id=current_user.id,
            action="rahat_ai.review_case.create",
            target_type="rahat_ai_review_case",
            target_id=review_case.id,
            organization_id=review_case.organization_id,
            details={"request_id": str(record.id), "rating": payload.rating},
        )

    codes.extend((
        "feedback_recorded",
        f"feedback_rating:{payload.rating}",
        f"feedback_submitted_at:{now.isoformat()}",
    ))
    if payload.rating in {"incorrect", "unclear"}:
        codes.extend((
            "knowledge_status:disputed",
            "knowledge_dispute_source:learner_feedback",
        ))
    if review_case is not None:
        codes.extend((
            "feedback_shared_with_teacher",
            "teacher_review_pending",
            f"review_case:{review_case.id}",
        ))
    record.event_codes = codes
    db.commit()
    return RahatAIFeedbackResponse(
        request_id=payload.request_id,
        accepted=True,
        review_status="pending_review" if review_case is not None else "recorded",
        review_case_id=review_case.id if review_case is not None else None,
    )


@router.get(
    "/chat/feedback/{request_id}/review-case",
    response_model=RahatAIReviewCaseRead,
)
def get_my_rahat_ai_teacher_review_case(
    request_id: uuid.UUID,
    request: Request = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    organization_id: uuid.UUID = Depends(require_ai_pilot_context),
):
    """Let a learner inspect only their own shared review status and outcome."""
    _purge_expired_ai_records(db)
    review_case = db.scalar(
        select(RahatAIReviewCase).where(
            RahatAIReviewCase.request_id == request_id,
            RahatAIReviewCase.learner_id == current_user.id,
        )
    )
    if review_case is None:
        db.commit()
        raise HTTPException(status_code=404, detail="Müəllim yoxlaması tapılmadı")
    db.commit()
    db.refresh(review_case)
    return review_case


@router.delete(
    "/chat/feedback/{request_id}/review-case",
    status_code=status.HTTP_204_NO_CONTENT,
)
def revoke_rahat_ai_teacher_review_share(
    request_id: uuid.UUID,
    request: Request = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Allow a learner to withdraw a pending teacher-review share."""
    review_case = db.scalar(
        select(RahatAIReviewCase)
        .where(
            RahatAIReviewCase.request_id == request_id,
            RahatAIReviewCase.learner_id == current_user.id,
        )
        .with_for_update()
    )
    if review_case is None:
        raise HTTPException(status_code=404, detail="Müəllim yoxlaması tapılmadı")
    if review_case.status != "pending":
        raise HTTPException(
            status_code=409,
            detail="Müəllim yoxlaması artıq tamamlanıb və geri götürülə bilməz",
        )
    record = db.get(RahatAIQualityRecord, request_id)
    if record is not None:
        codes = list(record.event_codes or [])
        codes.append("teacher_review_share_revoked")
        record.event_codes = codes
    record_audit_log(
        db,
        actor_id=current_user.id,
        action="rahat_ai.review_case.revoke",
        target_type="rahat_ai_review_case",
        target_id=review_case.id,
        organization_id=review_case.organization_id,
        details={"request_id": str(request_id)},
    )
    db.delete(review_case)
    db.commit()
    return None


@router.get("/review-queue", response_model=list[RahatAIReviewCaseRead])
def list_rahat_ai_teacher_review_cases(
    organization_id: uuid.UUID = Query(...),
    case_status: str = Query(default="pending", pattern="^(pending|reviewed)$"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List only review cases belonging to an organization the teacher may access."""
    _require_school_teacher_review_staff(organization_id, current_user, db)
    statement = select(RahatAIReviewCase).where(
        RahatAIReviewCase.organization_id == organization_id,
        RahatAIReviewCase.expires_at > datetime.now(timezone.utc),
        RahatAIReviewCase.status == case_status,
    ).order_by(RahatAIReviewCase.created_at.desc()).limit(100)
    return list(db.scalars(statement).all())


@router.post(
    "/review-queue/{case_id}/resolve",
    response_model=RahatAIReviewCaseRead,
)
def resolve_rahat_ai_teacher_review_case(
    case_id: uuid.UUID,
    organization_id: uuid.UUID,
    payload: RahatAIReviewResolution,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Record a teacher's explicit review outcome without training the model."""
    _require_school_teacher_review_staff(organization_id, current_user, db)
    review_case = db.scalar(
        select(RahatAIReviewCase)
        .where(
            RahatAIReviewCase.id == case_id,
            RahatAIReviewCase.organization_id == organization_id,
            RahatAIReviewCase.expires_at > datetime.now(timezone.utc),
        )
        .with_for_update()
    )
    if review_case is None:
        raise HTTPException(status_code=404, detail="Müəllim yoxlaması tapılmadı")
    if review_case.status != "pending":
        raise HTTPException(status_code=409, detail="Bu yoxlama artıq tamamlanıb")

    review_case.status = "reviewed"
    review_case.review_outcome = payload.outcome
    review_case.reviewed_by = current_user.id
    review_case.resolution_note = payload.resolution_note.strip()
    quality_record = db.get(RahatAIQualityRecord, review_case.request_id)
    if quality_record is not None:
        codes = list(quality_record.event_codes or [])
        codes.extend((
            "teacher_reviewed",
            f"teacher_review_outcome:{payload.outcome}",
            f"knowledge_status:{payload.outcome}",
        ))
        quality_record.event_codes = codes
    record_audit_log(
        db,
        actor_id=current_user.id,
        action="rahat_ai.review_case.resolve",
        target_type="rahat_ai_review_case",
        target_id=review_case.id,
        organization_id=organization_id,
        details={"outcome": payload.outcome},
    )
    db.commit()
    db.refresh(review_case)
    return review_case


@router.get("/opportunities")
def read_ai_opportunities(current_user: User = Depends(require_admin)):
    """Internal roadmap inventory; restricted to platform administrators."""
    return {"items": list_ai_opportunities(), "count": len(list_ai_opportunities())}
