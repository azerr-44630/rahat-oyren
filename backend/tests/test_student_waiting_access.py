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
