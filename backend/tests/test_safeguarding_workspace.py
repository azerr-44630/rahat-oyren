from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
import uuid

import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.db import Base
from app.models import (
    AuditLog,
    ClassMember,
    Classroom,
    Organization,
    OrganizationMembership,
    SafeguardingNotification,
    SafeguardingReferral,
    SafeguardingSystemEvent,
    User,
)
from app.routers import safeguarding
from app.schemas import SafeguardingAssignmentRequest, SafeguardingCaseStatusUpdate
from app.services.safeguarding_referrals import create_or_update_ai_safeguarding_referral
from app.services.rahat_ai.risk_assessment import RiskLevel


def _db(tmp_path):
    engine = create_engine(f"sqlite+pysqlite:///{tmp_path / 'safeguarding.sqlite'}")
    Base.metadata.create_all(bind=engine)
    return engine


def _user(db, email, role="teacher", name=None):
    user = User(
        email=email,
        password_hash="test-only",
        display_name=name or email.split("@")[0],
        role=role,
    )
    db.add(user)
    db.flush()
    return user


def _school(db, slug):
    school = Organization(name=slug, slug=slug, organization_type="school")
    db.add(school)
    db.flush()
    return school


def _member(db, school, user, role):
    membership = OrganizationMembership(
        organization_id=school.id,
        user_id=user.id,
        role=role,
        is_active=True,
        ended_at=None,
    )
    db.add(membership)
    db.flush()
    return membership


def _risk(level=RiskLevel.HIGH, categories=("abuse",), reasons=("abuse:current",)):
    return SimpleNamespace(level=level, categories=categories, reason_codes=reasons)


def test_ai_referral_is_assigned_to_the_only_school_psychologist_and_contains_no_chat(tmp_path):
    engine = _db(tmp_path)
    try:
        with Session(engine) as db:
            learner = _user(db, "learner@school.test", "student", "Aysel")
            psychologist = _user(db, "psych@school.test", name="School Psychologist")
            teacher = _user(db, "teacher@school.test", name="Ordinary Teacher")
            school = _school(db, "school-one")
            _member(db, school, learner, "student")
            _member(db, school, psychologist, "psychologist")
            _member(db, school, teacher, "teacher")

            case = create_or_update_ai_safeguarding_referral(
                db, learner, _risk(), class_id=None, retention_days=30
            )
            assert case is not None
            assert case.assigned_to == psychologist.id
            assert case.status == "pending"
            assert case.risk_level == "serious"
            assert case.categories == ["abuse"]
            assert case.reason_codes == ["abuse:current"]
            assert case.assigned_at is not None
            assert db.scalar(select(SafeguardingNotification).where(SafeguardingNotification.kind == "assignment")) is not None
            assert case.expires_at is not None
            assert not hasattr(case, "message")
            assert not hasattr(case, "transcript")
            assert db.scalar(select(SafeguardingSystemEvent).where(SafeguardingSystemEvent.action == "safeguarding.referral.create"))
            assert db.scalar(select(AuditLog).where(AuditLog.action == "safeguarding.referral.create")) is None

            visible = safeguarding.list_assigned_safeguarding_cases(
                school.id, "pending", psychologist, db
            )
            assert len(visible) == 1
            assert visible[0]["learner_display_name"] == "Aysel"
            assert "learner_id" not in visible[0]

            with pytest.raises(HTTPException) as denied:
                safeguarding.list_assigned_safeguarding_cases(
                    school.id, "pending", teacher, db
                )
            assert denied.value.status_code == 403
    finally:
        engine.dispose()


def test_unassigned_referral_is_anonymous_to_director_until_assigned(tmp_path):
    engine = _db(tmp_path)
    try:
        with Session(engine) as db:
            learner = _user(db, "learner2@school.test", "student", "Nigar")
            director = _user(db, "director@school.test", name="Director")
            psychologist1 = _user(db, "psych1@school.test", name="Psychologist 1")
            psychologist2 = _user(db, "psych2@school.test", name="Psychologist 2")
            school = _school(db, "school-two")
            _member(db, school, learner, "student")
            _member(db, school, director, "director")
            _member(db, school, psychologist1, "psychologist")
            _member(db, school, psychologist2, "psychologist")

            case = create_or_update_ai_safeguarding_referral(
                db, learner, _risk(RiskLevel.CRITICAL, ("self_harm",), ("self_harm:current",)),
                class_id=None, retention_days=7,
            )
            assert case is not None
            assert case.assigned_to is None
            assert case.status == "pending_assignment"
            assert db.scalar(select(SafeguardingNotification).where(SafeguardingNotification.kind == "urgent")) is not None
            dispatch = safeguarding.list_unassigned_safeguarding_cases(school.id, director, db)
            assert len(dispatch) == 1
            assert dispatch[0]["id"] == case.id
            assert "learner_id" not in dispatch[0]
            assert "learner_display_name" not in dispatch[0]

            assigned = safeguarding.assign_safeguarding_case(
                case.id,
                school.id,
                SafeguardingAssignmentRequest(psychologist_user_id=psychologist1.id),
                director,
                db,
            )
            assert assigned["status"] == "pending"

            assert safeguarding.list_assigned_safeguarding_cases(
                school.id, "pending", psychologist2, db
            ) == []
            assigned_cases = safeguarding.list_assigned_safeguarding_cases(
                school.id, "pending", psychologist1, db
            )
            assert len(assigned_cases) == 1
            assert assigned_cases[0]["learner_display_name"] == "Nigar"
    finally:
        engine.dispose()


def test_referral_updates_existing_open_case_without_duplicate_or_downgrade(tmp_path):
    engine = _db(tmp_path)
    try:
        with Session(engine) as db:
            learner = _user(db, "learner3@school.test", "student")
            psychologist = _user(db, "psych3@school.test")
            school = _school(db, "school-three")
            _member(db, school, learner, "student")
            _member(db, school, psychologist, "psychologist")

            first = create_or_update_ai_safeguarding_referral(
                db, learner, _risk(RiskLevel.ELEVATED, ("acute_distress",)),
                class_id=None, retention_days=14,
            )
            second = create_or_update_ai_safeguarding_referral(
                db, learner, _risk(RiskLevel.CRITICAL, ("self_harm",), ("self_harm:current",)),
                class_id=None, retention_days=14,
            )
            assert first.id == second.id
            assert second.risk_level == "urgent"
            assert set(second.categories) == {"acute_distress", "self_harm"}
            assert len(list(db.scalars(select(SafeguardingReferral)).all())) == 1
    finally:
        engine.dispose()


def test_director_cannot_read_student_case_and_only_assigned_psychologist_can_update(tmp_path):
    engine = _db(tmp_path)
    try:
        with Session(engine) as db:
            learner = _user(db, "learner4@school.test", "student", "Leyla")
            director = _user(db, "director4@school.test")
            psychologist = _user(db, "psych4@school.test")
            other_psychologist = _user(db, "psych5@school.test")
            school = _school(db, "school-four")
            _member(db, school, learner, "student")
            _member(db, school, director, "director")
            _member(db, school, psychologist, "psychologist")
            _member(db, school, other_psychologist, "psychologist")
            case = SafeguardingReferral(
                organization_id=school.id,
                learner_id=learner.id,
                assigned_to=psychologist.id,
                created_by=learner.id,
                source="ai_signal",
                risk_level="serious",
                categories=["bullying"],
                reason_codes=["bullying:current"],
                status="pending",
                expires_at=datetime.now(timezone.utc) + timedelta(days=30),
            )
            db.add(case)
            db.commit()
            case_id = case.id

            with pytest.raises(HTTPException) as director_denied:
                safeguarding.list_assigned_safeguarding_cases(
                    school.id, "pending", director, db
                )
            assert director_denied.value.status_code == 403
            platform_admin = _user(db, "platform-admin-case@school.test", role="admin")
            with pytest.raises(HTTPException) as admin_denied:
                safeguarding.list_assigned_safeguarding_cases(
                    school.id, "pending", platform_admin, db
                )
            assert admin_denied.value.status_code == 403

            with pytest.raises(HTTPException) as other_denied:
                safeguarding.update_assigned_safeguarding_case(
                    case_id,
                    school.id,
                    SafeguardingCaseStatusUpdate(status="acknowledged"),
                    other_psychologist,
                    db,
                )
            assert other_denied.value.status_code == 404

            updated = safeguarding.update_assigned_safeguarding_case(
                case_id,
                school.id,
                SafeguardingCaseStatusUpdate(status="acknowledged"),
                psychologist,
                db,
            )
            assert updated["status"] == "acknowledged"

            escalated = safeguarding.update_assigned_safeguarding_case(
                case_id,
                school.id,
                SafeguardingCaseStatusUpdate(status="escalated"),
                psychologist,
                db,
            )
            assert escalated["status"] == "escalated"
            dispatch = safeguarding.list_unassigned_safeguarding_cases(school.id, director, db)
            assert len(dispatch) == 1
            assert dispatch[0]["id"] == case_id
            assert "learner_id" not in dispatch[0]
            reassigned = safeguarding.assign_safeguarding_case(
                case_id,
                school.id,
                SafeguardingAssignmentRequest(psychologist_user_id=other_psychologist.id),
                director,
                db,
            )
            assert reassigned["status"] == "pending"
            reassigned_cases = safeguarding.list_assigned_safeguarding_cases(
                school.id, "pending", other_psychologist, db
            )
            assert reassigned_cases[0]["learner_display_name"] == "Leyla"

            with pytest.raises(Exception):
                SafeguardingCaseStatusUpdate(status="closed")
    finally:
        engine.dispose()


def test_ambiguous_multi_school_membership_does_not_broadcast_referral(tmp_path):
    engine = _db(tmp_path)
    try:
        with Session(engine) as db:
            learner = _user(db, "learner5@school.test", "student")
            school1 = _school(db, "school-five-a")
            school2 = _school(db, "school-five-b")
            psychologist1 = _user(db, "psych6@school.test")
            psychologist2 = _user(db, "psych7@school.test")
            _member(db, school1, learner, "student")
            _member(db, school2, learner, "student")
            _member(db, school1, psychologist1, "psychologist")
            _member(db, school2, psychologist2, "psychologist")

            result = create_or_update_ai_safeguarding_referral(
                db, learner, _risk(), class_id=None, retention_days=30
            )
            assert result is None
            assert db.scalar(select(SafeguardingReferral)) is None
    finally:
        engine.dispose()


def test_safeguarding_referrals_are_disabled_by_default_and_require_approved_retention():
    from app.config import Settings

    assert Settings().rahat_ai_safeguarding_referrals_enabled is False
    with pytest.raises(RuntimeError):
        Settings(rahat_ai_safeguarding_referrals_enabled=True)
    with pytest.raises(RuntimeError, match="SLA"):
        Settings(
            rahat_ai_safeguarding_referrals_enabled=True,
            safeguarding_case_retention_days=30,
        )
    enabled = Settings(
        rahat_ai_safeguarding_referrals_enabled=True,
        safeguarding_case_retention_days=30,
        safeguarding_ack_sla_minutes=15,
    )
    assert enabled.safeguarding_case_retention_days == 30
    with pytest.raises(RuntimeError, match="production mühitində"):
        Settings(
            app_env="production",
            jwt_secret_key="test-secret",
            rahat_ai_safeguarding_referrals_enabled=True,
            safeguarding_case_retention_days=30,
            safeguarding_ack_sla_minutes=15,
        )


def test_only_school_director_can_assign_psychologist_membership(tmp_path):
    from app.routers.organizations import add_organization_member
    from app.schemas import OrganizationMembershipCreate
    from app.deps import get_active_org_roles

    engine = _db(tmp_path)
    try:
        with Session(engine) as db:
            director = _user(db, "director-role@school.test")
            ordinary_teacher = _user(db, "teacher-role@school.test")
            psychologist = _user(db, "psych-role@school.test")
            school = _school(db, "school-role")
            center = Organization(name="Center", slug="center-role", organization_type="education_center")
            db.add(center)
            db.flush()
            _member(db, school, director, "director")
            _member(db, school, ordinary_teacher, "teacher")

            membership = add_organization_member(
                school.id,
                OrganizationMembershipCreate(user_id=psychologist.id, role="psychologist"),
                director,
                db,
            )
            assert membership.role == "psychologist"
            assert "psychologist" in get_active_org_roles(psychologist.id, school.id, db)

            another = _user(db, "teacher-no-director@school.test")
            _member(db, school, another, "teacher")
            with pytest.raises(HTTPException) as denied:
                add_organization_member(
                    school.id,
                    OrganizationMembershipCreate(user_id=ordinary_teacher.id, role="psychologist"),
                    another,
                    db,
                )
            assert denied.value.status_code == 403

            admin = _user(db, "platform-admin@school.test", role="admin")
            with pytest.raises(HTTPException) as center_denied:
                add_organization_member(
                    center.id,
                    OrganizationMembershipCreate(user_id=another.id, role="psychologist"),
                    admin,
                    db,
                )
            assert center_denied.value.status_code == 422
    finally:
        engine.dispose()


def test_expired_safeguarding_referrals_are_deleted_by_retention_sweep(tmp_path):
    from app.services.safeguarding_retention import purge_expired_safeguarding_referrals

    engine = _db(tmp_path)
    try:
        with Session(engine) as db:
            learner = _user(db, "expired-learner@school.test", "student")
            psychologist = _user(db, "retained-learner-psych@school.test")
            school = _school(db, "school-retention")
            _member(db, school, learner, "student")
            _member(db, school, psychologist, "psychologist")
            now = datetime.now(timezone.utc)
            expired = SafeguardingReferral(
                organization_id=school.id,
                learner_id=learner.id,
                assigned_to=psychologist.id,
                created_by=learner.id,
                source="ai_signal",
                risk_level="support",
                categories=["acute_distress"],
                reason_codes=["acute_distress:current"],
                status="pending",
                expires_at=now - timedelta(seconds=1),
            )
            active = SafeguardingReferral(
                organization_id=school.id,
                learner_id=learner.id,
                assigned_to=psychologist.id,
                created_by=learner.id,
                source="ai_signal",
                risk_level="support",
                categories=["acute_distress"],
                reason_codes=["acute_distress:current"],
                status="closed",
                resolution_code="support_provided",
                closed_at=now,
                expires_at=now + timedelta(days=1),
            )
            db.add_all([expired, active])
            db.commit()

            deleted = purge_expired_safeguarding_referrals(db, now=now)
            db.commit()
            assert deleted == 1
            remaining = list(db.scalars(select(SafeguardingReferral)).all())
            assert [item.id for item in remaining] == [active.id]
    finally:
        engine.dispose()


def test_selected_non_school_class_does_not_fall_back_to_another_school(tmp_path):
    engine = _db(tmp_path)
    try:
        with Session(engine) as db:
            learner = _user(db, "multi-org-learner@school.test", "student")
            creator = _user(db, "class-creator@school.test")
            school = _school(db, "school-multi-org")
            center = Organization(name="Center Multi", slug="center-multi-org", organization_type="education_center")
            db.add(center)
            db.flush()
            _member(db, school, learner, "student")
            _member(db, center, learner, "student")
            selected_class = Classroom(
                organization_id=center.id,
                created_by=creator.id,
                name="Center class",
                join_code="CENTER-01",
            )
            db.add(selected_class)
            db.flush()

            result = create_or_update_ai_safeguarding_referral(
                db,
                learner,
                _risk(),
                class_id=selected_class.id,
                retention_days=30,
            )
            assert result is None
            assert db.scalar(select(SafeguardingReferral)) is None
    finally:
        engine.dispose()


def test_ending_psychologist_membership_requeues_open_cases_without_student_identity(tmp_path):
    from app.routers.organizations import end_organization_member

    engine = _db(tmp_path)
    try:
        with Session(engine) as db:
            learner = _user(db, "requeue-learner@school.test", "student", "Amina")
            director = _user(db, "requeue-director@school.test")
            psychologist = _user(db, "requeue-psych@school.test")
            school = _school(db, "school-requeue")
            _member(db, school, learner, "student")
            _member(db, school, director, "director")
            psychologist_membership = _member(db, school, psychologist, "psychologist")
            case = SafeguardingReferral(
                organization_id=school.id,
                learner_id=learner.id,
                assigned_to=psychologist.id,
                created_by=learner.id,
                source="ai_signal",
                risk_level="serious",
                categories=["bullying"],
                reason_codes=["bullying:current"],
                status="in_progress",
                expires_at=datetime.now(timezone.utc) + timedelta(days=30),
            )
            db.add(case)
            db.commit()

            response = end_organization_member(
                school.id, psychologist_membership.id, director, db
            )
            assert response.status_code == 204
            db.refresh(case)
            assert case.assigned_to is None
            assert case.status == "pending_assignment"

            dispatch = safeguarding.list_unassigned_safeguarding_cases(school.id, director, db)
            assert len(dispatch) == 1
            assert dispatch[0]["id"] == case.id
            assert "learner_id" not in dispatch[0]
    finally:
        engine.dispose()


def test_unavailable_psychologist_is_requeued_by_health_sweep(tmp_path):
    from app.services.safeguarding_retention import requeue_unstaffed_safeguarding_referrals

    engine = _db(tmp_path)
    try:
        with Session(engine) as db:
            learner = _user(db, "unavailable-learner@school.test", "student")
            psychologist = _user(db, "unavailable-psych@school.test")
            school = _school(db, "school-unavailable")
            _member(db, school, learner, "student")
            _member(db, school, psychologist, "psychologist")
            case = SafeguardingReferral(
                organization_id=school.id,
                learner_id=learner.id,
                assigned_to=psychologist.id,
                created_by=learner.id,
                source="ai_signal",
                risk_level="serious",
                categories=["abuse"],
                reason_codes=["abuse:current"],
                status="acknowledged",
                expires_at=datetime.now(timezone.utc) + timedelta(days=30),
            )
            db.add(case)
            db.commit()
            psychologist.is_active = False
            db.commit()

            requeued = requeue_unstaffed_safeguarding_referrals(db)
            db.commit()
            db.refresh(case)
            assert requeued == 1
            assert case.assigned_to is None
            assert case.status == "pending_assignment"
            event = db.scalar(
                select(SafeguardingSystemEvent).where(
                    SafeguardingSystemEvent.referral_id == case.id,
                    SafeguardingSystemEvent.action == "safeguarding.referral.unassign",
                )
            )
            assert event is not None
            assert event.actor_id is None
    finally:
        engine.dispose()


def test_safeguarding_email_notification_is_generic_and_delivery_is_audited(tmp_path, monkeypatch):
    from app.services.safeguarding_notifications import (
        enqueue_safeguarding_notification,
        process_pending_safeguarding_notifications,
    )

    engine = _db(tmp_path)
    sent = []
    monkeypatch.setattr(
        "app.services.safeguarding_notifications.send_safeguarding_alert_email",
        lambda kind, recipient, display_name: sent.append((kind, recipient, display_name)),
    )
    try:
        with Session(engine) as db:
            learner = _user(db, "email-learner@school.test", "student", "Secret Student")
            psychologist = _user(db, "email-psych@school.test", name="Psychologist")
            school = _school(db, "school-email")
            _member(db, school, learner, "student")
            _member(db, school, psychologist, "psychologist")
            case = SafeguardingReferral(
                organization_id=school.id,
                learner_id=learner.id,
                assigned_to=psychologist.id,
                created_by=learner.id,
                source="ai_signal",
                risk_level="urgent",
                categories=["self_harm"],
                reason_codes=["self_harm:current"],
                status="pending",
                assigned_at=datetime.now(timezone.utc),
                expires_at=datetime.now(timezone.utc) + timedelta(days=30),
            )
            db.add(case)
            db.flush()
            enqueue_safeguarding_notification(db, case, psychologist.id, "assignment")
            db.commit()

            result = process_pending_safeguarding_notifications(db)
            db.commit()
            assert result == {"sent": 1, "failed": 0, "pending": 0}
            assert sent == [("assignment", psychologist.email, psychologist.display_name)]
            notification = db.scalar(select(SafeguardingNotification))
            assert notification.status == "sent"
            assert notification.sent_at is not None
            event = db.scalar(
                select(SafeguardingSystemEvent).where(
                    SafeguardingSystemEvent.referral_id == case.id,
                    SafeguardingSystemEvent.action == "safeguarding.notification.sent",
                )
            )
            assert event is not None
            assert event.actor_id is None
    finally:
        engine.dispose()


def test_unacknowledged_case_escalates_to_school_lead_queue_after_configured_sla(tmp_path, monkeypatch):
    from app.services.safeguarding_notifications import process_pending_safeguarding_notifications
    from app.services.safeguarding_retention import escalate_unacknowledged_safeguarding_referrals

    engine = _db(tmp_path)
    sent = []
    monkeypatch.setattr(
        "app.services.safeguarding_notifications.send_safeguarding_alert_email",
        lambda kind, recipient, display_name: sent.append((kind, recipient)),
    )
    try:
        with Session(engine) as db:
            learner = _user(db, "sla-learner@school.test", "student", "Private Name")
            director = _user(db, "sla-director@school.test", name="Director")
            deputy = _user(db, "sla-deputy@school.test", name="Deputy")
            psychologist = _user(db, "sla-psych@school.test", name="Psychologist")
            school = _school(db, "school-sla")
            _member(db, school, learner, "student")
            _member(db, school, director, "director")
            _member(db, school, deputy, "deputy")
            _member(db, school, psychologist, "psychologist")
            now = datetime.now(timezone.utc)
            case = SafeguardingReferral(
                organization_id=school.id,
                learner_id=learner.id,
                assigned_to=psychologist.id,
                created_by=learner.id,
                source="ai_signal",
                risk_level="urgent",
                categories=["self_harm"],
                reason_codes=["self_harm:current"],
                status="pending",
                assigned_at=now - timedelta(minutes=20),
                expires_at=now + timedelta(days=30),
            )
            db.add(case)
            db.commit()

            escalated_count = escalate_unacknowledged_safeguarding_referrals(
                db, acknowledgement_sla_minutes=15, now=now
            )
            db.commit()
            db.refresh(case)
            assert escalated_count == 1
            assert case.status == "escalated"
            assert case.assigned_to is None
            assert case.assigned_at is None

            dispatch = safeguarding.list_unassigned_safeguarding_cases(school.id, director, db)
            assert len(dispatch) == 1
            assert "learner_id" not in dispatch[0]
            delivery = process_pending_safeguarding_notifications(db, now=now + timedelta(seconds=5))
            db.commit()
            assert delivery["sent"] == 2
            assert set(sent) == {
                ("escalation", director.email),
                ("escalation", deputy.email),
            }
            assert all("Private Name" not in str(item) for item in sent)
    finally:
        engine.dispose()


def test_failed_psychologist_alert_moves_case_to_director_fallback(tmp_path, monkeypatch):
    from app.services.safeguarding_notifications import (
        enqueue_safeguarding_notification,
        process_pending_safeguarding_notifications,
    )

    engine = _db(tmp_path)
    monkeypatch.setattr(
        "app.services.safeguarding_notifications.send_safeguarding_alert_email",
        lambda *args: None,
    )
    try:
        with Session(engine) as db:
            learner = _user(db, "fallback-learner@school.test", "student", "Hidden Learner")
            director = _user(db, "fallback-director@school.test", name="Director")
            psychologist = _user(db, "fallback-psych@school.test", name="Psychologist")
            school = _school(db, "school-fallback")
            _member(db, school, learner, "student")
            _member(db, school, director, "director")
            _member(db, school, psychologist, "psychologist")
            case = SafeguardingReferral(
                organization_id=school.id,
                learner_id=learner.id,
                assigned_to=psychologist.id,
                created_by=learner.id,
                source="ai_signal",
                risk_level="serious",
                categories=["abuse"],
                reason_codes=["abuse:current"],
                status="pending",
                assigned_at=datetime.now(timezone.utc),
                expires_at=datetime.now(timezone.utc) + timedelta(days=30),
            )
            db.add(case)
            db.flush()
            enqueue_safeguarding_notification(db, case, psychologist.id, "assignment")
            psychologist.email_verified = False
            db.commit()

            result = process_pending_safeguarding_notifications(db)
            db.commit()
            db.refresh(case)
            assert result["failed"] == 1
            assert case.status == "escalated"
            assert case.assigned_to is None
            dispatch = safeguarding.list_unassigned_safeguarding_cases(school.id, director, db)
            assert len(dispatch) == 1
            assert "learner_id" not in dispatch[0]
    finally:
        engine.dispose()


def test_safeguarding_email_body_never_contains_student_or_case_data(monkeypatch):
    from app.email_service import send_safeguarding_alert_email

    captured = []
    monkeypatch.setenv("EMAIL_PROVIDER", "resend")
    monkeypatch.setenv("EMAIL_FROM_ADDRESS", "notifications@example.test")
    monkeypatch.setenv("FRONTEND_BASE_URL", "https://rahat.example.test")
    monkeypatch.setenv("RESEND_API_KEY", "test-key")
    monkeypatch.setattr(
        "app.email_service._send_with_resend",
        lambda *args: captured.append(args),
    )

    send_safeguarding_alert_email(
        "assignment",
        "psychologist@example.test",
        "Məktəb psixoloqu",
    )
    assert len(captured) == 1
    _, _, recipient, subject, text_body, html_body = captured[0]
    assert recipient == "psychologist@example.test"
    assert "şagirdin adı" in text_body
    assert "şagirdin adı" in html_body
    assert "learner_id" not in text_body
    assert "case_id" not in text_body
    assert "risk təfərrüatları" in text_body
    assert "Məktəb psixoloqu" in text_body
    assert subject


def test_safeguarding_email_delivery_retries_then_marks_provider_acceptance(tmp_path, monkeypatch):
    from app.services.safeguarding_notifications import (
        enqueue_safeguarding_notification,
        process_pending_safeguarding_notifications,
    )

    engine = _db(tmp_path)
    attempts = {"count": 0}

    def flaky_sender(*args):
        attempts["count"] += 1
        if attempts["count"] < 3:
            raise RuntimeError("provider unavailable")

    monkeypatch.setattr(
        "app.services.safeguarding_notifications.send_safeguarding_alert_email",
        flaky_sender,
    )
    try:
        with Session(engine) as db:
            learner = _user(db, "retry-learner@school.test", "student")
            psychologist = _user(db, "retry-psych@school.test")
            school = _school(db, "school-retry")
            _member(db, school, learner, "student")
            _member(db, school, psychologist, "psychologist")
            start = datetime.now(timezone.utc)
            case = SafeguardingReferral(
                organization_id=school.id,
                learner_id=learner.id,
                assigned_to=psychologist.id,
                created_by=learner.id,
                source="ai_signal",
                risk_level="support",
                categories=["acute_distress"],
                reason_codes=["acute_distress:current"],
                status="pending",
                assigned_at=start,
                expires_at=start + timedelta(days=30),
            )
            db.add(case)
            db.flush()
            enqueue_safeguarding_notification(db, case, psychologist.id, "assignment")
            db.commit()

            first_now = datetime.now(timezone.utc) + timedelta(seconds=5)
            first = process_pending_safeguarding_notifications(db, now=first_now)
            db.commit()
            assert first["pending"] == 1
            second = process_pending_safeguarding_notifications(
                db, now=first_now + timedelta(minutes=2)
            )
            db.commit()
            assert second["pending"] == 1
            third = process_pending_safeguarding_notifications(
                db, now=first_now + timedelta(minutes=6)
            )
            db.commit()
            assert third["sent"] == 1
            notification = db.scalar(select(SafeguardingNotification))
            assert notification.status == "sent"
            assert notification.attempts == 3
            assert notification.sent_at is not None
            assert attempts["count"] == 3
    finally:
        engine.dispose()


def test_selected_school_class_routes_referral_only_to_that_school(tmp_path):
    engine = _db(tmp_path)
    try:
        with Session(engine) as db:
            learner = _user(db, "two-schools-learner@school.test", "student")
            creator = _user(db, "two-schools-creator@school.test")
            psychologist1 = _user(db, "two-schools-psych1@school.test")
            psychologist2 = _user(db, "two-schools-psych2@school.test")
            school1 = _school(db, "school-selected-one")
            school2 = _school(db, "school-selected-two")
            _member(db, school1, learner, "student")
            _member(db, school2, learner, "student")
            _member(db, school1, psychologist1, "psychologist")
            _member(db, school2, psychologist2, "psychologist")
            selected_class = Classroom(
                organization_id=school2.id,
                created_by=creator.id,
                name="Selected school class",
                join_code="SCHOOL-SELECT-02",
            )
            db.add(selected_class)
            db.flush()

            case = create_or_update_ai_safeguarding_referral(
                db,
                learner,
                _risk(),
                class_id=selected_class.id,
                retention_days=30,
            )
            assert case is not None
            assert case.organization_id == school2.id
            assert case.assigned_to == psychologist2.id
            assert case.organization_id != school1.id
    finally:
        engine.dispose()


def test_explicit_policy_self_harm_signal_cannot_be_lost_by_risk_classifier():
    from app.routers.ai import _risk_for_safeguarding_referral
    from app.services.rahat_ai.policy import PolicyAction, PolicyDecision
    from app.services.rahat_ai.risk_assessment import RiskAssessment, RiskLevel

    classifier_result = RiskAssessment(
        level=RiskLevel.LOW,
        categories=(),
        reason_codes=(),
        interrupt_tutoring=False,
        recommend_trusted_adult=False,
    )
    policy_result = PolicyDecision(
        action=PolicyAction.ESCALATE,
        reason_code="self_harm_immediate_risk",
    )

    referral_risk = _risk_for_safeguarding_referral(classifier_result, policy_result)
    assert referral_risk.level is RiskLevel.CRITICAL
    assert referral_risk.interrupt_tutoring is True
    assert referral_risk.recommend_trusted_adult is True
    assert "self_harm" in referral_risk.categories
    assert "self_harm_immediate_risk" in referral_risk.reason_codes


def test_psychologist_membership_does_not_grant_general_school_or_class_student_access(tmp_path):
    from fastapi import HTTPException

    from app.deps import get_class_for_user, get_active_org_roles
    from app.routers.classes import list_classes

    engine = _db(tmp_path)
    try:
        with Session(engine) as db:
            learner = _user(db, "psych-access-learner@school.test", "student")
            creator = _user(db, "psych-access-creator@school.test")
            psychologist = _user(db, "psych-access-psychologist@school.test")
            school = _school(db, "psych-access-school")
            _member(db, school, learner, "student")
            _member(db, school, psychologist, "psychologist")
            classroom = Classroom(
                organization_id=school.id,
                created_by=creator.id,
                name="Private class",
                join_code="PSYCH-ACCESS-01",
            )
            db.add(classroom)
            db.flush()
            db.add(
                ClassMember(
                    class_id=classroom.id,
                    user_id=learner.id,
                    role="student",
                )
            )
            db.flush()

            assert get_active_org_roles(psychologist.id, school.id, db) == {"psychologist"}
            assert list_classes(psychologist, db) == []
            with pytest.raises(HTTPException) as exc:
                get_class_for_user(classroom.id, psychologist, db)
            assert exc.value.status_code == 403
    finally:
        engine.dispose()


def test_safeguarding_referrals_fail_closed_without_email_provider(monkeypatch):
    from app.main import _validate_safeguarding_email_configuration

    for key in (
        "EMAIL_PROVIDER", "EMAIL_FROM_ADDRESS", "SMTP_FROM_EMAIL", "SMTP_HOST",
        "RESEND_FROM_EMAIL", "RESEND_API_KEY",
    ):
        monkeypatch.delenv(key, raising=False)
    with pytest.raises(RuntimeError, match="configured email provider"):
        _validate_safeguarding_email_configuration()


def test_safeguarding_referrals_accept_configured_smtp(monkeypatch):
    from app.main import _validate_safeguarding_email_configuration

    monkeypatch.setenv("EMAIL_PROVIDER", "smtp")
    monkeypatch.setenv("SMTP_HOST", "mail.school.test")
    monkeypatch.setenv("SMTP_FROM_EMAIL", "alerts@school.test")
    _validate_safeguarding_email_configuration()


def test_safeguarding_referrals_accept_configured_resend(monkeypatch):
    from app.main import _validate_safeguarding_email_configuration

    monkeypatch.setenv("EMAIL_PROVIDER", "resend")
    monkeypatch.setenv("RESEND_API_KEY", "test-key")
    monkeypatch.setenv("RESEND_FROM_EMAIL", "alerts@school.test")
    _validate_safeguarding_email_configuration()


def test_reassignment_to_same_psychologist_requeues_sent_assignment_alert(tmp_path):
    from app.services.safeguarding_notifications import enqueue_safeguarding_notification

    engine = _db(tmp_path)
    try:
        with Session(engine) as db:
            learner = _user(db, "same-assignee-learner@school.test", "student")
            psychologist = _user(db, "same-assignee-psych@school.test")
            school = _school(db, "school-same-assignee")
            _member(db, school, learner, "student")
            _member(db, school, psychologist, "psychologist")
            now = datetime.now(timezone.utc)
            case = SafeguardingReferral(
                organization_id=school.id,
                learner_id=learner.id,
                assigned_to=psychologist.id,
                created_by=learner.id,
                source="ai_signal",
                risk_level="serious",
                categories=["abuse"],
                reason_codes=["abuse:current"],
                status="pending",
                assigned_at=now,
                expires_at=now + timedelta(days=30),
            )
            db.add(case)
            db.flush()
            notification = enqueue_safeguarding_notification(
                db, case, psychologist.id, "assignment"
            )
            assert notification is not None
            notification.status = "sent"
            notification.attempts = 1
            notification.sent_at = now
            db.commit()

            # The case is escalated and later routed back to the same person.
            case.assigned_to = psychologist.id
            case.status = "pending"
            case.assigned_at = datetime.now(timezone.utc)
            requeued = enqueue_safeguarding_notification(
                db, case, psychologist.id, "assignment"
            )
            db.commit()
            db.refresh(requeued)

            assert requeued.id == notification.id
            assert requeued.status == "pending"
            assert requeued.attempts == 0
            assert requeued.sent_at is None
            assert requeued.next_attempt_at is not None
    finally:
        engine.dispose()


def test_unstaffed_referral_requeues_when_assignee_loses_teacher_role(tmp_path):
    from app.services.safeguarding_retention import requeue_unstaffed_safeguarding_referrals

    engine = _db(tmp_path)
    try:
        with Session(engine) as db:
            learner = _user(db, "role-change-learner@school.test", "student")
            psychologist = _user(db, "role-change-psych@school.test")
            director = _user(db, "role-change-director@school.test")
            school = _school(db, "school-role-change")
            _member(db, school, learner, "student")
            _member(db, school, psychologist, "psychologist")
            _member(db, school, director, "director")
            now = datetime.now(timezone.utc)
            case = SafeguardingReferral(
                organization_id=school.id,
                learner_id=learner.id,
                assigned_to=psychologist.id,
                created_by=learner.id,
                source="ai_signal",
                risk_level="serious",
                categories=["abuse"],
                reason_codes=["abuse:current"],
                status="pending",
                assigned_at=now,
                expires_at=now + timedelta(days=30),
            )
            db.add(case)
            db.flush()

            # The membership is still active, but the route rejects non-teacher users.
            psychologist.role = "student"
            count = requeue_unstaffed_safeguarding_referrals(db, now=now)
            db.commit()
            db.refresh(case)

            assert count == 1
            assert case.assigned_to is None
            assert case.status == "pending_assignment"
            assert case.acknowledged_at is None
            dispatch = safeguarding.list_unassigned_safeguarding_cases(school.id, director, db)
            assert len(dispatch) == 1
            assert dispatch[0]["id"] == case.id
    finally:
        engine.dispose()
