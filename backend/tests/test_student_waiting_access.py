import uuid

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.config import Settings
from app.db import Base
from app.deps import hash_password
from app.main import create_app
from app.models import RahatAIQualityRecord, User
from app.services.rahat_ai.retrieval import RetrievedEvidence
from app.services.rahat_ai.routing import RoutedAnswer
import app.models  # noqa: F401


def test_student_without_school_membership_can_use_non_provider_learning_features(tmp_path):
    database_url = f"sqlite+pysqlite:///{tmp_path / 'waiting-student.sqlite'}"
    app = create_app(
        Settings(
            database_url=database_url,
            jwt_secret_key="test-only-waiting-student-secret",
        )
    )
    Base.metadata.create_all(bind=app.state.db_engine)

    with app.state.session_factory.begin() as db:
        student = User(
            email=f"waiting-{uuid.uuid4().hex[:8]}@rahat.test",
            display_name="Məktəb üzvlüyünü gözləyən şagird",
            role="student",
            password_hash=hash_password("StudentPassword123!"),
            email_verified=True,
            is_active=True,
        )
        db.add(student)
        db.flush()
        student_email = student.email

    with TestClient(app) as client:
        login = client.post(
            "/api/v1/auth/login",
            json={"email": student_email, "password": "StudentPassword123!"},
        )
        assert login.status_code == 200
        headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

        organizations = client.get("/api/v1/organizations", headers=headers)
        assert organizations.status_code == 200
        assert organizations.json() == []

        memory = client.get("/api/v1/ai/me/memory", headers=headers)
        assert memory.status_code == 200
        assert memory.json()["topics"] == []
        assert memory.json()["humor_preference"] == "unknown"

        plan = client.post(
            "/api/v1/ai/me/plan",
            headers=headers,
            json={"topic_id": "vurma cədvəli"},
        )
        assert plan.status_code == 200
        assert plan.json()["topic_id"] == "vurma cədvəli"

    app.state.db_engine.dispose()



def test_student_without_school_membership_can_use_chat_route_with_stubbed_provider(
    tmp_path, monkeypatch
):
    database_url = f"sqlite+pysqlite:///{tmp_path / 'waiting-student-chat.sqlite'}"
    app = create_app(
        Settings(
            database_url=database_url,
            jwt_secret_key="test-only-waiting-student-chat-secret",
            openai_api_key="test-only-provider-key",
        )
    )
    Base.metadata.create_all(bind=app.state.db_engine)

    with app.state.session_factory.begin() as db:
        student = User(
            email=f"waiting-chat-{uuid.uuid4().hex[:8]}@rahat.test",
            display_name="Məktəb üzvlüyünü gözləyən şagird",
            role="student",
            password_hash=hash_password("StudentPassword123!"),
            email_verified=True,
            is_active=True,
        )
        db.add(student)
        db.flush()
        student_email = student.email

    # Exercise the authenticated route with the real transactional quota ledger.
    # Only the external provider is stubbed; SQLite supports this ledger's test path.
    provider_calls = []
    def fake_provider(**kwargs):
        provider_calls.append(kwargs)
        return "Gəlin vurma cədvəlini addım-addım öyrənək."

    monkeypatch.setattr(
        "app.routers.ai.generate_with_provider_fallback",
        fake_provider,
    )

    with TestClient(app) as client:
        login = client.post(
            "/api/v1/auth/login",
            json={"email": student_email, "password": "StudentPassword123!"},
        )
        assert login.status_code == 200
        headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

        assert client.get("/api/v1/organizations", headers=headers).json() == []
        chat = client.post(
            "/api/v1/ai/chat",
            headers={**headers, "Idempotency-Key": "waiting-student-chat-once"},
            json={
                "topic_id": "vurma cədvəli",
                "message": "Vurma cədvəlini izah et.",
                "recent_messages": [],
            },
        )
        assert chat.status_code == 200
        assert chat.json()["answer"] == "Gəlin vurma cədvəlini addım-addım öyrənək."
        assert chat.json()["route"] == "fallback"
        assert chat.json()["sources"] == []
        request_id = chat.json()["request_id"]

        duplicate_chat = client.post(
            "/api/v1/ai/chat",
            headers={**headers, "Idempotency-Key": "waiting-student-chat-once"},
            json={
                "topic_id": "vurma cədvəli",
                "message": "Vurma cədvəlini izah et.",
                "recent_messages": [],
            },
        )
        assert duplicate_chat.status_code == 409
        assert duplicate_chat.json()["detail"]["code"] == "duplicate_ai_request"
        assert len(provider_calls) == 1

        feedback = client.post(
            "/api/v1/ai/chat/feedback",
            headers=headers,
            json={"request_id": request_id, "rating": "incorrect"},
        )
        assert feedback.status_code == 200
        assert feedback.json()["review_status"] == "recorded"
        with Session(app.state.db_engine) as audit_db:
            feedback_record = audit_db.get(
                RahatAIQualityRecord,
                uuid.UUID(request_id),
            )
            assert "feedback_recorded" in feedback_record.event_codes
            assert "feedback_rating:incorrect" in feedback_record.event_codes
            assert "knowledge_status:disputed" in feedback_record.event_codes

        duplicate_feedback = client.post(
            "/api/v1/ai/chat/feedback",
            headers=headers,
            json={"request_id": request_id, "rating": "correct"},
        )
        assert duplicate_feedback.status_code == 409

        local_source = RetrievedEvidence(
            record_id="verified-record-1",
            source_id="verified-source-1",
            topic_id="multiplication",
            lesson_id="lesson-multiplication",
            group_id="group-multiplication",
            license_id="CC-BY-4.0",
            license_version="4.0",
            review_audit_reference="teacher-audit-1",
            reviewed_by="teacher-reviewer",
            reviewed_at="2026-12-27T12:00:00+04:00",
            prompt="2 × 3 neçə edir?",
            target="2 × 3 = 6.",
            context=None,
            retrieval_score=1.5,
            source_reference="https://example.org/source",
        )
        monkeypatch.setattr(
            "app.routers.ai.generate_routed_tutor_answer",
            lambda **kwargs: RoutedAnswer(
                answer="2 × 3 = 6.",
                route="local",
                posterior=0.99,
                source_ids=("verified-source-1",),
                evidence_ids=("verified-record-1",),
                sources=(local_source,),
                fallback_reason=None,
                audit_codes=(
                    "route_local",
                    "posterior:0.99000000",
                    "evidence:verified-record-1",
                    "dataset_sha256:" + "a" * 64,
                    "tokenizer_sha256:" + "b" * 64,
                    "checkpoint_sha256:" + "c" * 64,
                ),
            ),
        )
        local_chat = client.post(
            "/api/v1/ai/chat",
            headers=headers,
            json={
                "topic_id": "vurma cədvəli",
                "message": "2 × 3 neçə edir?",
                "recent_messages": [],
            },
        )
        assert local_chat.status_code == 200
        assert local_chat.json()["route"] == "local"
        assert local_chat.json()["posterior"] == 0.99
        assert local_chat.json()["sources"][0]["record_id"] == "verified-record-1"
        assert local_chat.json()["sources"][0]["license_id"] == "CC-BY-4.0"

    app.state.db_engine.dispose()
