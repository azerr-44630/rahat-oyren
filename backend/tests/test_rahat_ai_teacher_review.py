from types import SimpleNamespace
import uuid
from datetime import datetime, timezone

import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.db import Base
from app.models import (
    Organization,
    OrganizationMembership,
    RahatAIGuardianConsent,
    RahatAIQualityRecord,
    RahatAIReviewCase,
    User,
)
from app.routers import ai as ai_router
from app.schemas import RahatAIChatRequest, RahatAIFeedbackRequest, RahatAIReviewResolution
from app.services.rahat_ai.models import SupportNeed
from app.services.rahat_ai.review_integrity import content_hmac, serialize_context_messages


HMAC_KEY = "review-test-secret"


def _create_db(tmp_path):
    engine = create_engine(f"sqlite+pysqlite:///{tmp_path / 'teacher-review.sqlite'}")
    Base.metadata.create_all(bind=engine)
    return engine


def _create_user(db, email, role):
    user = User(
        email=email,
        password_hash="test-only-hash",
        display_name=role.title(),
        role=role,
    )
    db.add(user)
    db.flush()
    return user


def _create_org(db, slug):
    organization = Organization(
        name=slug.title(),
        slug=slug,
        organization_type="school",
    )
    db.add(organization)
    db.flush()
    return organization


def _add_membership(db, user, organization, role):
    membership = OrganizationMembership(
        organization_id=organization.id,
        user_id=user.id,
        role=role,
        is_active=True,
        ended_at=None,
    )
    db.add(membership)
    db.flush()
    return membership


def _create_quality_record(db, learner, question, answer, context_messages=None):
    context_messages = context_messages or []
    record = RahatAIQualityRecord(
        learner_id=learner.id,
        topic_id="fractions",
        question_hmac=content_hmac(HMAC_KEY, question),
        answer_hmac=content_hmac(HMAC_KEY, answer),
        context_hmac=content_hmac(HMAC_KEY, serialize_context_messages(context_messages)),
        score=0,
        event_codes=["route_fallback"],
        safety_violation=False,
    )
    db.add(record)
    db.flush()
    return record


def _request():
    return SimpleNamespace(
        app=SimpleNamespace(
            state=SimpleNamespace(
                settings=SimpleNamespace(jwt_secret_key=HMAC_KEY, rahat_ai_teacher_review_enabled=True)
            )
        )
    )


def _share_payload(record, organization, question, answer, context_messages=None, **kwargs):
    return RahatAIFeedbackRequest(
        request_id=record.id,
        rating="incorrect",
        share_with_teacher=True,
        organization_id=organization.id,
        question_text=question,
        answer_text=answer,
        context_messages=context_messages or [],
        **kwargs,
    )



def test_chat_records_hmac_for_exact_context_and_returns_context_to_learner(
    tmp_path,
    monkeypatch,
):
    engine = _create_db(tmp_path)
    try:
        with Session(engine) as db:
            learner = _create_user(db, "context-hmac-student@example.test", "student")
            context = [
                {"role": "assistant", "content": "3 × 4 neçədir?"},
                {"role": "user", "content": "12"},
            ]
            plan = SimpleNamespace(
                support_need=SupportNeed.CONTINUE,
                explanation_style="step_by_step",
                use_humor=False,
                next_step="Bir nümunə də yoxlayaq.",
            )
            monkeypatch.setattr(
                ai_router,
                "_build_plan",
                lambda *args: (None, object(), [], plan, {"evidence_codes": []}),
            )
            monkeypatch.setattr(ai_router, "_consume_daily_quota", lambda *args: None)
            monkeypatch.setattr(ai_router, "record_topic_discussed", lambda memory, topic: memory)
            monkeypatch.setattr(ai_router, "domain_to_memory_record", lambda memory, record: None)
            monkeypatch.setattr(
                ai_router,
                "get_class_for_user",
                lambda class_id, current_user, db: SimpleNamespace(grade_level=5),
            )
            routed_args = {}

            def fake_route(**kwargs):
                routed_args.update(kwargs)
                return SimpleNamespace(
                    answer="Gəlin növbəti nümunəni birlikdə həll edək.",
                    route="fallback",
                    fallback_reason=None,
                    sources=(),
                    posterior=None,
                    audit_codes=("route_fallback",),
                )

            monkeypatch.setattr(ai_router, "generate_routed_tutor_answer", fake_route)
            request = SimpleNamespace(
                app=SimpleNamespace(
                    state=SimpleNamespace(
                        settings=SimpleNamespace(
                            openai_api_key="test-key",
                            jwt_secret_key=HMAC_KEY,
                            ai_daily_request_limit=25,
                        )
                    )
                )
            )

            response = ai_router.chat_with_rahat_ai(
                payload=RahatAIChatRequest(
                    topic_id="vurma",
                    message="Davam edək",
                    recent_messages=context,
                    class_id=uuid.uuid4(),
                ),
                request=request,
                current_user=learner,
                db=db,
            )

            assert [item.model_dump() for item in response.context_messages] == context
            assert routed_args["grade_level"] == 5
            assert response.grade_level == 5
            quality = db.scalar(
                select(RahatAIQualityRecord).where(
                    RahatAIQualityRecord.learner_id == learner.id
                )
            )
            assert quality.question_hmac == content_hmac(HMAC_KEY, "Davam edək")
            assert quality.answer_hmac == content_hmac(HMAC_KEY, response.answer)
            assert quality.context_hmac == content_hmac(
                HMAC_KEY,
                serialize_context_messages(context),
            )
    finally:
        engine.dispose()



def test_chat_does_not_return_output_if_consent_is_revoked_during_generation(
    tmp_path,
    monkeypatch,
):
    engine = _create_db(tmp_path)
    try:
        with Session(engine) as db:
            admin = _create_user(db, "consent-race-admin@example.test", "admin")
            learner = _create_user(db, "consent-race-student@example.test", "student")
            organization = _create_org(db, "consent-race-school")
            organization.ai_pilot_approved = True
            _add_membership(db, learner, organization, "student")
            consent = RahatAIGuardianConsent(
                organization_id=organization.id,
                learner_id=learner.id,
                status="active",
                evidence_reference="consent-registry:in-flight-test",
                verified_by=admin.id,
            )
            db.add(consent)
            db.commit()

            plan = SimpleNamespace(
                support_need=SupportNeed.CONTINUE,
                explanation_style="step_by_step",
                use_humor=False,
                next_step="Bir nümunə də yoxlayaq.",
            )
            monkeypatch.setattr(
                ai_router,
                "_build_plan",
                lambda *args: (None, object(), [], plan, {"evidence_codes": []}),
            )
            monkeypatch.setattr(ai_router, "_consume_daily_quota", lambda *args: None)
            monkeypatch.setattr(ai_router, "record_topic_discussed", lambda memory, topic: memory)
            monkeypatch.setattr(ai_router, "domain_to_memory_record", lambda memory, record: None)

            provider_called = {"value": False}

            def fake_route(**kwargs):
                provider_called["value"] = True
                consent.status = "revoked"
                consent.revoked_at = datetime.now(timezone.utc)
                db.commit()
                return SimpleNamespace(
                    answer="Bu cavab artıq şagirdə qaytarılmamalıdır.",
                    route="fallback",
                    fallback_reason=None,
                    sources=(),
                    posterior=None,
                    audit_codes=("route_fallback",),
                )

            monkeypatch.setattr(ai_router, "generate_routed_tutor_answer", fake_route)
            request = SimpleNamespace(
                app=SimpleNamespace(
                    state=SimpleNamespace(
                        settings=SimpleNamespace(
                            openai_api_key="test-key",
                            jwt_secret_key=HMAC_KEY,
                            rahat_ai_pilot_enabled=True,
                            ai_daily_request_limit=25,
                        )
                    )
                )
            )

            with pytest.raises(HTTPException) as error:
                ai_router.chat_with_rahat_ai(
                    payload=RahatAIChatRequest(
                        topic_id="vurma",
                        message="Davam edək",
                        recent_messages=[],
                    ),
                    request=request,
                    current_user=learner,
                    db=db,
                    organization_id=organization.id,
                )

            assert provider_called["value"] is True
            assert error.value.status_code == 403
            assert db.scalar(
                select(RahatAIQualityRecord).where(
                    RahatAIQualityRecord.learner_id == learner.id
                )
            ) is None
            assert consent.status == "revoked"
    finally:
        engine.dispose()


def test_chat_rejects_class_without_membership_before_generation(tmp_path, monkeypatch):
    engine = _create_db(tmp_path)
    try:
        with Session(engine) as db:
            learner = _create_user(db, "class-scope-denied@example.test", "student")

            def deny_class_access(*args, **kwargs):
                raise HTTPException(status_code=403, detail="Bu sinfə giriş icazəniz yoxdur")

            monkeypatch.setattr(ai_router, "get_class_for_user", deny_class_access)
            monkeypatch.setattr(
                ai_router,
                "generate_routed_tutor_answer",
                lambda **kwargs: pytest.fail("Model çağırılmamalıdır"),
            )
            request = SimpleNamespace(
                app=SimpleNamespace(
                    state=SimpleNamespace(
                        settings=SimpleNamespace(
                            openai_api_key="test-key",
                            jwt_secret_key=HMAC_KEY,
                            ai_daily_request_limit=25,
                        )
                    )
                )
            )
            with pytest.raises(HTTPException) as denied:
                ai_router.chat_with_rahat_ai(
                    payload=RahatAIChatRequest(
                        topic_id="vurma",
                        message="Davam edək",
                        class_id=uuid.uuid4(),
                    ),
                    request=request,
                    current_user=learner,
                    db=db,
                )
            assert denied.value.status_code == 403
    finally:
        engine.dispose()


def test_feedback_is_only_recorded_when_teacher_sharing_is_not_selected(tmp_path):
    engine = _create_db(tmp_path)
    try:
        with Session(engine) as db:
            learner = _create_user(db, "no-share@example.test", "student")
            record = _create_quality_record(db, learner, "3 × 4 neçədir?", "12")
            response = ai_router.submit_rahat_ai_feedback(
                payload=RahatAIFeedbackRequest(
                    request_id=record.id,
                    rating="incorrect",
                ),
                request=_request(),
                current_user=learner,
                db=db,
            )
            assert response.review_status == "recorded"
            assert response.review_case_id is None
            assert db.scalar(select(RahatAIReviewCase)) is None
            assert "knowledge_status:disputed" in record.event_codes
    finally:
        engine.dispose()



def test_teacher_review_availability_is_fail_closed(tmp_path):
    engine = _create_db(tmp_path)
    try:
        with Session(engine) as db:
            learner = _create_user(db, "availability-student@example.test", "student")
            disabled_request = SimpleNamespace(
                app=SimpleNamespace(
                    state=SimpleNamespace(
                        settings=SimpleNamespace(rahat_ai_teacher_review_enabled=False)
                    )
                )
            )
            enabled_request = SimpleNamespace(
                app=SimpleNamespace(
                    state=SimpleNamespace(
                        settings=SimpleNamespace(rahat_ai_teacher_review_enabled=True)
                    )
                )
            )
            assert ai_router.read_rahat_ai_teacher_review_availability(
                disabled_request, learner
            ) == {"enabled": False}
            assert ai_router.read_rahat_ai_teacher_review_availability(
                enabled_request, learner
            ) == {"enabled": True}
    finally:
        engine.dispose()


def test_teacher_sharing_is_disabled_without_deployment_consent_gate(tmp_path):
    engine = _create_db(tmp_path)
    try:
        with Session(engine) as db:
            learner = _create_user(db, "disabled-share@example.test", "student")
            organization = _create_org(db, "disabled-share-school")
            _add_membership(db, learner, organization, "student")
            record = _create_quality_record(
                db, learner, "3 × 4 neçədir?", "12"
            )
            request = SimpleNamespace(
                app=SimpleNamespace(
                    state=SimpleNamespace(
                        settings=SimpleNamespace(jwt_secret_key=HMAC_KEY)
                    )
                )
            )
            with pytest.raises(HTTPException) as disabled:
                ai_router.submit_rahat_ai_feedback(
                    payload=_share_payload(
                        record, organization, "3 × 4 neçədir?", "12"
                    ),
                    request=request,
                    current_user=learner,
                    db=db,
                )
            assert disabled.value.status_code == 503
            assert db.scalar(select(RahatAIReviewCase)) is None
    finally:
        engine.dispose()


def test_explicit_teacher_share_creates_owner_scoped_review_case(tmp_path):
    engine = _create_db(tmp_path)
    try:
        with Session(engine) as db:
            learner = _create_user(db, "share-owner@example.test", "student")
            teacher = _create_user(db, "review-teacher@example.test", "teacher")
            other_learner = _create_user(db, "other-review-student@example.test", "student")
            organization = _create_org(db, "review-owner-school")
            _add_membership(db, learner, organization, "student")
            _add_membership(db, teacher, organization, "teacher")
            question = "12"
            answer = "Düzdür, əvvəlki sual 3 × 4 idi."
            context = [{"role": "assistant", "content": "3 × 4 neçədir?"}]
            record = _create_quality_record(db, learner, question, answer, context)

            response = ai_router.submit_rahat_ai_feedback(
                payload=_share_payload(
                    record,
                    organization,
                    question,
                    answer,
                    context_messages=context,
                    comment="Hesablamanı yoxlayın.",
                ),
                request=_request(),
                current_user=learner,
                db=db,
            )
            assert response.review_status == "pending_review"
            assert response.review_case_id is not None

            case = db.get(RahatAIReviewCase, response.review_case_id)
            assert case is not None
            assert case.learner_id == learner.id
            assert case.organization_id == organization.id
            assert case.question_text == question
            assert case.answer_text == answer
            assert case.context_messages == context
            assert case.learner_comment == "Hesablamanı yoxlayın."
            assert case.consent_at is not None
            assert case.expires_at > case.consent_at
            own_status = ai_router.get_my_rahat_ai_teacher_review_case(
                request_id=record.id,
                current_user=learner,
                db=db,
            )
            assert own_status.status == "pending"
            with pytest.raises(HTTPException) as denied_other_learner:
                ai_router.get_my_rahat_ai_teacher_review_case(
                    request_id=record.id,
                    current_user=other_learner,
                    db=db,
                )
            assert denied_other_learner.value.status_code == 404
            assert "feedback_shared_with_teacher" in record.event_codes
            assert "teacher_review_pending" in record.event_codes
    finally:
        engine.dispose()


def test_teacher_can_review_and_resolve_only_cases_in_their_organization(tmp_path):
    engine = _create_db(tmp_path)
    try:
        with Session(engine) as db:
            learner = _create_user(db, "queue-student@example.test", "student")
            teacher = _create_user(db, "queue-teacher@example.test", "teacher")
            outsider = _create_user(db, "queue-outsider@example.test", "teacher")
            platform_admin = _create_user(db, "queue-platform-admin@example.test", "admin")
            organization = _create_org(db, "queue-school")
            other_organization = _create_org(db, "other-queue-school")
            _add_membership(db, learner, organization, "student")
            _add_membership(db, teacher, organization, "teacher")
            _add_membership(db, outsider, other_organization, "teacher")
            record = _create_quality_record(db, learner, "3 × 4 neçədir?", "11")
            created = ai_router.submit_rahat_ai_feedback(
                payload=_share_payload(record, organization, "3 × 4 neçədir?", "11"),
                request=_request(),
                current_user=learner,
                db=db,
            )

            queue = ai_router.list_rahat_ai_teacher_review_cases(
                organization_id=organization.id,
                case_status="pending",
                current_user=teacher,
                db=db,
            )
            assert len(queue) == 1
            assert queue[0].id == created.review_case_id

            with pytest.raises(HTTPException) as denied:
                ai_router.list_rahat_ai_teacher_review_cases(
                    organization_id=organization.id,
                    case_status="pending",
                    current_user=outsider,
                    db=db,
                )
            assert denied.value.status_code == 403

            with pytest.raises(HTTPException) as admin_denied:
                ai_router.list_rahat_ai_teacher_review_cases(
                    organization_id=organization.id,
                    case_status="pending",
                    current_user=platform_admin,
                    db=db,
                )
            assert admin_denied.value.status_code == 403

            with pytest.raises(HTTPException) as admin_resolve_denied:
                ai_router.resolve_rahat_ai_teacher_review_case(
                    case_id=created.review_case_id,
                    organization_id=organization.id,
                    payload=RahatAIReviewResolution(
                        outcome="refuted",
                        resolution_note="Bu hesab platform administratoru tərəfindən yoxlanmamalıdır.",
                    ),
                    current_user=platform_admin,
                    db=db,
                )
            assert admin_resolve_denied.value.status_code == 403

            resolved = ai_router.resolve_rahat_ai_teacher_review_case(
                case_id=created.review_case_id,
                organization_id=organization.id,
                payload=RahatAIReviewResolution(
                    outcome="refuted",
                    resolution_note="Düzgün cavab 12-dir.",
                ),
                current_user=teacher,
                db=db,
            )
            assert resolved.status == "reviewed"
            assert resolved.review_outcome == "refuted"
            assert resolved.reviewed_by == teacher.id
            assert "teacher_review_outcome:refuted" in record.event_codes
            assert "knowledge_status:refuted" in record.event_codes
            learner_status = ai_router.get_my_rahat_ai_teacher_review_case(
                request_id=record.id,
                current_user=learner,
                db=db,
            )
            assert learner_status.status == "reviewed"
            assert learner_status.review_outcome == "refuted"
    finally:
        engine.dispose()


def test_student_can_withdraw_a_pending_teacher_share(tmp_path):
    engine = _create_db(tmp_path)
    try:
        with Session(engine) as db:
            learner = _create_user(db, "withdraw-student@example.test", "student")
            organization = _create_org(db, "withdraw-school")
            _add_membership(db, learner, organization, "student")
            record = _create_quality_record(db, learner, "3 × 4 neçədir?", "11")
            response = ai_router.submit_rahat_ai_feedback(
                payload=_share_payload(record, organization, "3 × 4 neçədir?", "11"),
                request=_request(),
                current_user=learner,
                db=db,
            )

            ai_router.revoke_rahat_ai_teacher_review_share(
                request_id=record.id,
                current_user=learner,
                db=db,
            )
            assert db.get(RahatAIReviewCase, response.review_case_id) is None
            assert "teacher_review_share_revoked" in record.event_codes
    finally:
        engine.dispose()


def test_feedback_rejects_modified_snapshot_and_obvious_contact_information(tmp_path):
    engine = _create_db(tmp_path)
    try:
        with Session(engine) as db:
            learner = _create_user(db, "integrity-student@example.test", "student")
            organization = _create_org(db, "integrity-school")
            _add_membership(db, learner, organization, "student")
            question = "3 × 4 neçədir?"
            answer = "12"
            record = _create_quality_record(db, learner, question, answer)

            with pytest.raises(HTTPException) as modified:
                ai_router.submit_rahat_ai_feedback(
                    payload=_share_payload(record, organization, "3 × 5 neçədir?", answer),
                    request=_request(),
                    current_user=learner,
                    db=db,
                )
            assert modified.value.status_code == 409

            context = [{"role": "assistant", "content": "3 × 4 neçədir?"}]
            context_record = _create_quality_record(
                db,
                learner,
                question,
                answer,
                context,
            )
            with pytest.raises(HTTPException) as altered_context:
                ai_router.submit_rahat_ai_feedback(
                    payload=_share_payload(
                        context_record,
                        organization,
                        question,
                        answer,
                        context_messages=[{"role": "assistant", "content": "3 × 5 neçədir?"}],
                    ),
                    request=_request(),
                    current_user=learner,
                    db=db,
                )
            assert altered_context.value.status_code == 409

            private_question = "Mənim emailim student@example.com. 3 × 4 neçədir?"
            private_record = _create_quality_record(db, learner, private_question, answer)
            with pytest.raises(HTTPException) as private:
                ai_router.submit_rahat_ai_feedback(
                    payload=_share_payload(
                        private_record,
                        organization,
                        private_question,
                        answer,
                    ),
                    request=_request(),
                    current_user=learner,
                    db=db,
                )
            assert private.value.status_code == 422
            assert db.scalar(select(RahatAIReviewCase)) is None
    finally:
        engine.dispose()


def test_teacher_review_payload_requires_explicit_share_fields():
    with pytest.raises(Exception):
        RahatAIFeedbackRequest(
            request_id=uuid.uuid4(),
            rating="incorrect",
            organization_id=uuid.uuid4(),
        )
