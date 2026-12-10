import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.config import Settings
from app.db import Base
from app.deps import create_access_token, hash_password
from app.main import create_app
from app.models import AuditLog, Organization, OrganizationMembership, User
import app.models  # noqa: F401


@pytest.fixture()
def invitation_client(tmp_path):
    database_url = f"sqlite+pysqlite:///{tmp_path / 'teacher-invitation.sqlite'}"
    app = create_app(
        Settings(
            database_url=database_url,
            jwt_secret_key="test-only-teacher-invitation-secret",
        )
    )
    Base.metadata.create_all(bind=app.state.db_engine)
    sent_emails = []

    with app.state.session_factory.begin() as db:
        org = Organization(
            name="Pilot Məktəbi",
            slug=f"pilot-{uuid.uuid4().hex[:8]}",
            organization_type="school",
        )
        director = User(
            email="director@rahat.test",
            display_name="Məktəb Direktoru",
            role="teacher",
            password_hash=hash_password("DirectorPassword123!"),
            email_verified=True,
            is_active=True,
        )
        deputy = User(
            email="deputy@rahat.test",
            display_name="Məktəb Müavini",
            role="teacher",
            password_hash=hash_password("DeputyPassword123!"),
            email_verified=True,
            is_active=True,
        )
        student = User(
            email="student@rahat.test",
            display_name="Pilot Şagirdi",
            role="student",
            password_hash=hash_password("StudentPassword123!"),
            email_verified=True,
            is_active=True,
        )
        db.add_all([org, director, deputy, student])
        db.flush()
        db.add_all(
            [
                OrganizationMembership(
                    organization_id=org.id,
                    user_id=director.id,
                    role="director",
                    is_active=True,
                ),
                OrganizationMembership(
                    organization_id=org.id,
                    user_id=deputy.id,
                    role="deputy",
                    is_active=True,
                ),
            ]
        )
        org_id = str(org.id)
        director_id = director.id
        deputy_id = deputy.id
        student_id = student.id

    director_token = create_access_token(
        director_id, "teacher", app.state.settings, token_version=0
    )
    deputy_token = create_access_token(
        deputy_id, "teacher", app.state.settings, token_version=0
    )
    app.state.email_sender = lambda kind, email, name, token: sent_emails.append(
        (kind, email, name, token)
    )

    with TestClient(app) as client:
        yield client, org_id, director_token, deputy_token, sent_emails, student_id

    app.state.db_engine.dispose()


def test_director_can_invite_teacher_and_teacher_can_activate_account(invitation_client):
    client, org_id, director_token, _, sent_emails, _ = invitation_client
    response = client.post(
        f"/api/v1/organizations/{org_id}/teacher-invitations",
        headers={"Authorization": f"Bearer {director_token}"},
        json={"email": "new.teacher@rahat.test", "display_name": "Yeni Müəllim"},
    )

    assert response.status_code == 202
    assert response.json()["status"] == "invitation_sent"
    assert sent_emails[0][0] == "teacher_invitation"
    assert sent_emails[0][1] == "new.teacher@rahat.test"

    with client.app.state.session_factory() as db:
        teacher = db.scalar(select(User).where(User.email == "new.teacher@rahat.test"))
        assert teacher is not None
        assert teacher.role == "teacher"
        assert teacher.email_verified is False
        membership = db.scalar(
            select(OrganizationMembership).where(
                OrganizationMembership.organization_id == uuid.UUID(org_id),
                OrganizationMembership.user_id == teacher.id,
                OrganizationMembership.role == "teacher",
                OrganizationMembership.is_active.is_(True),
            )
        )
        assert membership is not None

    accepted = client.post(
        "/api/v1/auth/accept-teacher-invitation",
        json={
            "token": sent_emails[0][3],
            "new_password": "TeacherOwnPassword123!",
        },
    )
    assert accepted.status_code == 200
    reused = client.post(
        "/api/v1/auth/accept-teacher-invitation",
        json={
            "token": sent_emails[0][3],
            "new_password": "AnotherTeacherPassword456!",
        },
    )
    assert reused.status_code == 400
    with client.app.state.session_factory() as db:
        accepted_audit = db.scalar(
            select(AuditLog).where(
                AuditLog.action == "organization.teacher_invitation.accept"
            )
        )
        assert accepted_audit is not None

    login = client.post(
        "/api/v1/auth/login",
        json={
            "email": "new.teacher@rahat.test",
            "password": "TeacherOwnPassword123!",
        },
    )
    assert login.status_code == 200
    assert login.json()["user"]["role"] == "teacher"


def test_deputy_cannot_invite_teacher(invitation_client):
    client, org_id, _, deputy_token, sent_emails, _ = invitation_client
    response = client.post(
        f"/api/v1/organizations/{org_id}/teacher-invitations",
        headers={"Authorization": f"Bearer {deputy_token}"},
        json={"email": "blocked.teacher@rahat.test", "display_name": "İcazəsiz"},
    )
    assert response.status_code == 403
    assert sent_emails == []


def test_student_account_cannot_be_promoted_by_teacher_invitation(invitation_client):
    client, org_id, director_token, _, sent_emails, _ = invitation_client
    response = client.post(
        f"/api/v1/organizations/{org_id}/teacher-invitations",
        headers={"Authorization": f"Bearer {director_token}"},
        json={"email": "student@rahat.test", "display_name": "Şagirdin hesabı"},
    )
    assert response.status_code == 409
    assert sent_emails == []
