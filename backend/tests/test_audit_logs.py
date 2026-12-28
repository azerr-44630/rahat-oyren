import os
from pathlib import Path
import subprocess
import sys

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

from app.config import Settings
from app.db import normalize_database_url
from app.deps import hash_password
from app.main import create_app
from app.models import User


@pytest.fixture(scope="module")
def audit_test_db_url() -> str:
    base_url = os.getenv("DATABASE_URL")
    if not base_url:
        pytest.skip("DATABASE_URL təyin edilməyib")

    if os.getenv("ALLOW_DESTRUCTIVE_TEST_DB_RESET") != "1":
        pytest.fail("ALLOW_DESTRUCTIVE_TEST_DB_RESET=1 tələb olunur.")

    url = make_url(normalize_database_url(base_url))
    if (url.host or "").lower() not in {"localhost", "127.0.0.1", "::1"}:
        pytest.fail("Testlər yalnız lokal PostgreSQL serverində işləyə bilər.")

    test_db_name = "rahat_oyren_test"
    admin_engine = create_engine(
        url.set(database="postgres"),
        isolation_level="AUTOCOMMIT",
    )
    try:
        with admin_engine.connect() as conn:
            exists = conn.execute(
                text("SELECT 1 FROM pg_database WHERE datname = :name"),
                {"name": test_db_name},
            ).scalar()
            if not exists:
                conn.execute(text(f'CREATE DATABASE "{test_db_name}"'))
    finally:
        admin_engine.dispose()

    target_url = url.set(database=test_db_name)
    engine = create_engine(target_url, isolation_level="AUTOCOMMIT")
    try:
        with engine.connect() as conn:
            conn.execute(text("DROP SCHEMA public CASCADE; CREATE SCHEMA public;"))
    finally:
        engine.dispose()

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
def client(audit_test_db_url: str):
    app = create_app(
        Settings(
            database_url=audit_test_db_url,
            jwt_secret_key="test-only-secret-key-not-for-production",
        )
    )
    with TestClient(app) as test_client:
        yield test_client


def _auth(tok: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {tok}"}


def _login(client: TestClient, email: str) -> str:
    res = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "Password123!"},
    )
    assert res.status_code == 200
    return res.json()["access_token"]


def test_audit_logs_recording_and_org_isolation(client: TestClient) -> None:
    with client.app.state.session_factory() as db:
        admin = User(
            email="audit-admin@rahat.az",
            password_hash=hash_password("Password123!"),
            display_name="Admin",
            role="admin",
        )
        dir_a = User(
            email="audit-dir-a@rahat.az",
            password_hash=hash_password("Password123!"),
            display_name="Direktor A",
            role="teacher",
        )
        dir_b = User(
            email="audit-dir-b@rahat.az",
            password_hash=hash_password("Password123!"),
            display_name="Direktor B",
            role="teacher",
        )
        deputy_a = User(
            email="audit-dep-a@rahat.az",
            password_hash=hash_password("Password123!"),
            display_name="Müavin A",
            role="teacher",
        )
        teacher_a = User(
            email="audit-t-a@rahat.az",
            password_hash=hash_password("Password123!"),
            display_name="Müəllim A",
            role="teacher",
        )
        db.add_all([admin, dir_a, dir_b, deputy_a, teacher_a])
        db.commit()
        ids = {
            "dir_a": str(dir_a.id),
            "dir_b": str(dir_b.id),
            "deputy_a": str(deputy_a.id),
            "teacher_a": str(teacher_a.id),
        }

    admin_tok = _login(client, "audit-admin@rahat.az")
    dir_a_tok = _login(client, "audit-dir-a@rahat.az")
    dir_b_tok = _login(client, "audit-dir-b@rahat.az")
    dep_a_tok = _login(client, "audit-dep-a@rahat.az")
    t_a_tok = _login(client, "audit-t-a@rahat.az")

    org_a = client.post(
        "/api/v1/organizations",
        headers=_auth(admin_tok),
        json={"name": "Məktəb A", "slug": "audit-a", "organization_type": "school"},
    ).json()["id"]
    org_b = client.post(
        "/api/v1/organizations",
        headers=_auth(admin_tok),
        json={"name": "Məktəb B", "slug": "audit-b", "organization_type": "school"},
    ).json()["id"]

    client.post(
        f"/api/v1/organizations/{org_a}/members",
        headers=_auth(admin_tok),
        json={"user_id": ids["dir_a"], "role": "director"},
    )
    client.post(
        f"/api/v1/organizations/{org_b}/members",
        headers=_auth(admin_tok),
        json={"user_id": ids["dir_b"], "role": "director"},
    )
    client.post(
        f"/api/v1/organizations/{org_a}/members",
        headers=_auth(dir_a_tok),
        json={"user_id": ids["deputy_a"], "role": "deputy"},
    )
    client.post(
        f"/api/v1/organizations/{org_a}/members",
        headers=_auth(dir_a_tok),
        json={"user_id": ids["teacher_a"], "role": "teacher"},
    )

    cls_res = client.post(
        "/api/v1/classes",
        headers=_auth(dir_a_tok),
        json={"organization_id": org_a, "name": "10A", "teacher_id": ids["teacher_a"]},
    )
    assert cls_res.status_code == 201

    logs_dir_a = client.get(
        f"/api/v1/organizations/{org_a}/audit-logs",
        headers=_auth(dir_a_tok),
    )
    assert logs_dir_a.status_code == 200
    actions = {item["action"] for item in logs_dir_a.json()}
    assert {
        "organization.create",
        "organization_member.add",
        "class.create",
    }.issubset(actions)

    assert (
        client.get(
            f"/api/v1/organizations/{org_a}/audit-logs",
            headers=_auth(admin_tok),
        ).status_code
        == 200
    )

    assert (
        client.get(
            f"/api/v1/organizations/{org_a}/audit-logs",
            headers=_auth(dep_a_tok),
        ).status_code
        == 403
    )
    assert (
        client.get(
            f"/api/v1/organizations/{org_a}/audit-logs",
            headers=_auth(t_a_tok),
        ).status_code
        == 403
    )
    assert (
        client.get(
            f"/api/v1/organizations/{org_a}/audit-logs",
            headers=_auth(dir_b_tok),
        ).status_code
        == 403
    )

    global_dir_a = client.get("/api/v1/audit-logs", headers=_auth(dir_a_tok))
    assert global_dir_a.status_code == 200
    assert all(item["organization_id"] == org_a for item in global_dir_a.json())

    first_log_id = global_dir_a.json()[0]["id"]
    assert (
        client.get(f"/api/v1/audit-logs/{first_log_id}", headers=_auth(dir_a_tok)).status_code
        == 200
    )
    assert (
        client.get(f"/api/v1/audit-logs/{first_log_id}", headers=_auth(dir_b_tok)).status_code
        == 403
    )
    assert (
        client.get("/api/v1/audit-logs", headers=_auth(dep_a_tok)).status_code == 403
    )
    assert (
        client.post(
            "/api/v1/audit-logs",
            headers=_auth(admin_tok),
            json={"action": "fake", "target_type": "x"},
        ).status_code
        == 405
    )
    assert (
        client.patch(
            f"/api/v1/audit-logs/{first_log_id}",
            headers=_auth(admin_tok),
            json={},
        ).status_code
        == 405
    )
    assert (
        client.delete(
            f"/api/v1/audit-logs/{first_log_id}",
            headers=_auth(admin_tok),
        ).status_code
        == 405
    )
