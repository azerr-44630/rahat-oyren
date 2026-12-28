import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.db import Base
from app.deps import create_access_token, get_active_org_roles, hash_password
from app.main import create_app
from app.models import AuditLog, Organization, OrganizationMembership, User


@pytest.fixture()
def role_client(tmp_path):
    database_url = f"sqlite+pysqlite:///{tmp_path / 'role-safety.sqlite'}"
    settings = Settings(
        database_url=database_url,
        jwt_secret_key="test-only-role-safety-secret",
    )
    app = create_app(settings)
    Base.metadata.create_all(bind=app.state.db_engine)

    with app.state.session_factory() as db:
        school_a = Organization(
            name="Rahat Məktəb A",
            slug="rahat-mekteb-a",
            organization_type="school",
        )
        school_b = Organization(
            name="Rahat Məktəb B",
            slug="rahat-mekteb-b",
            organization_type="school",
        )
        director = User(
            email="director-a@rahat.test",
            password_hash="not-used-by-bearer-tests",
            display_name="Rahat Direktor A",
            role="teacher",
        )
        teacher_a = User(
            email="teacher-a@rahat.test",
            password_hash="not-used-by-bearer-tests",
            display_name="Rahat Müəllim A",
            role="teacher",
        )
        teacher_b = User(
            email="teacher-b@rahat.test",
            password_hash="not-used-by-bearer-tests",
            display_name="Rahat Müəllim B",
            role="teacher",
        )
        student_a = User(
            email="student-a@rahat.test",
            password_hash="not-used-by-bearer-tests",
            display_name="Rahat Şagird A",
            role="student",
        )
        student_b = User(
            email="student-b@rahat.test",
            password_hash="not-used-by-bearer-tests",
            display_name="Rahat Şagird B",
            role="student",
        )
        unassigned_a = User(
            email="unassigned-a@rahat.test",
            password_hash="not-used-by-bearer-tests",
            display_name="Rahat Yeni Şagird A",
            role="student",
        )
        unassigned_b = User(
            email="unassigned-b@rahat.test",
            password_hash="not-used-by-bearer-tests",
            display_name="Rahat Yeni Şagird B",
            role="student",
        )
        legacy_student = User(
            email="legacy-student@rahat.test",
            password_hash="not-used-by-bearer-tests",
            display_name="Rahat Köhnə Şagird",
            role="student",
        )
        orphan_teacher = User(
            email="orphan-teacher@rahat.test",
            password_hash="not-used-by-bearer-tests",
            display_name="Rahat Təşkilatsız Müəllim",
            role="teacher",
        )
        inactive_teacher = User(
            email="inactive-teacher@rahat.test",
            password_hash=hash_password("InactivePass123!"),
            display_name="Deaktiv Müəllim",
            role="teacher",
            is_active=False,
        )
        db.add_all([
            school_a, school_b, director, teacher_a, teacher_b,
            student_a, student_b, unassigned_a, unassigned_b,
            legacy_student, orphan_teacher, inactive_teacher,
        ])
        db.flush()

        db.add_all([
            OrganizationMembership(
                organization_id=school_a.id, user_id=director.id, role="director"
            ),
            OrganizationMembership(
                organization_id=school_a.id, user_id=teacher_a.id, role="teacher"
            ),
            OrganizationMembership(
                organization_id=school_a.id, user_id=student_a.id, role="student"
            ),
            OrganizationMembership(
                organization_id=school_a.id, user_id=legacy_student.id, role="deputy"
            ),
            # Legacy data: the global account is a student, despite stale staff roles.
            OrganizationMembership(
                organization_id=school_a.id, user_id=legacy_student.id, role="director"
            ),
            OrganizationMembership(
                organization_id=school_b.id, user_id=teacher_b.id, role="teacher"
            ),
            OrganizationMembership(
                organization_id=school_b.id, user_id=student_b.id, role="student"
            ),
        ])
        db.commit()

        ids = {
            "school_a": school_a.id,
            "school_b": school_b.id,
            "director": director.id,
            "teacher_a": teacher_a.id,
            "teacher_b": teacher_b.id,
            "student_a": student_a.id,
            "student_b": student_b.id,
            "unassigned_a": unassigned_a.id,
            "unassigned_b": unassigned_b.id,
            "legacy_student": legacy_student.id,
            "orphan_teacher": orphan_teacher.id,
            "inactive_teacher": inactive_teacher.id,
        }

    tokens = {
        key: create_access_token(
            user_id=ids[key],
            role=role,
            settings=app.state.settings,
        )
        for key, role in (
            ("director", "teacher"),
            ("teacher_a", "teacher"),
            ("teacher_b", "teacher"),
            ("student_a", "student"),
            ("legacy_student", "student"),
            ("orphan_teacher", "teacher"),
            ("inactive_teacher", "teacher"),
        )
    }

    with TestClient(app) as client:
        yield client, ids, tokens, app
    app.state.db_engine.dispose()


def auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_user_lookup_is_limited_to_the_callers_organization(role_client):
    client, ids, tokens, _ = role_client

    response = client.get(
        "/api/v1/users/lookup",
        params={
            "q": "Rahat",
            "organization_id": str(ids["school_a"]),
            "role": "student",
            "include_unassigned": "true",
        },
        headers=auth(tokens["director"]),
    )

    assert response.status_code == 200
    found_ids = {item["id"] for item in response.json()}
    assert found_ids == {str(ids["student_a"])}
    assert str(ids["unassigned_a"]) not in found_ids
    assert str(ids["unassigned_b"]) not in found_ids
    assert str(ids["student_b"]) not in found_ids

    unassigned_search = client.get(
        "/api/v1/users/lookup",
        params={
            "q": "Rahat",
            "organization_id": str(ids["school_a"]),
            "role": "student",
            "include_unassigned": "true",
        },
        headers=auth(tokens["director"]),
    )
    assert unassigned_search.status_code == 403


def test_teacher_cannot_search_unassigned_or_other_tenant_users(role_client):
    client, ids, tokens, _ = role_client

    scoped = client.get(
        "/api/v1/users/lookup",
        params={
            "q": "Rahat",
            "organization_id": str(ids["school_a"]),
            "role": "student",
        },
        headers=auth(tokens["teacher_a"]),
    )
    assert scoped.status_code == 200
    assert {item["id"] for item in scoped.json()} == {str(ids["student_a"])}

    unassigned = client.get(
        "/api/v1/users/lookup",
        params={
            "q": "Rahat",
            "organization_id": str(ids["school_a"]),
            "role": "student",
            "include_unassigned": "true",
        },
        headers=auth(tokens["teacher_a"]),
    )
    assert unassigned.status_code == 403

    no_org_context = client.get(
        "/api/v1/users/lookup",
        params={"q": "Rahat", "role": "student"},
        headers=auth(tokens["orphan_teacher"]),
    )
    assert no_org_context.status_code == 403

    other_school = client.get(
        "/api/v1/users/lookup",
        params={
            "q": "Rahat",
            "organization_id": str(ids["school_a"]),
            "role": "student",
        },
        headers=auth(tokens["teacher_b"]),
    )
    assert other_school.status_code == 403


def test_blank_lookup_query_is_rejected_after_trimming(role_client):
    client, ids, tokens, _ = role_client

    response = client.get(
        "/api/v1/users/lookup",
        params={
            "q": "   ",
            "organization_id": str(ids["school_a"]),
            "role": "student",
        },
        headers=auth(tokens["director"]),
    )

    assert response.status_code == 422


def test_membership_and_class_roles_must_match_global_account_role(role_client):
    client, ids, tokens, _ = role_client
    school_id = str(ids["school_a"])
    director_headers = auth(tokens["director"])

    wrong_teacher_role = client.post(
        f"/api/v1/organizations/{school_id}/members",
        headers=director_headers,
        json={"user_id": str(ids["unassigned_b"]), "role": "teacher"},
    )
    assert wrong_teacher_role.status_code == 409

    wrong_deputy_role = client.post(
        f"/api/v1/organizations/{school_id}/members",
        headers=director_headers,
        json={"user_id": str(ids["unassigned_b"]), "role": "deputy"},
    )
    assert wrong_deputy_role.status_code == 409

    correct_student_role = client.post(
        f"/api/v1/organizations/{school_id}/members",
        headers=director_headers,
        json={"user_id": str(ids["unassigned_b"]), "role": "student"},
    )
    assert correct_student_role.status_code == 403
    assert "təsdiqlədiyi dəvətlə" in correct_student_role.json()["detail"]

    created_class = client.post(
        "/api/v1/classes",
        headers=director_headers,
        json={"organization_id": school_id, "name": "9A"},
    )
    assert created_class.status_code == 201
    class_id = created_class.json()["id"]

    student_as_teacher = client.post(
        f"/api/v1/classes/{class_id}/members",
        headers=director_headers,
        json={"user_id": str(ids["student_a"]), "role": "teacher"},
    )
    assert student_as_teacher.status_code == 409

    teacher_as_student = client.post(
        f"/api/v1/classes/{class_id}/members",
        headers=director_headers,
        json={"user_id": str(ids["teacher_a"]), "role": "student"},
    )
    assert teacher_as_student.status_code == 409


def test_legacy_mismatched_membership_does_not_grant_leadership_access(role_client):
    client, ids, tokens, app = role_client

    with app.state.session_factory() as db:
        roles = get_active_org_roles(
            ids["legacy_student"], ids["school_a"], db
        )
    assert roles == set()

    response = client.get(
        f"/api/v1/organizations/{ids['school_a']}/members",
        headers=auth(tokens["legacy_student"]),
    )
    assert response.status_code == 403


def test_inactive_account_cannot_receive_a_new_access_token(role_client):
    client, _, tokens, _ = role_client

    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "inactive-teacher@rahat.test",
            "password": "InactivePass123!",
        },
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "E-poçt və ya şifrə yanlışdır"


def test_profile_name_cannot_be_replaced_with_whitespace(role_client):
    client, _, tokens, _ = role_client

    response = client.patch(
        "/api/v1/users/me",
        headers=auth(tokens["student_a"]),
        json={"display_name": "   "},
    )

    assert response.status_code == 422


def test_registration_rejects_whitespace_only_display_name(role_client):
    client, _, _, _ = role_client

    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": "blank-name@rahat.test",
            "password": "StrongPass123!",
            "display_name": "   ",
        },
    )

    assert response.status_code == 422
    assert response.json()["detail"] == "Ad boş ola bilməz"



def test_legacy_staff_memberships_do_not_leak_classes_organizations_or_audit_logs(role_client):
    client, ids, tokens, app = role_client
    school_id = str(ids["school_a"])

    created_class = client.post(
        "/api/v1/classes",
        headers=auth(tokens["director"]),
        json={"organization_id": school_id, "name": "Gizli sinif"},
    )
    assert created_class.status_code == 201

    with app.state.session_factory() as db:
        db.add(
            AuditLog(
                organization_id=ids["school_a"],
                actor_id=ids["director"],
                action="test.audit",
                target_type="test",
            )
        )
        db.commit()

    legacy_headers = auth(tokens["legacy_student"])

    classes = client.get("/api/v1/classes", headers=legacy_headers)
    organizations = client.get("/api/v1/organizations", headers=legacy_headers)
    audit_logs = client.get("/api/v1/audit-logs", headers=legacy_headers)

    assert classes.status_code == 200
    assert classes.json() == []
    assert organizations.status_code == 200
    assert organizations.json() == []
    assert audit_logs.status_code == 403



def test_profile_patch_rejects_empty_and_null_but_accepts_trimmed_name(role_client):
    client, _, tokens, _ = role_client
    headers = auth(tokens["student_a"])

    empty_patch = client.patch(
        "/api/v1/users/me",
        headers=headers,
        json={},
    )
    null_patch = client.patch(
        "/api/v1/users/me",
        headers=headers,
        json={"display_name": None},
    )
    assert empty_patch.status_code == 422
    assert null_patch.status_code == 422

    valid_patch = client.patch(
        "/api/v1/users/me",
        headers=headers,
        json={"display_name": "  Aysel  "},
    )
    assert valid_patch.status_code == 200
    assert valid_patch.json()["display_name"] == "Aysel"
