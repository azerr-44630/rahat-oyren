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
def md_test_db_url() -> str:
    base_url = os.getenv("DATABASE_URL")
    if not base_url:
        pytest.skip("DATABASE_URL təyin edilməyib")

    if os.getenv("ALLOW_DESTRUCTIVE_TEST_DB_RESET") != "1":
        pytest.fail("ALLOW_DESTRUCTIVE_TEST_DB_RESET=1 tələb olunur.")

    url = make_url(normalize_database_url(base_url))
    if (url.host or "").lower() not in {"localhost", "127.0.0.1", "::1"}:
        pytest.fail("Testlər yalnız lokal PostgreSQL serverində işləyə bilər.")

    target_url = url.set(database="rahat_oyren_test")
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
def client(md_test_db_url: str):
    app = create_app(
        Settings(
            database_url=md_test_db_url,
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


def test_meeting_rooms_and_organization_documents(client: TestClient) -> None:
    with client.app.state.session_factory() as db:
        admin = User(
            email="md-admin@rahat.az",
            password_hash=hash_password("Password123!"),
            display_name="Admin",
            role="admin",
        )
        director = User(
            email="md-dir@rahat.az",
            password_hash=hash_password("Password123!"),
            display_name="Direktor",
            role="teacher",
        )
        deputy = User(
            email="md-dep@rahat.az",
            password_hash=hash_password("Password123!"),
            display_name="Müavin",
            role="teacher",
        )
        teacher = User(
            email="md-t@rahat.az",
            password_hash=hash_password("Password123!"),
            display_name="Müəllim",
            role="teacher",
        )
        student = User(
            email="md-s@rahat.az",
            password_hash=hash_password("Password123!"),
            display_name="Şagird",
            role="student",
        )
        outsider_t = User(
            email="md-out@rahat.az",
            password_hash=hash_password("Password123!"),
            display_name="Kənar Müəllim",
            role="teacher",
        )
        db.add_all([admin, director, deputy, teacher, student, outsider_t])
        db.commit()
        ids = {
            "director": str(director.id),
            "deputy": str(deputy.id),
            "teacher": str(teacher.id),
            "student": str(student.id),
            "outsider_t": str(outsider_t.id),
        }

    admin_tok = _login(client, "md-admin@rahat.az")
    dir_tok = _login(client, "md-dir@rahat.az")
    dep_tok = _login(client, "md-dep@rahat.az")
    t_tok = _login(client, "md-t@rahat.az")
    s_tok = _login(client, "md-s@rahat.az")
    out_tok = _login(client, "md-out@rahat.az")

    org_a = client.post(
        "/api/v1/organizations",
        headers=_auth(admin_tok),
        json={"name": "Məktəb A", "slug": "md-a", "organization_type": "school"},
    ).json()["id"]
    org_b = client.post(
        "/api/v1/organizations",
        headers=_auth(admin_tok),
        json={"name": "Məktəb B", "slug": "md-b", "organization_type": "school"},
    ).json()["id"]

    client.post(
        f"/api/v1/organizations/{org_a}/members",
        headers=_auth(admin_tok),
        json={"user_id": ids["director"], "role": "director"},
    )
    client.post(
        f"/api/v1/organizations/{org_a}/members",
        headers=_auth(dir_tok),
        json={"user_id": ids["deputy"], "role": "deputy"},
    )
    client.post(
        f"/api/v1/organizations/{org_a}/members",
        headers=_auth(dir_tok),
        json={"user_id": ids["teacher"], "role": "teacher"},
    )
    client.post(
        f"/api/v1/organizations/{org_a}/members",
        headers=_auth(dep_tok),
        json={"user_id": ids["student"], "role": "student"},
    )
    client.post(
        f"/api/v1/organizations/{org_b}/members",
        headers=_auth(admin_tok),
        json={"user_id": ids["outsider_t"], "role": "teacher"},
    )

    # 1. İclas otağı: direktor yaradır; müavin və müəllim yarada bilməz
    assert (
        client.post(
            f"/api/v1/organizations/{org_a}/meetings",
            headers=_auth(dep_tok),
            json={"title": "İcazəsiz"},
        ).status_code
        == 403
    )
    assert (
        client.post(
            f"/api/v1/organizations/{org_a}/meetings",
            headers=_auth(t_tok),
            json={"title": "İcazəsiz"},
        ).status_code
        == 403
    )

    room_res = client.post(
        f"/api/v1/organizations/{org_a}/meetings",
        headers=_auth(dir_tok),
        json={"title": "Pedaqoji Şura", "description": "Rüblük iclas"},
    )
    assert room_res.status_code == 201
    room_id = room_res.json()["id"]

    # Müəllim dəvət edilmədən iclası görmür
    assert (
        client.get(
            f"/api/v1/organizations/{org_a}/meetings", headers=_auth(t_tok)
        ).json()
        == []
    )

    # Kənar təşkilat müəllimini çağırmaq olmaz (403)
    assert (
        client.post(
            f"/api/v1/meetings/{room_id}/participants",
            headers=_auth(dir_tok),
            json={"user_id": ids["outsider_t"]},
        ).status_code
        == 403
    )

    # Təşkilatın müəllimini çağırırıq -> görür və qəbul edir
    assert (
        client.post(
            f"/api/v1/meetings/{room_id}/participants",
            headers=_auth(dir_tok),
            json={"user_id": ids["teacher"]},
        ).status_code
        == 201
    )
    assert (
        len(
            client.get(
                f"/api/v1/organizations/{org_a}/meetings", headers=_auth(t_tok)
            ).json()
        )
        == 1
    )
    resp = client.patch(
        f"/api/v1/meetings/{room_id}/participants/me",
        headers=_auth(t_tok),
        json={"status": "accepted"},
    )
    assert resp.status_code == 200
    assert resp.json()["status"] == "accepted"

    # 2. Sənədlər və summativlər: direktor və müavin əlavə edə bilər; müəllim/şagird yox
    assert (
        client.post(
            f"/api/v1/organizations/{org_a}/documents",
            headers=_auth(t_tok),
            json={"doc_type": "summative", "title": "BSQ 1"},
        ).status_code
        == 403
    )

    dir_doc = client.post(
        f"/api/v1/organizations/{org_a}/documents",
        headers=_auth(dir_tok),
        json={
            "doc_type": "document",
            "title": "Daxili Əmr",
            "audience": "leadership",
        },
    )
    assert dir_doc.status_code == 201

    dep_sum = client.post(
        f"/api/v1/organizations/{org_a}/documents",
        headers=_auth(dep_tok),
        json={
            "doc_type": "summative",
            "title": "9-cu sinif BSQ cədvəli",
            "content": "Tarix: 15 dekabr",
            "audience": "teachers",
        },
    )
    assert dep_sum.status_code == 201

    dep_all = client.post(
        f"/api/v1/organizations/{org_a}/documents",
        headers=_auth(dep_tok),
        json={
            "doc_type": "other",
            "title": "Ümumi Elan",
            "audience": "all",
        },
    )
    assert dep_all.status_code == 201

    # Görünürlük yoxlaması
    assert len(client.get(f"/api/v1/organizations/{org_a}/documents", headers=_auth(dir_tok)).json()) == 3
    assert len(client.get(f"/api/v1/organizations/{org_a}/documents", headers=_auth(t_tok)).json()) == 2
    assert len(client.get(f"/api/v1/organizations/{org_a}/documents", headers=_auth(s_tok)).json()) == 1
    assert client.get(f"/api/v1/organizations/{org_a}/documents", headers=_auth(out_tok)).status_code == 403

    # Müavin direktorun sənədini silə bilməz (403), öz sənədini silə bilər (204)
    assert (
        client.delete(
            f"/api/v1/documents/{dir_doc.json()['id']}", headers=_auth(dep_tok)
        ).status_code
        == 403
    )
    assert (
        client.delete(
            f"/api/v1/documents/{dep_all.json()['id']}", headers=_auth(dep_tok)
        ).status_code
        == 204
    )
