import uuid

from fastapi.testclient import TestClient

from app.config import Settings
from app.db import Base
from app.deps import hash_password
from app.main import create_app
from app.models import User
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

    # Exercise the authenticated chat route without a network/provider call.
    # The quota counter is isolated because its production implementation is
    # PostgreSQL-specific; quota behavior has its own tests.
    monkeypatch.setattr(
        "app.routers.ai._consume_daily_quota",
        lambda db, user, daily_limit: None,
    )
    monkeypatch.setattr(
        "app.routers.ai.generate_tutor_answer",
        lambda **kwargs: "Gəlin vurma cədvəlini addım-addım öyrənək.",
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
            headers=headers,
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

        feedback = client.post(
            "/api/v1/ai/chat/feedback",
            headers=headers,
            json={"request_id": request_id, "rating": "incorrect"},
        )
        assert feedback.status_code == 200
        assert feedback.json()["review_status"] == "pending_review"

        duplicate_feedback = client.post(
            "/api/v1/ai/chat/feedback",
            headers=headers,
            json={"request_id": request_id, "rating": "correct"},
        )
        assert duplicate_feedback.status_code == 409

    app.state.db_engine.dispose()
