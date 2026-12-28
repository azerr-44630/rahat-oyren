import uuid

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.config import Settings
from app.db import Base
from app.deps import hash_password
from app.main import create_app
from app.models import AuditLog, Organization, OrganizationMembership, QuestionBankItem, User


def test_question_requires_independent_pedagogical_and_commercial_rights_reviews(tmp_path):
    database_url = f"sqlite+pysqlite:///{tmp_path / 'question-review.sqlite'}"
    app = create_app(
        Settings(
            database_url=database_url,
            jwt_secret_key="test-only-question-review-secret",
        )
    )
    Base.metadata.create_all(bind=app.state.db_engine)

    with app.state.session_factory.begin() as db:
        org = Organization(
            name="Yoxlama Məktəbi",
            slug=f"review-{uuid.uuid4().hex[:8]}",
            organization_type="school",
        )
        author = User(
            email="review.author@rahat.test",
            display_name="Sual müəllifi",
            role="teacher",
            password_hash=hash_password("AuthorPassword123!"),
            email_verified=True,
            is_active=True,
        )
        reviewer = User(
            email="review.teacher@rahat.test",
            display_name="Pedaqoji yoxlayıcı",
            role="teacher",
            password_hash=hash_password("ReviewerPassword123!"),
            email_verified=True,
            is_active=True,
        )
        director = User(
            email="review.director@rahat.test",
            display_name="Hüquq yoxlayıcısı",
            role="teacher",
            password_hash=hash_password("DirectorPassword123!"),
            email_verified=True,
            is_active=True,
        )
        outsider = User(
            email="review.outsider@rahat.test",
            display_name="Başqa təşkilat müəllimi",
            role="teacher",
            password_hash=hash_password("OutsiderPassword123!"),
            email_verified=True,
            is_active=True,
        )
        db.add_all([org, author, reviewer, director, outsider])
        db.flush()
        db.add_all([
            OrganizationMembership(
                organization_id=org.id, user_id=author.id, role="teacher", is_active=True
            ),
            OrganizationMembership(
                organization_id=org.id, user_id=reviewer.id, role="teacher", is_active=True
            ),
            OrganizationMembership(
                organization_id=org.id, user_id=director.id, role="director", is_active=True
            ),
        ])
        organization_id = str(org.id)
        db.commit()

    def login(client, email, password):
        response = client.post(
            "/api/v1/auth/login",
            json={"email": email, "password": password},
        )
        assert response.status_code == 200, response.text
        return {"Authorization": f"Bearer {response.json()['access_token']}"}

    with TestClient(app) as client:
        author_headers = login(client, "review.author@rahat.test", "AuthorPassword123!")
        reviewer_headers = login(client, "review.teacher@rahat.test", "ReviewerPassword123!")
        director_headers = login(client, "review.director@rahat.test", "DirectorPassword123!")
        outsider_headers = login(client, "review.outsider@rahat.test", "OutsiderPassword123!")

        created = client.post(
            "/api/v1/question-bank/items",
            headers=author_headers,
            json={
                "organization_id": organization_id,
                "grade_level": 5,
                "question_type": "numeric",
                "prompt": "6 × 7 neçədir?",
                "answer_key": {"value": 42},
                "source_reference": "https://curriculum.example/source",

            },
        )
        assert created.status_code == 201, created.text
        item_id = created.json()["id"]
        reviewer_queue = client.get(
            f"/api/v1/question-bank/items?organization_id={organization_id}",
            headers=reviewer_headers,
        )
        assert reviewer_queue.status_code == 200, reviewer_queue.text
        assert len(reviewer_queue.json()) == 1
        assert reviewer_queue.json()[0]["id"] == item_id
        assert reviewer_queue.json()[0]["answer_key"] == {"value": 42}
        assert reviewer_queue.json()[0]["can_review_pedagogy"] is True
        assert reviewer_queue.json()[0]["can_review_rights"] is False

        author_queue = client.get(
            f"/api/v1/question-bank/items?organization_id={organization_id}",
            headers=author_headers,
        )
        assert author_queue.status_code == 200
        assert author_queue.json()[0]["can_review_pedagogy"] is False
        assert author_queue.json()[0]["can_review_rights"] is False

        director_queue = client.get(
            f"/api/v1/question-bank/items?organization_id={organization_id}",
            headers=director_headers,
        )
        assert director_queue.status_code == 200
        assert director_queue.json()[0]["can_review_rights"] is True

        outsider_queue = client.get(
            f"/api/v1/question-bank/items?organization_id={organization_id}",
            headers=outsider_headers,
        )
        assert outsider_queue.status_code == 403

        assert created.json()["rights_status"] == "review_required"
        assert created.json()["review_status"] == "draft"

        # The author cannot approve their own question.
        self_review = client.post(
            f"/api/v1/question-bank/items/{item_id}/pedagogical-review",
            headers=author_headers,
            json={"decision": "approve"},
        )
        assert self_review.status_code == 403

        pedagogical = client.post(
            f"/api/v1/question-bank/items/{item_id}/pedagogical-review",
            headers=reviewer_headers,
            json={"decision": "approve", "comment": "Həll və kurikulum uyğunluğu yoxlanılıb."},
        )
        assert pedagogical.status_code == 200, pedagogical.text
        assert pedagogical.json()["review_status"] == "teacher_reviewed"
        assert pedagogical.json()["rights_status"] == "review_required"

        # Commercial approval cannot be granted without explicit evidence.
        missing_evidence = client.post(
            f"/api/v1/question-bank/items/{item_id}/rights-review",
            headers=director_headers,
            json={"rights_status": "verified_commercial"},
        )
        assert missing_evidence.status_code == 422

        rights = client.post(
            f"/api/v1/question-bank/items/{item_id}/rights-review",
            headers=director_headers,
            json={
                "rights_status": "verified_commercial",
                "license_reference": "https://creativecommons.org/licenses/by/4.0/",
            },
        )
        assert rights.status_code == 200, rights.text
        assert rights.json()["rights_status"] == "verified_commercial"
        assert rights.json()["review_status"] == "approved"
        assert rights.json()["pedagogical_reviewed_by"] is not None
        assert rights.json()["rights_verified_by"] is not None

        # Revoking commercial clearance removes the approved state immediately.
        revoked = client.post(
            f"/api/v1/question-bank/items/{item_id}/rights-review",
            headers=director_headers,
            json={"rights_status": "verified_noncommercial"},
        )
        assert revoked.status_code == 200, revoked.text
        assert revoked.json()["review_status"] == "teacher_reviewed"
        assert revoked.json()["rights_verified_by"] is None

        no_source = client.post(
            "/api/v1/question-bank/items",
            headers=author_headers,
            json={
                "organization_id": organization_id,
                "grade_level": 6,
                "question_type": "numeric",
                "prompt": "9 × 9 neçədir?",
                "answer_key": {"value": 81},
            },
        )
        assert no_source.status_code == 201, no_source.text
        no_source_id = no_source.json()["id"]
        source_added = client.post(
            f"/api/v1/question-bank/items/{no_source_id}/rights-review",
            headers=director_headers,
            json={
                "rights_status": "verified_commercial",
                "source_reference": "teacher-authored:school-rights-record-002",
                "license_reference": "school-rights-record-002",
            },
        )
        assert source_added.status_code == 200, source_added.text
        assert source_added.json()["source_reference"] == "teacher-authored:school-rights-record-002"

        with client.app.state.session_factory() as db:
            item = db.get(QuestionBankItem, uuid.UUID(item_id))
            assert item is not None
            assert item.review_status == "teacher_reviewed"
            actions = set(db.scalars(
                select(AuditLog.action).where(AuditLog.target_id == item.id)
            ).all())
            assert "question_bank_item.pedagogical_review" in actions
            assert "question_bank_item.rights_review" in actions

    app.state.db_engine.dispose()
