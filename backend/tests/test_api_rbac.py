import os
import uuid
from datetime import datetime, timedelta, timezone
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select, text
from sqlalchemy.engine import make_url

from app.config import Settings
from app.db import Base, normalize_database_url
from app.deps import hash_password
from app.models import (
    Assignment,
    AuditLog,
    ClassMember,
    Classroom,
    Organization,
    OrganizationMembership,
    RahatAIChatSession,
    RahatAILearningEvent,
    RahatAIQualityRecord,
    RahatAIReviewCase,
    Submission,
    User,
)
from app.main import create_app
from app.services.rahat_ai.review_integrity import content_hmac, serialize_context_messages


@pytest.fixture(scope="module")
def test_db_url() -> str:
    base_url = os.getenv("DATABASE_URL")
    if not base_url:
        pytest.skip("DATABASE_URL təyin edilməyib")

    if os.getenv("ALLOW_DESTRUCTIVE_TEST_DB_RESET") != "1":
        pytest.fail(
            "Təhlükəsizlik: test bazasının sıfırlanmasına icazə verilməyib. "
            "Yalnız lokal test mühitində ALLOW_DESTRUCTIVE_TEST_DB_RESET=1 təyin edin."
        )

    url = make_url(normalize_database_url(base_url))

    allowed_hosts = {"localhost", "127.0.0.1", "::1"}
    if (url.host or "").lower() not in allowed_hosts:
        pytest.fail(
            "Təhlükəsizlik: testlər yalnız lokal PostgreSQL serverində işləyə bilər."
        )

    test_db_name = "rahat_oyren_test"
    target_url = url.set(database=test_db_name)

    target_engine = create_engine(target_url)
    try:
        with target_engine.connect() as conn:
            conn.execute(text("SELECT 1"))

        Base.metadata.drop_all(bind=target_engine)
        Base.metadata.create_all(bind=target_engine)
    finally:
        target_engine.dispose()

    return target_url.render_as_string(hide_password=False)


@pytest.fixture()
def client(test_db_url: str):
    app = create_app(
        Settings(
            database_url=test_db_url,
            jwt_secret_key="test-only-secret-key-not-for-production",
            rahat_ai_teacher_review_enabled=True,
        )
    )
    app.state.email_sender = lambda *args: None
    with TestClient(app) as test_client:
        yield test_client


def _auth_header(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_end_to_end_rbac_and_resource_isolation(client: TestClient) -> None:
    # 1. Müəllimi və təşkilatı test bazasına əlavə edirik.
    with client.app.state.session_factory() as db:
        teacher = User(
            email="teacher1@rahat.az",
            password_hash=hash_password("Password123!"),
            display_name="Müəllim Əli",
            role="teacher",
        )
        org = Organization(
            name="Bakı 1 saylı Məktəb",
            slug="baki-1-mekteb",
            organization_type="school",
        )
        db.add_all([teacher, org])
        db.flush()
        db.add(
            OrganizationMembership(
                organization_id=org.id,
                user_id=teacher.id,
                role="teacher",
                is_active=True,
            )
        )
        db.commit()
        org_id = str(org.id)
        teacher_id = str(teacher.id)

    # Açıq qeydiyyatda teacher rolu istənilsə belə, server student təyin etməlidir.
    student_res = client.post(
        "/api/v1/auth/register",
        json={
            "email": "student1@rahat.az",
            "password": "Password123!",
            "display_name": "Şagird Aysel",
            "role": "teacher",
        },
    )
    assert student_res.status_code == 201
    assert student_res.json()["role"] == "student"
    student_id = student_res.json()["id"]

    outsider_res = client.post(
        "/api/v1/auth/register",
        json={
            "email": "outsider@rahat.az",
            "password": "Password123!",
            "display_name": "Kənar İstifadəçi",
            "role": "student",
        },
    )
    assert outsider_res.status_code == 201

    # Bu RBAC ssenarisində e-poçt təsdiqi ayrıca test olunur; test hesablarını təsdiqləyirik.
    with client.app.state.session_factory() as db:
        import uuid
        for user_id in (student_id, outsider_res.json()["id"]):
            account = db.get(User, uuid.UUID(user_id))
            account.password_hash = hash_password("Password123!")
            account.email_verified = True
        db.commit()

    # Şagirdə təşkilat üzvlüyü veririk (outsider kənarda qalır).
    with client.app.state.session_factory() as db:
        import uuid

        db.add(
            OrganizationMembership(
                organization_id=uuid.UUID(org_id),
                user_id=uuid.UUID(student_id),
                role="student",
                is_active=True,
            )
        )
        db.commit()

    # 2. Giriş və tokenlərin alınması
    teacher_token = client.post(
        "/api/v1/auth/login",
        json={"email": "teacher1@rahat.az", "password": "Password123!"},
    ).json()["access_token"]

    student_token = client.post(
        "/api/v1/auth/login",
        json={"email": "student1@rahat.az", "password": "Password123!"},
    ).json()["access_token"]

    outsider_token = client.post(
        "/api/v1/auth/login",
        json={"email": "outsider@rahat.az", "password": "Password123!"},
    ).json()["access_token"]

    # 3. Şagird sinif yarada bilməməlidir (403)
    forbidden_class = client.post(
        "/api/v1/classes",
        headers=_auth_header(student_token),
        json={"organization_id": org_id, "name": "İcazəsiz Sinif"},
    )
    assert forbidden_class.status_code == 403

    # 4. Müəllim sinif yaradır və şagirdi əlavə edir
    class_res = client.post(
        "/api/v1/classes",
        headers=_auth_header(teacher_token),
        json={
            "organization_id": org_id,
            "name": "Python 101",
            "description": "Başlanğıc qrup",
        },
    )
    assert class_res.status_code == 201
    class_id = class_res.json()["id"]

    add_member_res = client.post(
        f"/api/v1/classes/{class_id}/members",
        headers=_auth_header(teacher_token),
        json={"user_id": student_id, "role": "student"},
    )
    assert add_member_res.status_code == 201

    # Şagird müəllimi sinifdən çıxara bilməməlidir (403)
    student_kick_teacher = client.delete(
        f"/api/v1/classes/{class_id}/members/{teacher_id}",
        headers=_auth_header(student_token),
    )
    assert student_kick_teacher.status_code == 403

    # 5. Kənar istifadəçi sinfi görə bilməməlidir (403)
    outsider_get_class = client.get(
        f"/api/v1/classes/{class_id}",
        headers=_auth_header(outsider_token),
    )
    assert outsider_get_class.status_code == 403

    outsider_grade_update = client.patch(
        f"/api/v1/classes/{class_id}",
        headers=_auth_header(outsider_token),
        json={"grade_level": 5},
    )
    assert outsider_grade_update.status_code == 403

    # 6. Müəllim əvvəl dərc olunmamış (draft) tapşırıq yaradır -> şagird görməməlidir
    draft_asg = client.post(
        f"/api/v1/classes/{class_id}/assignments",
        headers=_auth_header(teacher_token),
        json={
            "title": "Döngülər",
            "instructions": "for və while nümunələri yazın",
            "max_score": 100,
            "due_at": "2026-12-31T12:00:00Z",
            "is_published": False,
        },
    )
    assert draft_asg.status_code == 201
    assert draft_asg.json()["due_at"].startswith("2026-12-31T12:00:00")
    asg_id = draft_asg.json()["id"]

    student_list_before = client.get(
        f"/api/v1/classes/{class_id}/assignments",
        headers=_auth_header(student_token),
    )
    assert student_list_before.status_code == 200
    assert student_list_before.json() == []

    # 7. Müəllim tapşırığı dərc edir -> şagird görür və təhvil verir
    pub_res = client.patch(
        f"/api/v1/assignments/{asg_id}",
        headers=_auth_header(teacher_token),
        json={"is_published": True},
    )
    assert pub_res.status_code == 200

    empty_patch = client.patch(
        f"/api/v1/assignments/{asg_id}",
        headers=_auth_header(teacher_token),
        json={},
    )
    assert empty_patch.status_code == 422

    null_publish_state = client.patch(
        f"/api/v1/assignments/{asg_id}",
        headers=_auth_header(teacher_token),
        json={"is_published": None},
    )
    assert null_publish_state.status_code == 422

    clear_nullable_fields = client.patch(
        f"/api/v1/assignments/{asg_id}",
        headers=_auth_header(teacher_token),
        json={"instructions": None, "max_score": None, "due_at": None},
    )
    assert clear_nullable_fields.status_code == 200
    assert clear_nullable_fields.json()["instructions"] is None
    assert clear_nullable_fields.json()["max_score"] is None
    assert clear_nullable_fields.json()["due_at"] is None

    teacher_submission_attempt = client.post(
        f"/api/v1/assignments/{asg_id}/submissions",
        headers=_auth_header(teacher_token),
        json={"content": "Müəllim şagird kimi təhvil yarada bilməz", "submit": True},
    )
    assert teacher_submission_attempt.status_code == 403

    sub_res = client.post(
        f"/api/v1/assignments/{asg_id}/submissions",
        headers=_auth_header(student_token),
        json={"content": "for i in range(5): print(i)", "submit": True},
    )
    assert sub_res.status_code == 201
    sub_id = sub_res.json()["id"]
    assert sub_res.json()["status"] == "submitted"
    first_submitted_at = sub_res.json()["submitted_at"]

    silent_edit = client.patch(
        f"/api/v1/submissions/{sub_id}",
        headers=_auth_header(student_token),
        json={"content": "Göndərilmiş cavabı səssiz dəyiş"},
    )
    assert silent_edit.status_code == 409

    empty_submission_patch = client.patch(
        f"/api/v1/submissions/{sub_id}",
        headers=_auth_header(student_token),
        json={},
    )
    assert empty_submission_patch.status_code == 422

    null_submit_patch = client.patch(
        f"/api/v1/submissions/{sub_id}",
        headers=_auth_header(student_token),
        json={"submit": None},
    )
    assert null_submit_patch.status_code == 422

    return_to_draft = client.patch(
        f"/api/v1/submissions/{sub_id}",
        headers=_auth_header(student_token),
        json={"submit": False, "content": "Yenilənmiş cavab"},
    )
    assert return_to_draft.status_code == 200
    assert return_to_draft.json()["status"] == "draft"
    assert return_to_draft.json()["submitted_at"] is None
    assert return_to_draft.json()["content"] == "Yenilənmiş cavab"

    clear_draft_content = client.patch(
        f"/api/v1/submissions/{sub_id}",
        headers=_auth_header(student_token),
        json={"content": None},
    )
    assert clear_draft_content.status_code == 200
    assert clear_draft_content.json()["content"] is None

    draft_grade_attempt = client.post(
        f"/api/v1/submissions/{sub_id}/grade",
        headers=_auth_header(teacher_token),
        json={"score": 100, "feedback": "Draft qiymətləndirmə olmaz"},
    )
    assert draft_grade_attempt.status_code == 409

    resubmit = client.patch(
        f"/api/v1/submissions/{sub_id}",
        headers=_auth_header(student_token),
        json={"content": "for i in range(5): print(i)", "submit": True},
    )
    assert resubmit.status_code == 200
    assert resubmit.json()["status"] == "submitted"
    assert resubmit.json()["submitted_at"] is not None
    assert resubmit.json()["submitted_at"] != first_submitted_at

    # 8. Şagird öz işini qiymətləndirə bilməməlidir (403)
    student_grade_attempt = client.post(
        f"/api/v1/submissions/{sub_id}/grade",
        headers=_auth_header(student_token),
        json={"score": 100, "feedback": "Özümə 100"},
    )
    assert student_grade_attempt.status_code == 403

    # 9. Müəllim işi qiymətləndirir
    grade_res = client.post(
        f"/api/v1/submissions/{sub_id}/grade",
        headers=_auth_header(teacher_token),
        json={"score": 95, "feedback": "Əla işdir"},
    )
    assert grade_res.status_code == 200
    assert grade_res.json()["score"] == 95
    assert grade_res.json()["status"] == "reviewed"
    initial_reviewed_at = grade_res.json()["reviewed_at"]

    reviewed_edit = client.patch(
        f"/api/v1/submissions/{sub_id}",
        headers=_auth_header(student_token),
        json={"content": "Qiymətləndirmədən sonra cavabı dəyişmək cəhdi"},
    )
    assert reviewed_edit.status_code == 409

    correction_without_reason = client.post(
        f"/api/v1/submissions/{sub_id}/grade",
        headers=_auth_header(teacher_token),
        json={"score": 90, "feedback": "Düzəldilmiş qiymət"},
    )
    assert correction_without_reason.status_code == 422

    correction = client.post(
        f"/api/v1/submissions/{sub_id}/grade",
        headers=_auth_header(teacher_token),
        json={
            "score": 90,
            "feedback": "Düzəldilmiş qiymət",
            "correction_reason": "Cavab açarındakı bal səhvi düzəldildi.",
        },
    )
    assert correction.status_code == 200
    assert correction.json()["score"] == 90
    assert correction.json()["status"] == "reviewed"
    assert correction.json()["reviewed_at"] != initial_reviewed_at

    with client.app.state.session_factory() as db:
        import uuid

        correction_log = db.scalar(
            select(AuditLog).where(
                AuditLog.target_id == uuid.UUID(sub_id),
                AuditLog.action == "submission.grade.correct",
            )
        )
        assert correction_log is not None
        assert correction_log.created_at is not None
        assert correction_log.details["score_before"] == 95
        assert correction_log.details["score_after"] == 90
        assert correction_log.details["correction_reason"] == (
            "Cavab açarındakı bal səhvi düzəldildi."
        )
        assert correction_log.details["is_correction"] is True
        assert correction_log.details["grade_changed_at"]

    reviewed_read = client.get(
        f"/api/v1/assignments/{asg_id}/submissions/me",
        headers=_auth_header(student_token),
    )
    assert reviewed_read.status_code == 200
    assert reviewed_read.json()["content"] == "for i in range(5): print(i)"
    assert reviewed_read.json()["score"] == 90


def test_legacy_password_is_upgraded_after_successful_login(
    client: TestClient,
) -> None:
    import hashlib

    password = "LegacyPassword123!"
    salt = "0123456789abcdef0123456789abcdef"
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        120_000,
    ).hex()

    legacy_hash = f"pbkdf2_sha256${salt}${digest}"

    with client.app.state.session_factory() as db:
        user = User(
            email="legacy-user@rahat.az",
            password_hash=legacy_hash,
            display_name="Legacy User",
            role="student",
        )
        db.add(user)
        db.commit()
        user_id = user.id

    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "legacy-user@rahat.az",
            "password": password,
        },
    )

    assert response.status_code == 200
    assert response.json()["access_token"]

    with client.app.state.session_factory() as db:
        upgraded_user = db.get(User, user_id)
        assert upgraded_user is not None
        assert upgraded_user.password_hash.startswith("$argon2id$")


def test_public_registration_cannot_create_admin(client: TestClient) -> None:
    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": "attempt-admin@rahat.az",
            "password": "Password123!",
            "display_name": "Attempt Admin",
            "role": "admin",
        },
    )

    assert response.status_code == 201
    assert response.json()["role"] == "student"


def test_admin_can_create_class_but_cannot_create_assignment_without_teacher_role(
    client: TestClient,
) -> None:
    with client.app.state.session_factory() as db:
        admin = User(
            email="platform-admin@rahat.az",
            password_hash=hash_password("AdminPassword123!"),
            display_name="Platform Admin",
            role="admin",
        )
        org = Organization(
            name="Admin Test Məktəbi",
            slug="admin-test-mekteb",
            organization_type="school",
        )
        db.add_all([admin, org])
        db.commit()
        org_id = str(org.id)

    login_response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "platform-admin@rahat.az",
            "password": "AdminPassword123!",
        },
    )
    assert login_response.status_code == 200
    admin_token = login_response.json()["access_token"]

    class_res = client.post(
        "/api/v1/classes",
        headers=_auth_header(admin_token),
        json={"organization_id": org_id, "name": "Admin sinfi"},
    )
    assert class_res.status_code == 201
    assert class_res.json()["teacher_id"] is None
    class_id = class_res.json()["id"]

    asg_res = client.post(
        f"/api/v1/classes/{class_id}/assignments",
        headers=_auth_header(admin_token),
        json={"title": "İcazəsiz tapşırıq"},
    )
    assert asg_res.status_code == 403



def test_rahat_ai_memory_patch_rejects_empty_and_null_and_supports_explicit_clear(
    client: TestClient,
) -> None:
    with client.app.state.session_factory() as db:
        learner = User(
            email="ai-memory-patch@rahat.az",
            password_hash=hash_password("MemoryPassword123!"),
            display_name="Yaddaş Sınağı",
            role="student",
            email_verified=True,
        )
        db.add(learner)
        db.commit()

    login = client.post(
        "/api/v1/auth/login",
        json={
            "email": "ai-memory-patch@rahat.az",
            "password": "MemoryPassword123!",
        },
    )
    assert login.status_code == 200
    headers = _auth_header(login.json()["access_token"])

    initial = client.get("/api/v1/ai/me/memory", headers=headers)
    assert initial.status_code == 200

    assert client.patch(
        "/api/v1/ai/me/memory", headers=headers, json={}
    ).status_code == 422
    assert client.patch(
        "/api/v1/ai/me/memory",
        headers=headers,
        json={"learner_stated_interests": None},
    ).status_code == 422
    assert client.patch(
        "/api/v1/ai/me/memory",
        headers=headers,
        json={"humor_preference": None},
    ).status_code == 422

    saved_interests = client.patch(
        "/api/v1/ai/me/memory",
        headers=headers,
        json={"learner_stated_interests": ["  Hüquq  ", "riyaziyyat"]},
    )
    assert saved_interests.status_code == 200
    assert saved_interests.json()["learner_stated_interests"] == ["Hüquq", "riyaziyyat"]

    cleared_interests = client.patch(
        "/api/v1/ai/me/memory",
        headers=headers,
        json={"learner_stated_interests": []},
    )
    assert cleared_interests.status_code == 200
    assert cleared_interests.json()["learner_stated_interests"] == []

    reset_humor = client.patch(
        "/api/v1/ai/me/memory",
        headers=headers,
        json={"humor_preference": "unknown"},
    )
    assert reset_humor.status_code == 200
    assert reset_humor.json()["humor_preference"] == "unknown"



def test_question_bank_is_org_scoped_and_unreviewed_drafts_are_not_student_accessible(
    client: TestClient,
) -> None:
    with client.app.state.session_factory() as db:
        teacher = User(
            email="question-author@rahat.az",
            password_hash=hash_password("Password123!"),
            display_name="Sual müəllifi",
            role="teacher",
        )
        student = User(
            email="question-student@rahat.az",
            password_hash=hash_password("Password123!"),
            display_name="Şagird",
            role="student",
        )
        other_teacher = User(
            email="question-other@rahat.az",
            password_hash=hash_password("Password123!"),
            display_name="Digər müəllim",
            role="teacher",
        )
        deputy = User(
            email="question-deputy@rahat.az",
            password_hash=hash_password("Password123!"),
            display_name="Müavin",
            role="teacher",
        )
        org_a = Organization(
            name="Sual bankı məktəbi A",
            slug="question-bank-school-a",
            organization_type="school",
        )
        org_b = Organization(
            name="Sual bankı məktəbi B",
            slug="question-bank-school-b",
            organization_type="school",
        )
        db.add_all([teacher, student, other_teacher, deputy, org_a, org_b])
        db.flush()
        db.add_all(
            [
                OrganizationMembership(
                    organization_id=org_a.id,
                    user_id=teacher.id,
                    role="teacher",
                    is_active=True,
                ),
                OrganizationMembership(
                    organization_id=org_a.id,
                    user_id=student.id,
                    role="student",
                    is_active=True,
                ),
                OrganizationMembership(
                    organization_id=org_b.id,
                    user_id=other_teacher.id,
                    role="teacher",
                    is_active=True,
                ),
                OrganizationMembership(
                    organization_id=org_a.id,
                    user_id=deputy.id,
                    role="deputy",
                    is_active=True,
                ),
            ]
        )
        org_a_id = str(org_a.id)
        db.commit()

    teacher_token = client.post(
        "/api/v1/auth/login",
        json={"email": "question-author@rahat.az", "password": "Password123!"},
    ).json()["access_token"]
    student_token = client.post(
        "/api/v1/auth/login",
        json={"email": "question-student@rahat.az", "password": "Password123!"},
    ).json()["access_token"]
    other_teacher_token = client.post(
        "/api/v1/auth/login",
        json={"email": "question-other@rahat.az", "password": "Password123!"},
    ).json()["access_token"]
    deputy_token = client.post(
        "/api/v1/auth/login",
        json={"email": "question-deputy@rahat.az", "password": "Password123!"},
    ).json()["access_token"]

    payload = {
        "organization_id": org_a_id,
        "grade_level": 5,
        "topic_code": "ordinary-fractions",
        "learning_outcome_code": "5-1.3.1",
        "question_type": "multiple_choice",
        "prompt": "2 + 3 neçə edir?",
        "options": [
            {"id": "A", "text": "4"},
            {"id": "B", "text": "5"},
        ],
        "answer_key": {"option_id": "B"},
    }
    created = client.post(
        "/api/v1/question-bank/items",
        headers=_auth_header(teacher_token),
        json=payload,
    )
    assert created.status_code == 201
    item = created.json()
    assert item["subject_code"] == "az-math"
    assert item["grade_level"] == 5
    assert item["review_status"] == "draft"
    assert item["rights_status"] == "review_required"
    assert item["answer_key"] == {"option_id": "B"}
    assert item["learning_outcome_code"] == "5-1.3.1"

    listed = client.get(
        f"/api/v1/question-bank/items?organization_id={org_a_id}",
        headers=_auth_header(teacher_token),
    )
    assert listed.status_code == 200
    assert len(listed.json()) == 1
    assert listed.json()[0]["id"] == item["id"]

    student_list = client.get(
        f"/api/v1/question-bank/items?organization_id={org_a_id}",
        headers=_auth_header(student_token),
    )
    assert student_list.status_code == 403
    student_create = client.post(
        "/api/v1/question-bank/items",
        headers=_auth_header(student_token),
        json=payload,
    )
    assert student_create.status_code == 403

    cross_org_list = client.get(
        f"/api/v1/question-bank/items?organization_id={org_a_id}",
        headers=_auth_header(other_teacher_token),
    )
    assert cross_org_list.status_code == 403

    deputy_create = client.post(
        "/api/v1/question-bank/items",
        headers=_auth_header(deputy_token),
        json=payload,
    )
    assert deputy_create.status_code == 403

    invalid_answer_key = {
        **payload,
        "answer_key": {"option_id": "C"},
    }
    invalid = client.post(
        "/api/v1/question-bank/items",
        headers=_auth_header(teacher_token),
        json=invalid_answer_key,
    )
    assert invalid.status_code == 422



def test_student_can_join_class_by_code_with_org_membership_and_rate_limit(
    client: TestClient,
) -> None:
    with client.app.state.session_factory() as db:
        teacher = User(
            email="join-teacher@rahat.az",
            password_hash=hash_password("Password123!"),
            display_name="Müəllim",
            role="teacher",
            email_verified=True,
        )
        student = User(
            email="join-student@rahat.az",
            password_hash=hash_password("Password123!"),
            display_name="Şagird",
            role="student",
            email_verified=True,
        )
        org = Organization(
            name="Qoşulma kodu məktəbi",
            slug="join-code-school",
            organization_type="school",
        )
        db.add_all([teacher, student, org])
        db.flush()
        db.add(
            OrganizationMembership(
                organization_id=org.id,
                user_id=teacher.id,
                role="teacher",
                is_active=True,
            )
        )
        org_id = str(org.id)
        student_id = student.id
        db.commit()

    teacher_token = client.post(
        "/api/v1/auth/login",
        json={"email": "join-teacher@rahat.az", "password": "Password123!"},
    ).json()["access_token"]
    student_token = client.post(
        "/api/v1/auth/login",
        json={"email": "join-student@rahat.az", "password": "Password123!"},
    ).json()["access_token"]

    created_class = client.post(
        "/api/v1/classes",
        headers=_auth_header(teacher_token),
        json={
            "organization_id": org_id,
            "name": "Riyaziyyat 5A",
        },
    )
    assert created_class.status_code == 201
    class_data = created_class.json()
    assert class_data["grade_level"] is None

    grade_update = client.patch(
        f"/api/v1/classes/{class_data['id']}",
        headers=_auth_header(teacher_token),
        json={"grade_level": 5},
    )
    assert grade_update.status_code == 200
    class_data = grade_update.json()
    assert class_data["grade_level"] == 5
    join_code = class_data["join_code"]
    assert len(join_code) == 16

    joined = client.post(
        "/api/v1/classes/join",
        headers=_auth_header(student_token),
        json={"join_code": join_code.lower()},
    )
    assert joined.status_code == 200
    assert joined.json()["id"] == class_data["id"]
    assert joined.json()["join_code"] is None
    assert joined.json()["grade_level"] == 5

    student_grade_update = client.patch(
        f"/api/v1/classes/{class_data['id']}",
        headers=_auth_header(student_token),
        json={"grade_level": 6},
    )
    assert student_grade_update.status_code == 403

    student_classes = client.get(
        "/api/v1/classes",
        headers=_auth_header(student_token),
    )
    assert student_classes.status_code == 200
    joined_class = next(item for item in student_classes.json() if item["id"] == class_data["id"])
    assert joined_class["join_code"] is None
    assert joined_class["grade_level"] == 5

    student_class_detail = client.get(
        f"/api/v1/classes/{class_data['id']}",
        headers=_auth_header(student_token),
    )
    assert student_class_detail.status_code == 200
    assert student_class_detail.json()["join_code"] is None
    assert student_class_detail.json()["grade_level"] == 5

    teacher_classes = client.get(
        "/api/v1/classes",
        headers=_auth_header(teacher_token),
    )
    assert teacher_classes.status_code == 200
    teacher_class = next(item for item in teacher_classes.json() if item["id"] == class_data["id"])
    assert teacher_class["join_code"] == join_code

    with client.app.state.session_factory() as db:
        student_membership = db.scalar(
            select(OrganizationMembership).where(
                OrganizationMembership.organization_id == uuid.UUID(org_id),
                OrganizationMembership.user_id == student_id,
                OrganizationMembership.role == "student",
                OrganizationMembership.is_active.is_(True),
            )
        )
        assert student_membership is not None
        class_member = db.scalar(
            select(ClassMember).where(
                ClassMember.class_id == uuid.UUID(class_data["id"]),
                ClassMember.user_id == student_membership.user_id,
            )
        )
        assert class_member is not None
        assert class_member.role == "student"

    duplicate = client.post(
        "/api/v1/classes/join",
        headers=_auth_header(student_token),
        json={"join_code": join_code},
    )
    assert duplicate.status_code == 409

    teacher_join = client.post(
        "/api/v1/classes/join",
        headers=_auth_header(teacher_token),
        json={"join_code": join_code},
    )
    assert teacher_join.status_code == 403

    unknown = client.post(
        "/api/v1/classes/join",
        headers=_auth_header(student_token),
        json={"join_code": "UNKNOWN1"},
    )
    assert unknown.status_code == 404

    for _ in range(7):
        repeated_unknown = client.post(
            "/api/v1/classes/join",
            headers=_auth_header(student_token),
            json={"join_code": "UNKNOWN1"},
        )
        assert repeated_unknown.status_code == 404

    rate_limited = client.post(
        "/api/v1/classes/join",
        headers=_auth_header(student_token),
        json={"join_code": "UNKNOWN1"},
    )
    assert rate_limited.status_code == 429



def test_cross_school_class_and_submission_access_is_denied_without_side_effects(
    client: TestClient,
) -> None:
    """A school-B identity must not read or mutate school-A classwork."""
    password = "CrossSchoolPassword123!"
    with client.app.state.session_factory() as db:
        org_a = Organization(
            name="Tenant A School",
            slug="tenant-a-school",
            organization_type="school",
        )
        org_b = Organization(
            name="Tenant B School",
            slug="tenant-b-school",
            organization_type="school",
        )
        teacher_a = User(
            email="tenant-a-teacher@rahat.az",
            password_hash=hash_password(password),
            display_name="Tenant A Teacher",
            role="teacher",
        )
        student_a = User(
            email="tenant-a-student@rahat.az",
            password_hash=hash_password(password),
            display_name="Tenant A Student",
            role="student",
        )
        student_a_outside_class = User(
            email="tenant-a-outside-class@rahat.az",
            password_hash=hash_password(password),
            display_name="Tenant A Outside Class Student",
            role="student",
        )
        student_a_second = User(
            email="tenant-a-second-student@rahat.az",
            password_hash=hash_password(password),
            display_name="Tenant A Second Student",
            role="student",
        )
        teacher_a_outside_class = User(
            email="tenant-a-outside-class-teacher@rahat.az",
            password_hash=hash_password(password),
            display_name="Tenant A Outside Class Teacher",
            role="teacher",
        )
        teacher_b = User(
            email="tenant-b-teacher@rahat.az",
            password_hash=hash_password(password),
            display_name="Tenant B Teacher",
            role="teacher",
        )
        student_b = User(
            email="tenant-b-student@rahat.az",
            password_hash=hash_password(password),
            display_name="Tenant B Student",
            role="student",
        )
        director_b = User(
            email="tenant-b-director@rahat.az",
            password_hash=hash_password(password),
            display_name="Tenant B Director",
            role="teacher",
        )
        deputy_b = User(
            email="tenant-b-deputy@rahat.az",
            password_hash=hash_password(password),
            display_name="Tenant B Deputy",
            role="teacher",
        )
        db.add_all(
            [
                org_a, org_b, teacher_a, student_a, student_a_second,
                student_a_outside_class, teacher_a_outside_class, teacher_b,
                student_b, director_b, deputy_b,
            ]
        )
        db.flush()

        db.add_all(
            [
                OrganizationMembership(
                    organization_id=org_a.id, user_id=teacher_a.id, role="teacher"
                ),
                OrganizationMembership(
                    organization_id=org_a.id, user_id=student_a.id, role="student"
                ),
                OrganizationMembership(
                    organization_id=org_a.id, user_id=student_a_second.id, role="student"
                ),
                OrganizationMembership(
                    organization_id=org_a.id, user_id=student_a_outside_class.id, role="student"
                ),
                OrganizationMembership(
                    organization_id=org_a.id, user_id=teacher_a_outside_class.id, role="teacher"
                ),
                OrganizationMembership(
                    organization_id=org_b.id, user_id=teacher_b.id, role="teacher"
                ),
                OrganizationMembership(
                    organization_id=org_b.id, user_id=student_b.id, role="student"
                ),
                OrganizationMembership(
                    organization_id=org_b.id, user_id=director_b.id, role="director"
                ),
                OrganizationMembership(
                    organization_id=org_b.id, user_id=deputy_b.id, role="deputy"
                ),
            ]
        )

        classroom_a = Classroom(
            organization_id=org_a.id,
            created_by=teacher_a.id,
            teacher_id=teacher_a.id,
            name="Tenant A Class",
            grade_level=5,
            join_code="TENANTA001",
        )
        db.add(classroom_a)
        db.flush()
        db.add_all(
            [
                ClassMember(class_id=classroom_a.id, user_id=teacher_a.id, role="teacher"),
                ClassMember(class_id=classroom_a.id, user_id=student_a.id, role="student"),
                ClassMember(class_id=classroom_a.id, user_id=student_a_second.id, role="student"),
            ]
        )
        assignment_a = Assignment(
            class_id=classroom_a.id,
            created_by=teacher_a.id,
            title="Tenant A Assignment",
            instructions="Private school-A task",
            max_score=100,
            is_published=True,
        )
        db.add(assignment_a)
        db.flush()
        submission_a = Submission(
            assignment_id=assignment_a.id,
            student_id=student_a.id,
            content="Private school-A student answer",
            status="submitted",
        )
        db.add(submission_a)
        db.commit()

        class_id = str(classroom_a.id)
        assignment_id = str(assignment_a.id)
        submission_id = str(submission_a.id)
        org_a_id = str(org_a.id)
        org_b_id = str(org_b.id)
        submission_uuid = submission_a.id

    def token_for(email: str) -> str:
        response = client.post(
            "/api/v1/auth/login",
            json={"email": email, "password": password},
        )
        assert response.status_code == 200
        return response.json()["access_token"]

    tokens = {
        "teacher_b": token_for("tenant-b-teacher@rahat.az"),
        "student_b": token_for("tenant-b-student@rahat.az"),
        "director_b": token_for("tenant-b-director@rahat.az"),
        "deputy_b": token_for("tenant-b-deputy@rahat.az"),
        "teacher_a": token_for("tenant-a-teacher@rahat.az"),
        "student_a": token_for("tenant-a-student@rahat.az"),
        "student_a_second": token_for("tenant-a-second-student@rahat.az"),
        "student_a_outside_class": token_for("tenant-a-outside-class@rahat.az"),
        "teacher_a_outside_class": token_for("tenant-a-outside-class-teacher@rahat.az"),
    }

    # Each school-B role is denied access to school-A class data.
    for role in ("teacher_b", "student_b", "director_b", "deputy_b"):
        response = client.get(
            f"/api/v1/classes/{class_id}",
            headers=_auth_header(tokens[role]),
        )
        assert response.status_code == 403, role
        assert "Tenant A" not in response.text
        assert "Private school-A" not in response.text

    # A school-B teacher or leader cannot change the school-A class.
    for role in ("teacher_b", "director_b", "deputy_b"):
        response = client.patch(
            f"/api/v1/classes/{class_id}",
            headers=_auth_header(tokens[role]),
            json={"grade_level": 6},
        )
        assert response.status_code == 403, role

    # School-B staff cannot enumerate or grade school-A student submissions.
    for role in ("teacher_b", "director_b", "deputy_b"):
        response = client.get(
            f"/api/v1/assignments/{assignment_id}/submissions",
            headers=_auth_header(tokens[role]),
        )
        assert response.status_code == 403, role
        grade_response = client.post(
            f"/api/v1/submissions/{submission_id}/grade",
            headers=_auth_header(tokens[role]),
            json={"score": 100, "feedback": "Unauthorized cross-school grade"},
        )
        assert grade_response.status_code == 403, role

    # A school-B student cannot read another school's assignment submission.
    outsider_submission = client.get(
        f"/api/v1/assignments/{assignment_id}/submissions/me",
        headers=_auth_header(tokens["student_b"]),
    )
    assert outsider_submission.status_code == 403

    # Profile payloads cannot promote a teacher to admin.
    profile_update = client.patch(
        "/api/v1/users/me",
        headers=_auth_header(tokens["teacher_b"]),
        json={"display_name": "Tenant B Teacher Updated", "role": "admin"},
    )
    assert profile_update.status_code == 200
    assert profile_update.json()["role"] == "teacher"
    with client.app.state.session_factory() as db:
        persisted_teacher = db.scalar(
            select(User).where(User.email == "tenant-b-teacher@rahat.az")
        )
        assert persisted_teacher is not None
        persisted_membership = db.scalar(
            select(OrganizationMembership).where(
                OrganizationMembership.user_id == persisted_teacher.id,
                OrganizationMembership.organization_id == uuid.UUID(org_b_id),
                OrganizationMembership.ended_at.is_(None),
            )
        )
        assert persisted_teacher.role == "teacher"
        assert persisted_membership is not None
        assert persisted_membership.role == "teacher"

    # School-B directory search must not reveal a school-A student.
    lookup = client.get(
        "/api/v1/users/lookup",
        params={
            "q": "Tenant A Student",
            "organization_id": org_b_id,
            "role": "student",
        },
        headers=_auth_header(tokens["director_b"]),
    )
    assert lookup.status_code == 200
    assert lookup.json() == []

    # Positive control: the same search must find a member of school B.
    own_school_lookup = client.get(
        "/api/v1/users/lookup",
        params={
            "q": "Tenant B Student",
            "organization_id": org_b_id,
            "role": "student",
        },
        headers=_auth_header(tokens["director_b"]),
    )
    assert own_school_lookup.status_code == 200
    assert [item["email"] for item in own_school_lookup.json()] == [
        "tenant-b-student@rahat.az"
    ]

    # Supplying another tenant's organization ID must not bypass the caller's scope.
    forged_tenant_lookup = client.get(
        "/api/v1/users/lookup",
        params={
            "q": "Tenant A Student",
            "organization_id": org_a_id,
            "role": "student",
        },
        headers=_auth_header(tokens["director_b"]),
    )
    assert forged_tenant_lookup.status_code == 403
    assert "Tenant A Student" not in forged_tenant_lookup.text

    # A second student in the same class can read only their own submission,
    # never the class-wide submissions list or another student's answer.
    second_student_submission = client.post(
        f"/api/v1/assignments/{assignment_id}/submissions",
        headers=_auth_header(tokens["student_a_second"]),
        json={"content": "Second student's private answer", "submit": True},
    )
    assert second_student_submission.status_code == 201
    second_student_own_read = client.get(
        f"/api/v1/assignments/{assignment_id}/submissions/me",
        headers=_auth_header(tokens["student_a_second"]),
    )
    assert second_student_own_read.status_code == 200
    assert second_student_own_read.json()["id"] == second_student_submission.json()["id"]
    assert second_student_own_read.json()["content"] == "Second student's private answer"
    class_submissions_as_student = client.get(
        f"/api/v1/assignments/{assignment_id}/submissions",
        headers=_auth_header(tokens["student_a_second"]),
    )
    assert class_submissions_as_student.status_code == 403
    assert "Private school-A student answer" not in class_submissions_as_student.text
    assert "Second student's private answer" not in class_submissions_as_student.text

    # Same-school users without class membership/assignment must not inherit access.
    for email_key in ("student_a_outside_class", "teacher_a_outside_class"):
        response = client.get(
            f"/api/v1/classes/{class_id}",
            headers=_auth_header(tokens[email_key]),
        )
        assert response.status_code == 403, email_key

    outside_teacher_submissions = client.get(
        f"/api/v1/assignments/{assignment_id}/submissions",
        headers=_auth_header(tokens["teacher_a_outside_class"]),
    )
    assert outside_teacher_submissions.status_code == 403

    # Being a teacher in the same school is not enough to mutate another teacher's class.
    outside_teacher_class_patch = client.patch(
        f"/api/v1/classes/{class_id}",
        headers=_auth_header(tokens["teacher_a_outside_class"]),
        json={"grade_level": 7},
    )
    assert outside_teacher_class_patch.status_code == 403

    outside_teacher_grade = client.post(
        f"/api/v1/submissions/{submission_id}/grade",
        headers=_auth_header(tokens["teacher_a_outside_class"]),
        json={"score": 100, "feedback": "Teacher outside this class"},
    )
    assert outside_teacher_grade.status_code == 403

    outside_student_submission = client.get(
        f"/api/v1/assignments/{assignment_id}/submissions/me",
        headers=_auth_header(tokens["student_a_outside_class"]),
    )
    assert outside_student_submission.status_code == 403

    # Confirm unauthorized attempts did not mutate classwork or grades.
    with client.app.state.session_factory() as db:
        current_class = db.get(Classroom, uuid.UUID(class_id))
        current_submission = db.get(Submission, submission_uuid)
        assert current_class is not None
        assert current_class.grade_level == 5
        assert current_submission is not None
        assert current_submission.score is None
        assert current_submission.status == "submitted"

    # Legitimate school-A users retain their own access.
    own_class = client.get(
        f"/api/v1/classes/{class_id}",
        headers=_auth_header(tokens["teacher_a"]),
    )
    assert own_class.status_code == 200
    own_submission = client.get(
        f"/api/v1/assignments/{assignment_id}/submissions/me",
        headers=_auth_header(tokens["student_a"]),
    )
    assert own_submission.status_code == 200
    assert own_submission.json()["id"] == submission_id



def _create_verified_account(db, *, email: str, role: str, password: str = "Password123!"):
    user = User(
        email=email,
        password_hash=hash_password(password),
        display_name=email.split("@", 1)[0],
        role=role,
        email_verified=True,
    )
    db.add(user)
    db.flush()
    return user


def _login_token(client: TestClient, email: str) -> str:
    response = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "Password123!"},
    )
    assert response.status_code == 200, response.text
    token = response.json().get("access_token")
    assert token
    return token


def test_teacher_review_resolve_is_http_authenticated_org_scoped_and_non_mutating_on_denial(
    client: TestClient,
) -> None:
    """Exercise the real login/JWT/HTTP route and prove denied attempts preserve the case."""
    hmac_key = client.app.state.settings.jwt_secret_key
    with client.app.state.session_factory() as db:
        owner_teacher = _create_verified_account(
            db, email="http-review-owner-teacher@rahat.test", role="teacher"
        )
        outsider_teacher = _create_verified_account(
            db, email="http-review-outsider-teacher@rahat.test", role="teacher"
        )
        learner = _create_verified_account(
            db, email="http-review-learner@rahat.test", role="student"
        )
        owner_school = Organization(
            name="HTTP Review Owner School",
            slug=f"http-review-owner-{uuid.uuid4().hex[:8]}",
            organization_type="school",
        )
        outsider_school = Organization(
            name="HTTP Review Outsider School",
            slug=f"http-review-outsider-{uuid.uuid4().hex[:8]}",
            organization_type="school",
        )
        db.add_all([owner_school, outsider_school])
        db.flush()
        db.add_all(
            [
                OrganizationMembership(
                    organization_id=owner_school.id,
                    user_id=owner_teacher.id,
                    role="teacher",
                    is_active=True,
                ),
                OrganizationMembership(
                    organization_id=owner_school.id,
                    user_id=learner.id,
                    role="student",
                    is_active=True,
                ),
                OrganizationMembership(
                    organization_id=outsider_school.id,
                    user_id=outsider_teacher.id,
                    role="teacher",
                    is_active=True,
                ),
            ]
        )
        request_id = uuid.uuid4()
        question = "3 × 4 neçədir?"
        answer = "11"
        context_messages = [{"role": "assistant", "content": "3 × 4 neçədir?"}]
        quality = RahatAIQualityRecord(
            id=request_id,
            learner_id=learner.id,
            topic_id="vurma",
            question_hmac=content_hmac(hmac_key, question),
            answer_hmac=content_hmac(hmac_key, answer),
            context_hmac=content_hmac(
                hmac_key, serialize_context_messages(context_messages)
            ),
            score=0,
            event_codes=["route_fallback"],
            safety_violation=False,
        )
        db.add(quality)
        db.flush()
        now = datetime.now(timezone.utc)
        review_case = RahatAIReviewCase(
            request_id=request_id,
            learner_id=learner.id,
            organization_id=owner_school.id,
            topic_id="vurma",
            question_text=question,
            answer_text=answer,
            context_messages=context_messages,
            consent_at=now,
            rating="incorrect",
            status="pending",
            review_outcome=None,
            reviewed_by=None,
            resolution_note=None,
            expires_at=now + timedelta(days=7),
        )
        db.add(review_case)
        db.commit()
        case_id = str(review_case.id)
        owner_school_id = str(owner_school.id)
        outsider_school_id = str(outsider_school.id)
        owner_teacher_id = str(owner_teacher.id)

    outsider_token = _login_token(client, "http-review-outsider-teacher@rahat.test")
    owner_token = _login_token(client, "http-review-owner-teacher@rahat.test")
    payload = {
        "outcome": "refuted",
        "resolution_note": "Düzgün cavab 12-dir.",
    }

    # Case-in aid olduğu məktəbin ID-si ilə kənar müəllim: üzvlük yoxlaması 403 verməlidir.
    denied_owner_org = client.post(
        f"/api/v1/ai/review-queue/{case_id}/resolve",
        params={"organization_id": owner_school_id},
        headers=_auth_header(outsider_token),
        json=payload,
    )
    assert denied_owner_org.status_code == 403, denied_owner_org.text
    assert denied_owner_org.json()["detail"] == (
        "Bu təşkilatda kifayət qədər səlahiyyətiniz yoxdur"
    )

    # Kənar müəllimin öz məktəb ID-si + başqa məktəbin case_id-si: resurs sərhədi 404 verməlidir.
    denied_foreign_case = client.post(
        f"/api/v1/ai/review-queue/{case_id}/resolve",
        params={"organization_id": outsider_school_id},
        headers=_auth_header(outsider_token),
        json=payload,
    )
    assert denied_foreign_case.status_code == 404, denied_foreign_case.text
    assert denied_foreign_case.json()["detail"] == "Müəllim yoxlaması tapılmadı"

    with client.app.state.session_factory() as db:
        unchanged = db.get(RahatAIReviewCase, uuid.UUID(case_id))
        assert unchanged is not None
        assert unchanged.status == "pending"
        assert unchanged.reviewed_by is None
        assert unchanged.review_outcome is None
        assert unchanged.resolution_note is None

    # Müsbət nəzarət: sahib məktəbin müəllimi eyni case-i uğurla resolve edə bilir.
    resolved = client.post(
        f"/api/v1/ai/review-queue/{case_id}/resolve",
        params={"organization_id": owner_school_id},
        headers=_auth_header(owner_token),
        json=payload,
    )
    assert resolved.status_code == 200, resolved.text
    assert resolved.json()["status"] == "reviewed"
    assert resolved.json()["reviewed_by"] == owner_teacher_id
    assert resolved.json()["review_outcome"] == "refuted"
    assert resolved.json()["resolution_note"] == payload["resolution_note"]

    with client.app.state.session_factory() as db:
        persisted = db.get(RahatAIReviewCase, uuid.UUID(case_id))
        assert persisted is not None
        assert persisted.status == "reviewed"
        assert str(persisted.reviewed_by) == owner_teacher_id
        assert persisted.review_outcome == "refuted"
        assert persisted.resolution_note == payload["resolution_note"]


def test_chat_session_delete_is_http_owner_scoped_and_preserves_messages_on_denial(
    client: TestClient,
) -> None:
    owner_email = "http-session-owner@rahat.test"
    other_email = "http-session-outsider@rahat.test"
    with client.app.state.session_factory() as db:
        owner = _create_verified_account(db, email=owner_email, role="student")
        _create_verified_account(db, email=other_email, role="student")
        db.commit()
        owner_id = owner.id

    owner_token = _login_token(client, owner_email)
    other_token = _login_token(client, other_email)

    created = client.post(
        "/api/v1/ai/chat/sessions",
        headers=_auth_header(owner_token),
        json={"topic_id": "kəsrlər", "confirm_persistent_storage": True},
    )
    assert created.status_code == 201, created.text
    session_id = created.json()["session_id"]

    expected_messages = [
        {"role": "user", "content": "3/4 nə deməkdir?"},
        {"role": "assistant", "content": "Bütövün dörd bərabər hissəsindən üçü."},
    ]
    with client.app.state.session_factory() as db:
        session = db.get(RahatAIChatSession, uuid.UUID(session_id))
        assert session is not None
        assert session.learner_id == owner_id
        session.messages = expected_messages
        db.commit()

    denied_delete = client.delete(
        f"/api/v1/ai/chat/sessions/{session_id}",
        headers=_auth_header(other_token),
    )
    assert denied_delete.status_code == 404, denied_delete.text
    assert denied_delete.json()["detail"] == "Söhbət sessiyası tapılmadı"

    with client.app.state.session_factory() as db:
        preserved = db.get(RahatAIChatSession, uuid.UUID(session_id))
        assert preserved is not None
        assert preserved.learner_id == owner_id
        assert preserved.messages == expected_messages

    # Müsbət nəzarət: sahib sessiyanı HTTP GET ilə oxuya, sonra HTTP DELETE ilə silə bilir.
    owner_read = client.get(
        f"/api/v1/ai/chat/sessions/{session_id}",
        headers=_auth_header(owner_token),
    )
    assert owner_read.status_code == 200, owner_read.text
    assert owner_read.json()["messages"] == expected_messages

    owner_delete = client.delete(
        f"/api/v1/ai/chat/sessions/{session_id}",
        headers=_auth_header(owner_token),
    )
    assert owner_delete.status_code == 204, owner_delete.text
    with client.app.state.session_factory() as db:
        assert db.get(RahatAIChatSession, uuid.UUID(session_id)) is None


def test_ai_learner_signals_http_authentication_and_current_user_ownership(
    client: TestClient,
) -> None:
    student_email = f"signals-student-{uuid.uuid4().hex[:8]}@rahat.test"
    teacher_email = f"signals-teacher-{uuid.uuid4().hex[:8]}@rahat.test"
    with client.app.state.session_factory() as db:
        student = _create_verified_account(db, email=student_email, role="student")
        teacher = _create_verified_account(db, email=teacher_email, role="teacher")
        db.commit()
        student_id = student.id

    student_token = _login_token(client, student_email)
    teacher_token = _login_token(client, teacher_email)
    payload = {
        "topic_id": "  kəsrlər  ",
        "signal": "requested_simpler_example",
    }

    accepted = client.post(
        "/api/v1/ai/me/signals",
        headers=_auth_header(student_token),
        json=payload,
    )
    assert accepted.status_code == 200, accepted.text
    assert accepted.json() == {
        "recorded": True,
        "signal": "requested_simpler_example",
        "mastery_changed": False,
    }

    denied = client.post(
        "/api/v1/ai/me/signals",
        headers=_auth_header(teacher_token),
        json=payload,
    )
    assert denied.status_code == 403, denied.text
    assert denied.json()["detail"] == "Rahat AI şagird hesabı üçün aktivdir"

    unauthenticated = client.post("/api/v1/ai/me/signals", json=payload)
    assert unauthenticated.status_code == 401, unauthenticated.text

    with client.app.state.session_factory() as db:
        events = list(
            db.scalars(
                select(RahatAILearningEvent).where(
                    RahatAILearningEvent.learner_id == student_id
                )
            ).all()
        )
        assert len(events) == 1
        assert events[0].learner_id == student_id
        assert events[0].topic_id == "kəsrlər"
        assert events[0].event_type == "requested_simpler_example"
        assert events[0].source == "learner_action"


def test_ai_opportunities_http_route_is_platform_admin_only(client: TestClient) -> None:
    admin_email = f"opportunities-admin-{uuid.uuid4().hex[:8]}@rahat.test"
    teacher_email = f"opportunities-teacher-{uuid.uuid4().hex[:8]}@rahat.test"
    student_email = f"opportunities-student-{uuid.uuid4().hex[:8]}@rahat.test"
    with client.app.state.session_factory() as db:
        _create_verified_account(db, email=admin_email, role="admin")
        _create_verified_account(db, email=teacher_email, role="teacher")
        _create_verified_account(db, email=student_email, role="student")
        db.commit()

    admin_token = _login_token(client, admin_email)
    teacher_token = _login_token(client, teacher_email)
    student_token = _login_token(client, student_email)

    allowed = client.get(
        "/api/v1/ai/opportunities",
        headers=_auth_header(admin_token),
    )
    assert allowed.status_code == 200, allowed.text
    assert isinstance(allowed.json()["items"], list)
    assert allowed.json()["count"] == len(allowed.json()["items"])

    for token in (teacher_token, student_token):
        denied = client.get(
            "/api/v1/ai/opportunities",
            headers=_auth_header(token),
        )
        assert denied.status_code == 403, denied.text
        assert denied.json()["detail"] == "Bu əməliyyat yalnız adminlər üçündür"

    unauthenticated = client.get("/api/v1/ai/opportunities")
    assert unauthenticated.status_code == 401, unauthenticated.text


def test_assignment_get_and_delete_http_tenant_and_class_teacher_boundaries(
    client: TestClient,
) -> None:
    suffix = uuid.uuid4().hex[:8]
    owner_email = f"assignment-owner-{suffix}@rahat.test"
    outsider_email = f"assignment-outsider-{suffix}@rahat.test"
    student_email = f"assignment-student-{suffix}@rahat.test"
    with client.app.state.session_factory() as db:
        owner = _create_verified_account(db, email=owner_email, role="teacher")
        outsider = _create_verified_account(db, email=outsider_email, role="teacher")
        same_school_non_class_teacher = _create_verified_account(
            db, email=f"assignment-peer-{suffix}@rahat.test", role="teacher"
        )
        student = _create_verified_account(db, email=student_email, role="student")
        same_school_non_class_student = _create_verified_account(
            db, email=f"assignment-nonmember-student-{suffix}@rahat.test",
            role="student",
        )
        owner_org = Organization(
            name=f"Assignment Owner School {suffix}",
            slug=f"assignment-owner-{suffix}",
            organization_type="school",
        )
        outsider_org = Organization(
            name=f"Assignment Outsider School {suffix}",
            slug=f"assignment-outsider-{suffix}",
            organization_type="school",
        )
        db.add_all([owner_org, outsider_org])
        db.flush()
        db.add_all(
            [
                OrganizationMembership(
                    organization_id=owner_org.id,
                    user_id=owner.id,
                    role="teacher",
                    is_active=True,
                ),
                OrganizationMembership(
                    organization_id=owner_org.id,
                    user_id=student.id,
                    role="student",
                    is_active=True,
                ),
                OrganizationMembership(
                    organization_id=owner_org.id,
                    user_id=same_school_non_class_teacher.id,
                    role="teacher",
                    is_active=True,
                ),
                OrganizationMembership(
                    organization_id=owner_org.id,
                    user_id=same_school_non_class_student.id,
                    role="student",
                    is_active=True,
                ),
                OrganizationMembership(
                    organization_id=outsider_org.id,
                    user_id=outsider.id,
                    role="teacher",
                    is_active=True,
                ),
            ]
        )
        db.commit()
        owner_org_id = str(owner_org.id)
        student_id = str(student.id)

    owner_token = _login_token(client, owner_email)
    outsider_token = _login_token(client, outsider_email)
    same_school_non_class_teacher_token = _login_token(
        client, f"assignment-peer-{suffix}@rahat.test"
    )
    student_token = _login_token(client, student_email)
    same_school_non_class_student_token = _login_token(
        client, f"assignment-nonmember-student-{suffix}@rahat.test"
    )

    created_class = client.post(
        "/api/v1/classes",
        headers=_auth_header(owner_token),
        json={
            "organization_id": owner_org_id,
            "name": f"HTTP Assignment Class {suffix}",
            "grade_level": 5,
        },
    )
    assert created_class.status_code == 201, created_class.text
    class_id = created_class.json()["id"]

    added_student = client.post(
        f"/api/v1/classes/{class_id}/members",
        headers=_auth_header(owner_token),
        json={"user_id": student_id, "role": "student"},
    )
    assert added_student.status_code == 201, added_student.text

    created_assignment = client.post(
        f"/api/v1/classes/{class_id}/assignments",
        headers=_auth_header(owner_token),
        json={
            "title": f"HTTP assignment {suffix}",
            "instructions": "Yoxlama tapşırığı",
            "max_score": 10,
            "is_published": False,
        },
    )
    assert created_assignment.status_code == 201, created_assignment.text
    assignment_id = created_assignment.json()["id"]

    owner_draft_read = client.get(
        f"/api/v1/assignments/{assignment_id}",
        headers=_auth_header(owner_token),
    )
    assert owner_draft_read.status_code == 200, owner_draft_read.text

    student_draft_read = client.get(
        f"/api/v1/assignments/{assignment_id}",
        headers=_auth_header(student_token),
    )
    assert student_draft_read.status_code == 404, student_draft_read.text
    assert student_draft_read.json()["detail"] == "Tapşırıq tapılmadı"

    outsider_read = client.get(
        f"/api/v1/assignments/{assignment_id}",
        headers=_auth_header(outsider_token),
    )
    assert outsider_read.status_code == 403, outsider_read.text
    assert outsider_read.json()["detail"] == "Bu sinfin təşkilatına giriş icazəniz yoxdur"

    # Eyni məktəbin müəllimi olsa da, bu sinfə təyin edilməyən müəllim oxuya bilməz.
    same_school_teacher_read = client.get(
        f"/api/v1/assignments/{assignment_id}",
        headers=_auth_header(same_school_non_class_teacher_token),
    )
    assert same_school_teacher_read.status_code == 403, same_school_teacher_read.text
    assert same_school_teacher_read.json()["detail"] == "Bu sinfə giriş icazəniz yoxdur"

    published = client.patch(
        f"/api/v1/assignments/{assignment_id}",
        headers=_auth_header(owner_token),
        json={"is_published": True},
    )
    assert published.status_code == 200, published.text
    student_published_read = client.get(
        f"/api/v1/assignments/{assignment_id}",
        headers=_auth_header(student_token),
    )
    assert student_published_read.status_code == 200, student_published_read.text
    assert student_published_read.json()["is_published"] is True

    # Eyni məktəbin üzvü olan, lakin sinfə daxil edilməyən şagird də oxuya bilməz.
    non_class_student_read = client.get(
        f"/api/v1/assignments/{assignment_id}",
        headers=_auth_header(same_school_non_class_student_token),
    )
    assert non_class_student_read.status_code == 403, non_class_student_read.text
    assert non_class_student_read.json()["detail"] == "Bu sinfə giriş icazəniz yoxdur"

    # Şagird sinif üzvü olsa da tapşırığı silmək səlahiyyətinə malik deyil.
    student_delete = client.delete(
        f"/api/v1/assignments/{assignment_id}",
        headers=_auth_header(student_token),
    )
    assert student_delete.status_code == 403, student_delete.text
    assert student_delete.json()["detail"] == "Bu sinifdə müəllim səlahiyyətiniz yoxdur"

    denied_delete = client.delete(
        f"/api/v1/assignments/{assignment_id}",
        headers=_auth_header(outsider_token),
    )
    assert denied_delete.status_code == 403, denied_delete.text
    assert denied_delete.json()["detail"] == "Bu sinifdə müəllim səlahiyyətiniz yoxdur"

    # Eyni məktəbin, lakin sinfə təyin edilməyən müəllimi də silə bilməz.
    same_school_teacher_delete = client.delete(
        f"/api/v1/assignments/{assignment_id}",
        headers=_auth_header(same_school_non_class_teacher_token),
    )
    assert same_school_teacher_delete.status_code == 403, same_school_teacher_delete.text
    assert same_school_teacher_delete.json()["detail"] == "Bu sinifdə müəllim səlahiyyətiniz yoxdur"

    with client.app.state.session_factory() as db:
        unchanged = db.get(Assignment, uuid.UUID(assignment_id))
        assert unchanged is not None
        assert unchanged.title == f"HTTP assignment {suffix}"
        assert unchanged.is_published is True

    owner_delete = client.delete(
        f"/api/v1/assignments/{assignment_id}",
        headers=_auth_header(owner_token),
    )
    assert owner_delete.status_code == 204, owner_delete.text
    with client.app.state.session_factory() as db:
        assert db.get(Assignment, uuid.UUID(assignment_id)) is None


def test_organization_get_http_active_membership_and_admin_boundaries(
    client: TestClient,
) -> None:
    suffix = uuid.uuid4().hex[:8]
    member_email = f"organization-member-{suffix}@rahat.test"
    ended_email = f"organization-ended-{suffix}@rahat.test"
    outsider_email = f"organization-outsider-{suffix}@rahat.test"
    admin_email = f"organization-admin-{suffix}@rahat.test"
    with client.app.state.session_factory() as db:
        member = _create_verified_account(db, email=member_email, role="teacher")
        ended_member = _create_verified_account(db, email=ended_email, role="teacher")
        outsider = _create_verified_account(db, email=outsider_email, role="teacher")
        _create_verified_account(db, email=admin_email, role="admin")
        org = Organization(
            name=f"HTTP Organization {suffix}",
            slug=f"http-organization-{suffix}",
            organization_type="school",
        )
        outsider_org = Organization(
            name=f"HTTP Outsider Organization {suffix}",
            slug=f"http-outsider-organization-{suffix}",
            organization_type="school",
        )
        db.add_all([org, outsider_org])
        db.flush()
        db.add_all(
            [
                OrganizationMembership(
                    organization_id=org.id,
                    user_id=member.id,
                    role="teacher",
                    is_active=True,
                ),
                OrganizationMembership(
                    organization_id=org.id,
                    user_id=ended_member.id,
                    role="teacher",
                    is_active=False,
                    ended_at=datetime.now(timezone.utc),
                ),
                OrganizationMembership(
                    organization_id=outsider_org.id,
                    user_id=outsider.id,
                    role="teacher",
                    is_active=True,
                ),
            ]
        )
        db.commit()
        org_id = str(org.id)

    member_token = _login_token(client, member_email)
    ended_token = _login_token(client, ended_email)
    outsider_token = _login_token(client, outsider_email)
    admin_token = _login_token(client, admin_email)

    member_read = client.get(
        f"/api/v1/organizations/{org_id}",
        headers=_auth_header(member_token),
    )
    assert member_read.status_code == 200, member_read.text
    assert member_read.json()["id"] == org_id

    admin_read = client.get(
        f"/api/v1/organizations/{org_id}",
        headers=_auth_header(admin_token),
    )
    assert admin_read.status_code == 200, admin_read.text

    for token in (ended_token, outsider_token):
        denied = client.get(
            f"/api/v1/organizations/{org_id}",
            headers=_auth_header(token),
        )
        assert denied.status_code == 403, denied.text
        assert denied.json()["detail"] == "Bu təşkilata giriş icazəniz yoxdur"

    unauthenticated = client.get(f"/api/v1/organizations/{org_id}")
    assert unauthenticated.status_code == 401, unauthenticated.text
