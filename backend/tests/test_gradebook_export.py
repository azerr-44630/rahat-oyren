import csv
import io
import uuid
from datetime import datetime, timezone

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.config import Settings
from app.db import Base
from app.deps import hash_password
from app.main import create_app
from app.models import (
    Assignment,
    AuditLog,
    ClassMember,
    Classroom,
    Organization,
    OrganizationMembership,
    Submission,
    User,
)
import app.models  # noqa: F401


def test_teacher_gradebook_export_is_scoped_minimal_audited_and_csv_safe(tmp_path):
    database_url = f"sqlite+pysqlite:///{tmp_path / 'gradebook-export.sqlite'}"
    app = create_app(
        Settings(
            database_url=database_url,
            jwt_secret_key="test-only-gradebook-export-secret",
        )
    )
    Base.metadata.create_all(bind=app.state.db_engine)

    with app.state.session_factory.begin() as db:
        org = Organization(
            name="İxrac Sınaq Məktəbi",
            slug=f"export-{uuid.uuid4().hex[:8]}",
            organization_type="school",
        )
        teacher = User(
            email="export.teacher@rahat.test",
            display_name="Müəllim",
            role="teacher",
            password_hash=hash_password("TeacherPassword123!"),
            email_verified=True,
            is_active=True,
        )
        student = User(
            email="export.student@rahat.test",
            display_name="=HYPERLINK(\"https://example.invalid\")",
            role="student",
            password_hash=hash_password("StudentPassword123!"),
            email_verified=True,
            is_active=True,
        )
        db.add_all([org, teacher, student])
        db.flush()
        db.add(
            OrganizationMembership(
                organization_id=org.id,
                user_id=teacher.id,
                role="teacher",
                is_active=True,
            )
        )

        classroom = Classroom(
            organization_id=org.id,
            created_by=teacher.id,
            teacher_id=teacher.id,
            name="4A Riyaziyyat",
            join_code=uuid.uuid4().hex[:8].upper(),
        )
        db.add(classroom)
        db.flush()

        db.add(
            ClassMember(
                class_id=classroom.id,
                user_id=student.id,
                role="student",
            )
        )
        assignment = Assignment(
            class_id=classroom.id,
            created_by=teacher.id,
            title="Vurma cədvəli",
            max_score=10,
            is_published=True,
        )
        db.add(assignment)
        db.flush()
        db.add(
            Submission(
                assignment_id=assignment.id,
                student_id=student.id,
                content="PRIVATE_ANSWER_SHOULD_NOT_BE_EXPORTED",
                status="reviewed",
                score=8,
                feedback="Yaxşı iş",
                submitted_at=datetime.now(timezone.utc),
                reviewed_at=datetime.now(timezone.utc),
                reviewed_by=teacher.id,
            )
        )
        class_id = str(classroom.id)

    with TestClient(app) as client:
        teacher_login = client.post(
            "/api/v1/auth/login",
            json={"email": "export.teacher@rahat.test", "password": "TeacherPassword123!"},
        )
        assert teacher_login.status_code == 200
        teacher_headers = {
            "Authorization": f"Bearer {teacher_login.json()['access_token']}"
        }

        response = client.get(
            f"/api/v1/classes/{class_id}/gradebook.csv",
            headers=teacher_headers,
        )
        assert response.status_code == 200
        assert response.headers["cache-control"] == "no-store"
        assert response.headers["content-type"].startswith("text/csv")
        assert "attachment;" in response.headers["content-disposition"]

        rows = list(csv.reader(io.StringIO(response.content.decode("utf-8-sig"))))
        assert rows[0][0] == "Tapşırıq"
        assert rows[1][0] == "Vurma cədvəli"
        assert rows[1][1].startswith("'=")
        assert rows[1][2] == "reviewed"
        assert rows[1][3] == "8"
        assert "PRIVATE_ANSWER_SHOULD_NOT_BE_EXPORTED" not in response.text
        assert "export.student@rahat.test" not in response.text

        with client.app.state.session_factory() as db:
            audit = db.scalar(
                select(AuditLog).where(AuditLog.action == "class.gradebook.export")
            )
            assert audit is not None
            assert audit.details == {"row_count": 1, "export_format": "csv"}

        student_login = client.post(
            "/api/v1/auth/login",
            json={"email": "export.student@rahat.test", "password": "StudentPassword123!"},
        )
        assert student_login.status_code == 200
        student_response = client.get(
            f"/api/v1/classes/{class_id}/gradebook.csv",
            headers={"Authorization": f"Bearer {student_login.json()['access_token']}"},
        )
        assert student_response.status_code == 403

    app.state.db_engine.dispose()
