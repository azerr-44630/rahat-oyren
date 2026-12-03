import os
from pathlib import Path
import subprocess
import sys

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select, text
from sqlalchemy.engine import make_url

from app.config import Settings
from app.db import normalize_database_url
from app.deps import hash_password
from app.main import create_app
from app.models import OrganizationMembership, User


@pytest.fixture(scope="module")
def org_test_db_url() -> str:
    base_url = os.getenv("DATABASE_URL")
    if not base_url:
        pytest.skip("DATABASE_URL təyin edilməyib")

    if os.getenv("ALLOW_DESTRUCTIVE_TEST_DB_RESET") != "1":
        pytest.fail(
            "Təhlükəsizlik: test bazasının sıfırlanmasına icazə verilməyib. "
            "ALLOW_DESTRUCTIVE_TEST_DB_RESET=1 tələb olunur."
        )

    url = make_url(normalize_database_url(base_url))
    allowed_hosts = {"localhost", "127.0.0.1", "::1"}
    if (url.host or "").lower() not in allowed_hosts:
        pytest.fail(
            "Təhlükəsizlik: testlər yalnız lokal PostgreSQL serverində işləyə bilər."
        )

    target_url = url.set(database="rahat_oyren_test")
    target_engine = create_engine(target_url, isolation_level="AUTOCOMMIT")
    try:
        with target_engine.connect() as conn:
            conn.execute(text("DROP SCHEMA public CASCADE; CREATE SCHEMA public;"))
    finally:
        target_engine.dispose()

    db_url_str = target_url.render_as_string(hide_password=False)
    backend_dir = Path(__file__).resolve().parents[1]
    env = os.environ.copy()
    env["DATABASE_URL"] = db_url_str
    res = subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        cwd=backend_dir,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert res.returncode == 0, res.stderr or res.stdout
    return db_url_str


@pytest.fixture()
def client(org_test_db_url: str):
    app = create_app(
        Settings(
            database_url=org_test_db_url,
            jwt_secret_key="test-only-secret-key-not-for-production",
        )
    )
    with TestClient(app) as test_client:
        yield test_client


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _login(client: TestClient, email: str, password: str = "Password123!") -> str:
    res = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    assert res.status_code == 200, res.text
    return res.json()["access_token"]


def test_organization_rbac_exclusivity_history_and_isolation(client: TestClient) -> None:
    with client.app.state.session_factory() as db:
        admin = User(
            email="org-admin@rahat.az",
            password_hash=hash_password("Password123!"),
            display_name="Admin",
            role="admin",
        )
        director1 = User(
            email="dir1@rahat.az",
            password_hash=hash_password("Password123!"),
            display_name="Direktor 1",
            role="teacher",
        )
        deputy1 = User(
            email="dep1@rahat.az",
            password_hash=hash_password("Password123!"),
            display_name="Müavin 1",
            role="teacher",
        )
        teacher1 = User(
            email="t1@rahat.az",
            password_hash=hash_password("Password123!"),
            display_name="Müəllim 1",
            role="teacher",
        )
        teacher2 = User(
            email="t2@rahat.az",
            password_hash=hash_password("Password123!"),
            display_name="Müəllim 2",
            role="teacher",
        )
        student1 = User(
            email="s1@rahat.az",
            password_hash=hash_password("Password123!"),
            display_name="Şagird 1",
            role="student",
        )
        db.add_all([admin, director1, deputy1, teacher1, teacher2, student1])
        db.commit()
        ids = {
            "director1": str(director1.id),
            "deputy1": str(deputy1.id),
            "teacher1": str(teacher1.id),
            "teacher2": str(teacher2.id),
            "student1": str(student1.id),
        }

    admin_tok = _login(client, "org-admin@rahat.az")
    dir1_tok = _login(client, "dir1@rahat.az")
    dep1_tok = _login(client, "dep1@rahat.az")
    t1_tok = _login(client, "t1@rahat.az")
    t2_tok = _login(client, "t2@rahat.az")

    # 1. Yalnız admin təşkilat yarada bilər
    non_admin_org = client.post(
        "/api/v1/organizations",
        headers=_auth(dir1_tok),
        json={"name": "İcazəsiz", "slug": "icazesiz", "organization_type": "school"},
    )
    assert non_admin_org.status_code == 403

    school1 = client.post(
        "/api/v1/organizations",
        headers=_auth(admin_tok),
        json={"name": "Məktəb 1", "slug": "mekteb-1", "organization_type": "school"},
    )
    assert school1.status_code == 201
    school1_id = school1.json()["id"]

    school2 = client.post(
        "/api/v1/organizations",
        headers=_auth(admin_tok),
        json={"name": "Məktəb 2", "slug": "mekteb-2", "organization_type": "school"},
    )
    assert school2.status_code == 201
    school2_id = school2.json()["id"]

    center1 = client.post(
        "/api/v1/organizations",
        headers=_auth(admin_tok),
        json={
            "name": "Təhsil Mərkəzi 1",
            "slug": "merkez-1",
            "organization_type": "education_center",
        },
    )
    assert center1.status_code == 201
    center1_id = center1.json()["id"]

    # 2. Direktor təyinatı (admin tərəfindən)
    assert (
        client.post(
            f"/api/v1/organizations/{school1_id}/members",
            headers=_auth(admin_tok),
            json={"user_id": ids["director1"], "role": "director"},
        ).status_code
        == 201
    )

    # Direktor özünə/başqasına director rolu verə bilməz (403)
    assert (
        client.post(
            f"/api/v1/organizations/{school1_id}/members",
            headers=_auth(dir1_tok),
            json={"user_id": ids["teacher1"], "role": "director"},
        ).status_code
        == 403
    )

    # Eyni şəxs Məktəb 1-də direktor + müəllim ola bilər
    dir_as_teacher = client.post(
        f"/api/v1/organizations/{school1_id}/members",
        headers=_auth(dir1_tok),
        json={"user_id": ids["director1"], "role": "teacher"},
    )
    assert dir_as_teacher.status_code == 201

    # Eyni şəxs Məktəb 1-də direktor ikən eyni məktəbdə müavin ola bilməz (409)
    assert (
        client.post(
            f"/api/v1/organizations/{school1_id}/members",
            headers=_auth(admin_tok),
            json={"user_id": ids["director1"], "role": "deputy"},
        ).status_code
        == 409
    )

    # Eyni şəxs Məktəb 2-də də direktor ola bilməz (409)
    assert (
        client.post(
            f"/api/v1/organizations/{school2_id}/members",
            headers=_auth(admin_tok),
            json={"user_id": ids["director1"], "role": "director"},
        ).status_code
        == 409
    )

    # Amma eyni şəxs Təhsil Mərkəzində direktor ola bilər (201)
    assert (
        client.post(
            f"/api/v1/organizations/{center1_id}/members",
            headers=_auth(admin_tok),
            json={"user_id": ids["director1"], "role": "director"},
        ).status_code
        == 201
    )

    # Müavin Məktəb 1-də təyin edilir; Məktəb 2-də ikinci müavin ola bilməz
    assert (
        client.post(
            f"/api/v1/organizations/{school1_id}/members",
            headers=_auth(dir1_tok),
            json={"user_id": ids["deputy1"], "role": "deputy"},
        ).status_code
        == 201
    )
    assert (
        client.post(
            f"/api/v1/organizations/{school2_id}/members",
            headers=_auth(admin_tok),
            json={"user_id": ids["deputy1"], "role": "deputy"},
        ).status_code
        == 409
    )

    # Müəllim bir neçə təşkilatda (Məktəb 1 və Məktəb 2) müəllim ola bilər
    t1_m1 = client.post(
        f"/api/v1/organizations/{school1_id}/members",
        headers=_auth(dir1_tok),
        json={"user_id": ids["teacher1"], "role": "teacher"},
    )
    assert t1_m1.status_code == 201
    assert (
        client.post(
            f"/api/v1/organizations/{school2_id}/members",
            headers=_auth(admin_tok),
            json={"user_id": ids["teacher1"], "role": "teacher"},
        ).status_code
        == 201
    )
    assert (
        client.post(
            f"/api/v1/organizations/{school2_id}/members",
            headers=_auth(admin_tok),
            json={"user_id": ids["teacher2"], "role": "teacher"},
        ).status_code
        == 201
    )
    assert (
        client.post(
            f"/api/v1/organizations/{school1_id}/members",
            headers=_auth(dep1_tok),
            json={"user_id": ids["student1"], "role": "student"},
        ).status_code
        == 201
    )

    # 3. Direktor müəllim təyin etmədən sinif yarada bilir; müavin də yarada bilir
    dir_class = client.post(
        "/api/v1/classes",
        headers=_auth(dir1_tok),
        json={"organization_id": school1_id, "name": "9A"},
    )
    assert dir_class.status_code == 201
    assert dir_class.json()["teacher_id"] is None
    assert dir_class.json()["created_by"] == ids["director1"]
    class_9a_id = dir_class.json()["id"]

    dep_class = client.post(
        "/api/v1/classes",
        headers=_auth(dep1_tok),
        json={"organization_id": school1_id, "name": "9B"},
    )
    assert dep_class.status_code == 201

    # Direktor sinfə tapşırıq yarada bilməz (çünki o sinifdə müəllim deyil)
    assert (
        client.post(
            f"/api/v1/classes/{class_9a_id}/assignments",
            headers=_auth(dir1_tok),
            json={"title": "Test"},
        ).status_code
        == 403
    )

    # Təşkilata aid olmayan teacher2-ni Məktəb 1 sinfinə müəllim təyin etmək olmaz (403)
    assert (
        client.post(
            f"/api/v1/classes/{class_9a_id}/members",
            headers=_auth(dir1_tok),
            json={"user_id": ids["teacher2"], "role": "teacher"},
        ).status_code
        == 403
    )

    # Məktəb 1-in teacher1-ini sinfə müəllim təyin edirik -> tapşırıq yarada bilir
    assert (
        client.post(
            f"/api/v1/classes/{class_9a_id}/members",
            headers=_auth(dir1_tok),
            json={"user_id": ids["teacher1"], "role": "teacher"},
        ).status_code
        == 201
    )
    assert (
        client.post(
            f"/api/v1/classes/{class_9a_id}/assignments",
            headers=_auth(t1_tok),
            json={"title": "Riyaziyyat 1", "is_published": True},
        ).status_code
        == 201
    )

    # Kənar təşkilatdakı teacher2 Məktəb 1 sinfinə daxil ola bilməz (IDOR qarşısı)
    assert (
        client.get(
            f"/api/v1/classes/{class_9a_id}",
            headers=_auth(t2_tok),
        ).status_code
        == 403
    )

    # 4. Üzvlüyün bitirilməsi və tarixçənin qorunması
    t1_membership_id = t1_m1.json()["id"]
    end_res = client.delete(
        f"/api/v1/organizations/{school1_id}/members/{t1_membership_id}",
        headers=_auth(dir1_tok),
    )
    assert end_res.status_code == 204

    # Üzvlüyü bitən teacher1 artıq 9A sinfində tapşırıq yarada bilməz (403)
    assert (
        client.post(
            f"/api/v1/classes/{class_9a_id}/assignments",
            headers=_auth(t1_tok),
            json={"title": "İcazəsiz"},
        ).status_code
        == 403
    )

    # Tarixçədə qeyd silinməyib, is_active=False və ended_at doldurulub
    with client.app.state.session_factory() as db:
        import uuid

        ended = db.scalar(
            select(OrganizationMembership).where(
                OrganizationMembership.id == uuid.UUID(t1_membership_id)
            )
        )
        assert ended is not None
        assert ended.is_active is False
        assert ended.ended_at is not None
