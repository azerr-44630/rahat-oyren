import os
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

from app.config import Settings
from app.db import Base, normalize_database_url
from app.deps import hash_password
from app.models import User
from app.main import create_app


@pytest.fixture(scope="module")
def test_db_url() -> str:
    base_url = os.getenv("DATABASE_URL")
    if not base_url:
        pytest.skip("DATABASE_URL təyin edilməyib")

    url = make_url(normalize_database_url(base_url))
    test_db_name = "rahat_oyren_test"
    admin_url = url.set(database="postgres")
    target_url = url.set(database=test_db_name)

    admin_engine = create_engine(admin_url, isolation_level="AUTOCOMMIT")
    with admin_engine.connect() as conn:
        exists = conn.execute(
            text("SELECT 1 FROM pg_database WHERE datname = :name"),
            {"name": test_db_name},
        ).scalar()
        if not exists:
            conn.execute(text(f'CREATE DATABASE "{test_db_name}"'))
    admin_engine.dispose()

    target_engine = create_engine(target_url)
    Base.metadata.drop_all(bind=target_engine)
    Base.metadata.create_all(bind=target_engine)
    target_engine.dispose()

    return target_url.render_as_string(hide_password=False)


@pytest.fixture()
def client(test_db_url: str):
    app = create_app(
        Settings(
            database_url=test_db_url,
            jwt_secret_key="test-only-secret-key-not-for-production",
        )
    )
    with TestClient(app) as test_client:
        yield test_client


def _auth_header(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_end_to_end_rbac_and_resource_isolation(client: TestClient) -> None:
    # 1. Müəllimi test bazasına birbaşa əlavə edirik.
    with client.app.state.session_factory() as db:
        teacher = User(
            email="teacher1@rahat.az",
            password_hash=hash_password("Password123!"),
            display_name="Müəllim Əli",
            role="teacher",
        )
        db.add(teacher)
        db.commit()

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
        json={"name": "İcazəsiz Sinif"},
    )
    assert forbidden_class.status_code == 403

    # 4. Müəllim sinif yaradır və şagirdi əlavə edir
    class_res = client.post(
        "/api/v1/classes",
        headers=_auth_header(teacher_token),
        json={"name": "Python 101", "description": "Başlanğıc qrup"},
    )
    assert class_res.status_code == 201
    class_id = class_res.json()["id"]

    add_member_res = client.post(
        f"/api/v1/classes/{class_id}/members",
        headers=_auth_header(teacher_token),
        json={"user_id": student_id, "role": "student"},
    )
    assert add_member_res.status_code == 201

    # 5. Kənar istifadəçi sinfi görə bilməməlidir (403)
    outsider_get_class = client.get(
        f"/api/v1/classes/{class_id}",
        headers=_auth_header(outsider_token),
    )
    assert outsider_get_class.status_code == 403

    # 6. Müəllim əvvəl dərc olunmamış (draft) tapşırıq yaradır -> şagird görməməlidir
    draft_asg = client.post(
        f"/api/v1/classes/{class_id}/assignments",
        headers=_auth_header(teacher_token),
        json={
            "title": "Döngülər",
            "instructions": "for və while nümunələri yazın",
            "max_score": 100,
            "is_published": False,
        },
    )
    assert draft_asg.status_code == 201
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

    sub_res = client.post(
        f"/api/v1/assignments/{asg_id}/submissions",
        headers=_auth_header(student_token),
        json={"content": "for i in range(5): print(i)", "submit": True},
    )
    assert sub_res.status_code == 201
    sub_id = sub_res.json()["id"]
    assert sub_res.json()["status"] == "submitted"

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
