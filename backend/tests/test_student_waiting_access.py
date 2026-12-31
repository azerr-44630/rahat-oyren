import uuid

from fastapi.testclient import TestClient

from app.config import Settings
from app.db import Base
from app.deps import hash_password
from app.main import create_app
from app.models import AuditLog, RahatAIChatSession, RahatAIQualityRecord, User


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
        availability = client.get(
            "/api/v1/ai/teacher-review/availability",
            headers=headers,
        )
        assert availability.status_code == 200
        assert availability.json() == {"enabled": False}

        # Sharing with a teacher is explicitly unavailable (503) before the
        # pilot-organization gate is evaluated (which would otherwise be 403).
        share_org_id = str(uuid.uuid4())
        share_unavailable = client.post(
            "/api/v1/ai/chat/feedback",
            headers=headers,
            params={"organization_id": share_org_id},
            json={
                "request_id": str(uuid.uuid4()),
                "rating": "incorrect",
                "share_with_teacher": True,
                "organization_id": share_org_id,
                "question_text": "Nümunə sual",
                "answer_text": "Nümunə cavab",
            },
        )
        assert share_unavailable.status_code == 503, share_unavailable.text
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


def test_pilot_context_cleanup_and_consent_reapproval_are_fail_closed(tmp_path):
    app = _app(tmp_path, pilot_enabled=True)
    with app.state.session_factory.begin() as db:
        admin = User(
            email="pilot-lifecycle-admin@rahat.test",
            display_name="Platform admin",
            role="admin",
            password_hash=hash_password("Password123!"),
            email_verified=True,
            is_active=True,
        )
        student = User(
            email="pilot-lifecycle-student@rahat.test",
            display_name="Pilot şagirdi",
            role="student",
            password_hash=hash_password("Password123!"),
            email_verified=True,
            is_active=True,
        )
        db.add_all([admin, student])
        db.flush()
        student_id = str(student.id)

    with TestClient(app) as client:
        admin_headers = _login(client, "pilot-lifecycle-admin@rahat.test")
        student_headers = _login(client, "pilot-lifecycle-student@rahat.test")

        first_org = client.post("/api/v1/organizations", headers=admin_headers, json={
            "name": "Pilot məktəb A", "slug": "pilot-lifecycle-a", "organization_type": "school"
        })
        assert first_org.status_code == 201, first_org.text
        first_org_id = first_org.json()["id"]
        member = client.post(
            f"/api/v1/organizations/{first_org_id}/members",
            headers=admin_headers,
            json={"user_id": student_id, "role": "student"},
        )
        assert member.status_code == 201, member.text
        assert client.post(
            f"/api/v1/organizations/{first_org_id}/ai-pilot/approval",
            headers=admin_headers,
            params={"approved": "true"},
        ).status_code == 200
        consent = client.post(
            f"/api/v1/organizations/{first_org_id}/ai-pilot/consents/{student_id}",
            headers=admin_headers,
            params={"evidence_reference": "consent-registry:case-2026-001"},
        )
        assert consent.status_code == 200, consent.text

        created_session = client.post(
            "/api/v1/ai/chat/sessions",
            headers=student_headers,
            params={"organization_id": first_org_id},
            json={"topic_id": "riyaziyyat", "confirm_persistent_storage": True},
        )
        assert created_session.status_code == 201, created_session.text
        session_id = created_session.json()["session_id"]
        # Simulate a transcript row created before organization_id was added.
        with app.state.session_factory.begin() as db:
            legacy_session = db.get(RahatAIChatSession, uuid.UUID(session_id))
            assert legacy_session is not None
            legacy_session.organization_id = None

        second_org = client.post("/api/v1/organizations", headers=admin_headers, json={
            "name": "Pilot məktəb B", "slug": "pilot-lifecycle-b", "organization_type": "school"
        })
        assert second_org.status_code == 201, second_org.text
        second_org_id = second_org.json()["id"]
        second_member = client.post(
            f"/api/v1/organizations/{second_org_id}/members",
            headers=admin_headers,
            json={"user_id": student_id, "role": "student"},
        )
        assert second_member.status_code == 201, second_member.text
        assert client.post(
            f"/api/v1/organizations/{second_org_id}/ai-pilot/approval",
            headers=admin_headers,
            params={"approved": "true"},
        ).status_code == 200
        second_consent = client.post(
            f"/api/v1/organizations/{second_org_id}/ai-pilot/consents/{student_id}",
            headers=admin_headers,
            params={"evidence_reference": "consent-registry:case-2026-010"},
        )
        assert second_consent.status_code == 200, second_consent.text

        own_tenant_session = client.get(
            f"/api/v1/ai/chat/sessions/{session_id}",
            headers=student_headers,
            params={"organization_id": first_org_id},
        )
        assert own_tenant_session.status_code == 200, own_tenant_session.text
        with app.state.session_factory() as db:
            migrated_session = db.get(RahatAIChatSession, uuid.UUID(session_id))
            assert migrated_session.organization_id == uuid.UUID(first_org_id)
        other_tenant_session = client.get(
            f"/api/v1/ai/chat/sessions/{session_id}",
            headers=student_headers,
            params={"organization_id": second_org_id},
        )
        assert other_tenant_session.status_code == 404, other_tenant_session.text

        ambiguous = client.get("/api/v1/ai/me/memory", headers=student_headers)
        assert ambiguous.status_code == 400, ambiguous.text
        explicit = client.get(
            "/api/v1/ai/me/memory",
            headers=student_headers,
            params={"organization_id": first_org_id},
        )
        assert explicit.status_code == 200, explicit.text

        with app.state.session_factory.begin() as db:
            learner = db.query(User).filter(User.id == uuid.UUID(student_id)).one()
            quality_record = RahatAIQualityRecord(
                id=uuid.uuid4(),
                learner_id=learner.id,
                score=1,
                topic_id="riyaziyyat",
                event_codes=["route_fallback"],
                safety_violation=False,
            )
            db.add(quality_record)
            feedback_request_id = str(quality_record.id)

        revoked = client.delete(
            f"/api/v1/organizations/{first_org_id}/ai-pilot/consents/{student_id}",
            headers=admin_headers,
        )
        assert revoked.status_code == 204
        assert client.get(
            "/api/v1/ai/me/memory",
            headers=student_headers,
            params={"organization_id": first_org_id},
        ).status_code == 403

        # Every student-facing operation remains denied after consent revocation.
        denied_routes = [
            client.patch(
                "/api/v1/ai/me/memory",
                headers=student_headers,
                params={"organization_id": first_org_id},
                json={"humor_preference": "avoid"},
            ).status_code,
            client.post(
                "/api/v1/ai/me/signals",
                headers=student_headers,
                params={"organization_id": first_org_id},
                json={"topic_id": "riyaziyyat", "signal": "requested_simpler_example"},
            ).status_code,
            client.post(
                "/api/v1/ai/me/plan",
                headers=student_headers,
                params={"organization_id": first_org_id},
                json={"topic_id": "riyaziyyat"},
            ).status_code,
            client.post(
                "/api/v1/ai/chat",
                headers=student_headers,
                params={"organization_id": first_org_id},
                json={"topic_id": "riyaziyyat", "message": "Kömək et", "recent_messages": []},
            ).status_code,
            client.post(
                "/api/v1/ai/chat/feedback",
                headers=student_headers,
                params={"organization_id": first_org_id},
                json={"request_id": feedback_request_id, "rating": "incorrect"},
            ).status_code,
            client.post(
                "/api/v1/ai/chat/sessions",
                headers=student_headers,
                params={"organization_id": first_org_id},
                json={"topic_id": "riyaziyyat", "confirm_persistent_storage": True},
            ).status_code,
            client.get(
                f"/api/v1/ai/chat/sessions/{session_id}",
                headers=student_headers,
                params={"organization_id": first_org_id},
            ).status_code,
            client.get(
                f"/api/v1/ai/chat/feedback/{feedback_request_id}/review-case",
                headers=student_headers,
                params={"organization_id": first_org_id},
            ).status_code,
        ]
        assert denied_routes == [403] * len(denied_routes), denied_routes
        availability = client.get(
            "/api/v1/ai/teacher-review/availability",
            headers=student_headers,
        )
        assert availability.status_code == 200, availability.text
        assert availability.json() == {"enabled": False}

        # Privacy cleanup remains available after pilot consent is revoked.
        assert client.delete(
            "/api/v1/ai/me/memory",
            headers=student_headers,
        ).status_code == 204
        assert client.delete(
            f"/api/v1/ai/chat/sessions/{session_id}",
            headers=student_headers,
        ).status_code == 204

        same_evidence = client.post(
            f"/api/v1/organizations/{first_org_id}/ai-pilot/consents/{student_id}",
            headers=admin_headers,
            params={
                "evidence_reference": "  CONSENT-registry:case-2026-001  ",
                "reason": "Yenidən baxış",
            },
        )
        assert same_evidence.status_code == 409, same_evidence.text
        missing_reason = client.post(
            f"/api/v1/organizations/{first_org_id}/ai-pilot/consents/{student_id}",
            headers=admin_headers,
            params={"evidence_reference": "consent-registry:case-2026-002"},
        )
        assert missing_reason.status_code == 422, missing_reason.text
        reapproved = client.post(
            f"/api/v1/organizations/{first_org_id}/ai-pilot/consents/{student_id}",
            headers=admin_headers,
            params={
                "evidence_reference": "consent-registry:case-2026-002",
                "reason": "Yeni təsdiq sənədi yoxlanıldı",
            },
        )
        assert reapproved.status_code == 200, reapproved.text

    with app.state.session_factory() as db:
        session_deletions = db.query(AuditLog).filter(
            AuditLog.action == "rahat_ai.chat_session.delete"
        ).all()
        assert len(session_deletions) == 1
        assert session_deletions[0].organization_id is not None
        reapproval_logs = db.query(AuditLog).filter(
            AuditLog.action == "consent_reapproved"
        ).all()
        assert len(reapproval_logs) == 1
        assert reapproval_logs[0].details["previous_evidence_reference"] == "consent-registry:case-2026-001"
        assert reapproval_logs[0].details["new_evidence_reference"] == "consent-registry:case-2026-002"
        assert reapproval_logs[0].details["reason"] == "Yeni təsdiq sənədi yoxlanıldı"

    app.state.db_engine.dispose()
