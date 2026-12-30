import uuid

from fastapi.testclient import TestClient

from app.config import Settings
from app.db import Base
from app.deps import hash_password
from app.main import create_app
from app.models import User


def _app(tmp_path, *, pilot_enabled: bool = False):
    database_url = f"sqlite+pysqlite:///{tmp_path / 'pilot-gate.sqlite'}"
    app = create_app(Settings(
        database_url=database_url,
        jwt_secret_key="test-only-pilot-gate-secret",
        rahat_ai_pilot_enabled=pilot_enabled,
    ))
    Base.metadata.create_all(bind=app.state.db_engine)
    return app


def _login(client: TestClient, email: str, password: str = "Password123!") -> dict[str, str]:
    response = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def test_unapproved_student_is_denied_all_learning_ai_routes_by_default(tmp_path):
    app = _app(tmp_path)
    with app.state.session_factory.begin() as db:
        student = User(
            email=f"waiting-{uuid.uuid4().hex[:8]}@rahat.test",
            display_name="Pilot təsdiqini gözləyən şagird",
            role="student",
            password_hash=hash_password("Password123!"),
            email_verified=True,
            is_active=True,
        )
        db.add(student)
        email = student.email

    with TestClient(app) as client:
        headers = _login(client, email)
        assert client.get("/api/v1/ai/me/memory", headers=headers).status_code == 403
        assert client.post("/api/v1/ai/me/plan", headers=headers, json={"topic_id": "riyaziyyat"}).status_code == 403
        assert client.post("/api/v1/ai/chat", headers=headers, json={
            "topic_id": "riyaziyyat", "message": "Kömək et", "recent_messages": []
        }).status_code == 403
    app.state.db_engine.dispose()


def test_pilot_requires_global_flag_approved_org_membership_and_active_consent(tmp_path):
    app = _app(tmp_path, pilot_enabled=True)
    with app.state.session_factory.begin() as db:
        admin = User(
            email="pilot-admin@rahat.test", display_name="Platform admin", role="admin",
            password_hash=hash_password("Password123!"), email_verified=True, is_active=True,
        )
        student = User(
            email="pilot-student@rahat.test", display_name="Pilot şagirdi", role="student",
            password_hash=hash_password("Password123!"), email_verified=True, is_active=True,
        )
        db.add_all([admin, student])
        db.flush()
        student_id = str(student.id)

    with TestClient(app) as client:
        admin_headers = _login(client, "pilot-admin@rahat.test")
        student_headers = _login(client, "pilot-student@rahat.test")
        denied = client.get("/api/v1/ai/me/memory", headers=student_headers)
        assert denied.status_code == 403

        org = client.post("/api/v1/organizations", headers=admin_headers, json={
            "name": "Pilot məktəb", "slug": "pilot-mekteb", "organization_type": "school"
        })
        assert org.status_code == 201, org.text
        org_id = org.json()["id"]
        member = client.post(f"/api/v1/organizations/{org_id}/members", headers=admin_headers, json={
            "user_id": student_id, "role": "student"
        })
        assert member.status_code == 201, member.text
        assert client.post(f"/api/v1/organizations/{org_id}/ai-pilot/approval",
            headers=admin_headers, params={"approved": "true"}).status_code == 200

        # Membership and school approval alone are insufficient.
        assert client.get("/api/v1/ai/me/memory", headers=student_headers).status_code == 403

        consent = client.post(
            f"/api/v1/organizations/{org_id}/ai-pilot/consents/{student_id}",
            headers=admin_headers,
            params={"evidence_reference": "consent-registry:case-2026-001"},
        )
        assert consent.status_code == 200, consent.text
        assert client.get("/api/v1/ai/me/memory", headers=student_headers).status_code == 200

        revoked = client.delete(
            f"/api/v1/organizations/{org_id}/ai-pilot/consents/{student_id}",
            headers=admin_headers,
        )
        assert revoked.status_code == 204
        assert client.get("/api/v1/ai/me/memory", headers=student_headers).status_code == 403

    app.state.db_engine.dispose()
