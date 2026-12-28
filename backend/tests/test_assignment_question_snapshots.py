from datetime import datetime, timedelta, timezone
import uuid

from fastapi.testclient import TestClient

from app.config import Settings
from app.db import Base
from app.deps import hash_password
from app.main import create_app
from app.models import (
    Assignment,
    AnswerAttempt,
    AssignmentQuestionSnapshot,
    ClassMember,
    Classroom,
    Organization,
    OrganizationMembership,
    QuestionBankItem,
    RecallReview,
    User,
)


def test_assignment_questions_are_versioned_and_never_expose_answer_keys(tmp_path):
    database_url = f"sqlite+pysqlite:///{tmp_path / 'assignment-snapshots.sqlite'}"
    app = create_app(
        Settings(
            database_url=database_url,
            jwt_secret_key="test-only-assignment-snapshot-secret",
        )
    )
    Base.metadata.create_all(bind=app.state.db_engine)

    with app.state.session_factory.begin() as db:
        org = Organization(
            name="Snapshot Məktəbi",
            slug=f"snapshot-{uuid.uuid4().hex[:8]}",
            organization_type="school",
        )
        teacher = User(
            email="snapshot.teacher@rahat.test",
            display_name="Müəllim",
            role="teacher",
            password_hash=hash_password("TeacherPassword123!"),
            email_verified=True,
            is_active=True,
        )
        reviewer = User(
            email="snapshot.reviewer@rahat.test",
            display_name="Yoxlayıcı",
            role="teacher",
            password_hash=hash_password("ReviewerPassword123!"),
            email_verified=True,
            is_active=True,
        )
        director = User(
            email="snapshot.director@rahat.test",
            display_name="Direktor",
            role="teacher",
            password_hash=hash_password("DirectorPassword123!"),
            email_verified=True,
            is_active=True,
        )
        student = User(
            email="snapshot.student@rahat.test",
            display_name="Şagird",
            role="student",
            password_hash=hash_password("StudentPassword123!"),
            email_verified=True,
            is_active=True,
        )
        outsider = User(
            email="snapshot.outsider@rahat.test",
            display_name="Başqa sinif şagirdi",
            role="student",
            password_hash=hash_password("OutsiderPassword123!"),
            email_verified=True,
            is_active=True,
        )
        db.add_all([org, teacher, reviewer, director, student, outsider])
        db.flush()
        classroom = Classroom(
            organization_id=org.id,
            created_by=teacher.id,
            teacher_id=teacher.id,
            name="5A",
            grade_level=5,
            join_code=uuid.uuid4().hex[:8],
        )
        db.add(classroom)
        db.flush()
        db.add_all([
            OrganizationMembership(
                organization_id=org.id, user_id=teacher.id, role="teacher", is_active=True
            ),
            OrganizationMembership(
                organization_id=org.id, user_id=reviewer.id, role="teacher", is_active=True
            ),
            OrganizationMembership(
                organization_id=org.id, user_id=director.id, role="director", is_active=True
            ),
            OrganizationMembership(
                organization_id=org.id, user_id=student.id, role="student", is_active=True
            ),
            OrganizationMembership(
                organization_id=org.id, user_id=outsider.id, role="student", is_active=True
            ),
            ClassMember(class_id=classroom.id, user_id=student.id, role="student"),
        ])
        assignment = Assignment(
            class_id=classroom.id,
            created_by=teacher.id,
            title="Riyaziyyat yoxlaması",
            is_published=False,
        )
        db.add(assignment)
        db.flush()
        organization_id = str(org.id)
        assignment_id = str(assignment.id)
        classroom_id = str(classroom.id)
        db.commit()

    def login(client, email, password):
        response = client.post(
            "/api/v1/auth/login",
            json={"email": email, "password": password},
        )
        assert response.status_code == 200, response.text
        return {"Authorization": f"Bearer {response.json()['access_token']}"}

    with TestClient(app) as client:
        teacher_headers = login(client, "snapshot.teacher@rahat.test", "TeacherPassword123!")
        reviewer_headers = login(client, "snapshot.reviewer@rahat.test", "ReviewerPassword123!")
        director_headers = login(client, "snapshot.director@rahat.test", "DirectorPassword123!")
        student_headers = login(client, "snapshot.student@rahat.test", "StudentPassword123!")
        outsider_headers = login(client, "snapshot.outsider@rahat.test", "OutsiderPassword123!")

        created = client.post(
            "/api/v1/question-bank/items",
            headers=teacher_headers,
            json={
                "organization_id": organization_id,
                "grade_level": 5,
                "question_type": "numeric",
                "prompt": "6 × 7 neçədir?",
                "answer_key": {"value": 42},
                "source_reference": "https://curriculum.example/question/42",
            },
        )
        assert created.status_code == 201, created.text
        question_id = created.json()["id"]

        reviewed = client.post(
            f"/api/v1/question-bank/items/{question_id}/pedagogical-review",
            headers=reviewer_headers,
            json={"decision": "approve"},
        )
        assert reviewed.status_code == 200, reviewed.text
        rights = client.post(
            f"/api/v1/question-bank/items/{question_id}/rights-review",
            headers=director_headers,
            json={
                "rights_status": "verified_commercial",
                "license_reference": "https://creativecommons.org/licenses/by/4.0/",
            },
        )
        assert rights.status_code == 200, rights.text

        attached = client.post(
            f"/api/v1/assignments/{assignment_id}/questions",
            headers=teacher_headers,
            json={"question_ids": [question_id]},
        )
        assert attached.status_code == 201, attached.text
        assert len(attached.json()) == 1
        assert attached.json()[0]["prompt"] == "6 × 7 neçədir?"
        assert "answer_key" not in attached.json()[0]
        assert "source_reference" not in attached.json()[0]
        assert "license_reference" not in attached.json()[0]

        duplicate = client.post(
            f"/api/v1/assignments/{assignment_id}/questions",
            headers=teacher_headers,
            json={"question_ids": [question_id]},
        )
        assert duplicate.status_code == 409

        published = client.patch(
            f"/api/v1/assignments/{assignment_id}",
            headers=teacher_headers,
            json={"is_published": True},
        )
        assert published.status_code == 200, published.text

        snapshot_id = attached.json()[0]["id"]

        learner_view = client.get(
            f"/api/v1/assignments/{assignment_id}/questions",
            headers=student_headers,
        )
        assert learner_view.status_code == 200, learner_view.text
        learner_question = learner_view.json()[0]
        assert learner_question["prompt"] == "6 × 7 neçədir?"
        assert "answer_key" not in learner_question
        assert "source_reference" not in learner_question
        assert "license_reference" not in learner_question
        assert "rights_status" not in learner_question
        assert "review_status" not in learner_question

        teacher_answer = client.post(
            f"/api/v1/assignments/{assignment_id}/questions/{snapshot_id}/answer",
            headers=teacher_headers,
            json={"answer": "42"},
        )
        assert teacher_answer.status_code == 403

        outsider_answer = client.post(
            f"/api/v1/assignments/{assignment_id}/questions/{snapshot_id}/answer",
            headers=outsider_headers,
            json={"answer": "42"},
        )
        assert outsider_answer.status_code == 403

        wrong_assignment = client.post(
            f"/api/v1/assignments/{uuid.uuid4()}/questions/{snapshot_id}/answer",
            headers=student_headers,
            json={"answer": "42"},
        )
        assert wrong_assignment.status_code == 404

        first_answer = client.post(
            f"/api/v1/assignments/{assignment_id}/questions/{snapshot_id}/answer",
            headers=student_headers,
            json={"answer": "41"},
        )
        assert first_answer.status_code == 201, first_answer.text
        assert first_answer.json()["result_status"] == "incorrect"
        assert first_answer.json()["attempt_number"] == 1
        assert "submitted_answer" not in first_answer.json()
        assert "answer_key" not in first_answer.json()

        first_recall = client.post(
            "/api/v1/students/me/recall/reviews",
            headers=student_headers,
            json={"evidence_attempt_id": first_answer.json()["id"], "rating": "easy"},
        )
        assert first_recall.status_code == 201, first_recall.text
        assert first_recall.json()["self_rating"] == "easy"
        assert first_recall.json()["applied_rating"] == "again"
        assert first_recall.json()["evidence_result"] == "incorrect"
        assert first_recall.json()["interval_days"] == 1
        assert first_recall.json()["consecutive_successes"] == 0
        assert "answer_key" not in first_recall.json()
        assert "submitted_answer" not in first_recall.json()

        duplicate_recall = client.post(
            "/api/v1/students/me/recall/reviews",
            headers=student_headers,
            json={"evidence_attempt_id": first_answer.json()["id"], "rating": "good"},
        )
        assert duplicate_recall.status_code == 409

        second_answer = client.post(
            f"/api/v1/assignments/{assignment_id}/questions/{snapshot_id}/answer",
            headers=student_headers,
            json={"answer": "41"},
        )
        assert second_answer.status_code == 201, second_answer.text
        assert second_answer.json()["result_status"] == "incorrect"
        assert second_answer.json()["attempts_remaining"] == 1

        third_answer = client.post(
            f"/api/v1/assignments/{assignment_id}/questions/{snapshot_id}/answer",
            headers=student_headers,
            json={"answer": "42"},
        )
        assert third_answer.status_code == 201, third_answer.text
        assert third_answer.json()["result_status"] == "correct"
        assert third_answer.json()["attempts_remaining"] == 0

        history = client.get(
            "/api/v1/students/me/learning-history",
            headers=student_headers,
        )
        assert history.status_code == 200, history.text
        assert len(history.json()) == 3
        assert {row["result_status"] for row in history.json()} == {"incorrect", "correct"}
        assert all(row["assignment_title"] == "Riyaziyyat yoxlaması" for row in history.json())
        assert all("submitted_answer" not in row and "answer_key" not in row for row in history.json())
        assert all(row["prompt"] == "6 × 7 neçədir?" for row in history.json())

        outsider_history = client.get(
            "/api/v1/students/me/learning-history",
            headers=outsider_headers,
        )
        assert outsider_history.status_code == 200
        assert outsider_history.json() == []

        teacher_history = client.get(
            "/api/v1/students/me/learning-history",
            headers=teacher_headers,
        )
        assert teacher_history.status_code == 403

        class_analytics = client.get(
            f"/api/v1/classes/{classroom_id}/learning-analytics",
            headers=teacher_headers,
        )
        assert class_analytics.status_code == 200, class_analytics.text
        analytics = class_analytics.json()
        assert analytics["student_count"] == 1
        assert analytics["attempt_count"] == 3
        assert analytics["correct_count"] == 1
        assert analytics["incorrect_count"] == 2
        assert analytics["manual_review_count"] == 0
        assert analytics["accuracy_percent"] == 33.33
        assert analytics["students"][0]["student_name"] == "Şagird"
        assert analytics["students"][0]["questions_attempted"] == 1
        assert "submitted_answer" not in analytics["students"][0]
        assert "answer_key" not in analytics["students"][0]

        student_analytics = client.get(
            f"/api/v1/classes/{classroom_id}/learning-analytics",
            headers=student_headers,
        )
        assert student_analytics.status_code == 403
        outsider_analytics = client.get(
            f"/api/v1/classes/{classroom_id}/learning-analytics",
            headers=outsider_headers,
        )
        assert outsider_analytics.status_code == 403

        stale_recall = client.post(
            "/api/v1/students/me/recall/reviews",
            headers=student_headers,
            json={"evidence_attempt_id": first_answer.json()["id"], "rating": "easy"},
        )
        assert stale_recall.status_code == 409

        teacher_recall_write = client.post(
            "/api/v1/students/me/recall/reviews",
            headers=teacher_headers,
            json={"evidence_attempt_id": third_answer.json()["id"], "rating": "good"},
        )
        assert teacher_recall_write.status_code == 403

        outsider_recall_write = client.post(
            "/api/v1/students/me/recall/reviews",
            headers=outsider_headers,
            json={"evidence_attempt_id": third_answer.json()["id"], "rating": "good"},
        )
        assert outsider_recall_write.status_code == 404

        correct_recall = client.post(
            "/api/v1/students/me/recall/reviews",
            headers=student_headers,
            json={"evidence_attempt_id": third_answer.json()["id"], "rating": "good"},
        )
        assert correct_recall.status_code == 201, correct_recall.text
        assert correct_recall.json()["applied_rating"] == "good"
        assert correct_recall.json()["evidence_result"] == "correct"
        assert correct_recall.json()["interval_days"] == 2
        assert correct_recall.json()["consecutive_successes"] == 1
        assert correct_recall.json()["question_type"] == "numeric"
        assert correct_recall.json()["options"] is None

        recall_list = client.get(
            "/api/v1/students/me/recall",
            headers=student_headers,
        )
        assert recall_list.status_code == 200, recall_list.text
        assert len(recall_list.json()) == 1
        assert recall_list.json()[0]["applied_rating"] == "good"
        assert recall_list.json()[0]["interval_days"] == 2
        assert recall_list.json()[0]["question_type"] == "numeric"
        assert recall_list.json()[0]["options"] is None
        assert "answer_key" not in recall_list.json()[0]
        assert "submitted_answer" not in recall_list.json()[0]

        teacher_recall = client.get(
            "/api/v1/students/me/recall",
            headers=teacher_headers,
        )
        assert teacher_recall.status_code == 403

        teacher_complete = client.post(
            f"/api/v1/students/me/recall/{correct_recall.json()['id']}/complete",
            headers=teacher_headers,
            json={"answer": "42", "rating": "good"},
        )
        assert teacher_complete.status_code == 403

        outsider_complete = client.post(
            f"/api/v1/students/me/recall/{correct_recall.json()['id']}/complete",
            headers=outsider_headers,
            json={"answer": "42", "rating": "good"},
        )
        assert outsider_complete.status_code == 404

        early_complete = client.post(
            f"/api/v1/students/me/recall/{correct_recall.json()['id']}/complete",
            headers=student_headers,
            json={"answer": "42", "rating": "good"},
        )
        assert early_complete.status_code == 409

        with client.app.state.session_factory.begin() as db:
            due_review = db.get(RecallReview, uuid.UUID(correct_recall.json()["id"]))
            due_review.due_at = datetime.now(timezone.utc) - timedelta(seconds=1)

        wrong_recall_answer = client.post(
            f"/api/v1/students/me/recall/{correct_recall.json()['id']}/complete",
            headers=student_headers,
            json={"answer": "41", "rating": "easy"},
        )
        assert wrong_recall_answer.status_code == 201, wrong_recall_answer.text
        assert wrong_recall_answer.json()["evidence_result"] == "incorrect"
        assert wrong_recall_answer.json()["self_rating"] == "easy"
        assert wrong_recall_answer.json()["applied_rating"] == "again"
        assert wrong_recall_answer.json()["interval_days"] == 1
        assert "answer_key" not in wrong_recall_answer.json()
        assert "submitted_answer" not in wrong_recall_answer.json()

        duplicate_complete = client.post(
            f"/api/v1/students/me/recall/{correct_recall.json()['id']}/complete",
            headers=student_headers,
            json={"answer": "42", "rating": "good"},
        )
        assert duplicate_complete.status_code == 409

        with client.app.state.session_factory.begin() as db:
            due_review = db.get(RecallReview, uuid.UUID(wrong_recall_answer.json()["id"]))
            due_review.due_at = datetime.now(timezone.utc) - timedelta(seconds=1)

        correct_recall_answer = client.post(
            f"/api/v1/students/me/recall/{wrong_recall_answer.json()['id']}/complete",
            headers=student_headers,
            json={"answer": "42", "rating": "good"},
        )
        assert correct_recall_answer.status_code == 201, correct_recall_answer.text
        assert correct_recall_answer.json()["evidence_result"] == "correct"
        assert correct_recall_answer.json()["applied_rating"] == "good"
        assert correct_recall_answer.json()["question_type"] == "numeric"
        assert correct_recall_answer.json()["interval_days"] == 2
        assert correct_recall_answer.json()["consecutive_successes"] == 1

        teacher_recall_analytics = client.get(
            f"/api/v1/classes/{classroom_id}/recall-analytics",
            headers=teacher_headers,
        )
        assert teacher_recall_analytics.status_code == 200, teacher_recall_analytics.text
        recall_analytics = teacher_recall_analytics.json()
        assert recall_analytics["student_count"] == 1
        assert recall_analytics["due_count"] == 0
        assert recall_analytics["scheduled_count"] == 1
        assert recall_analytics["students"][0]["student_name"] == "Şagird"
        assert recall_analytics["students"][0]["items"][0]["prompt"] == "6 × 7 neçədir?"
        assert recall_analytics["students"][0]["items"][0]["status"] == "scheduled"
        assert "answer_key" not in recall_analytics["students"][0]["items"][0]
        assert "submitted_answer" not in recall_analytics["students"][0]["items"][0]

        student_recall_analytics = client.get(
            f"/api/v1/classes/{classroom_id}/recall-analytics",
            headers=student_headers,
        )
        assert student_recall_analytics.status_code == 403
        outsider_recall_analytics = client.get(
            f"/api/v1/classes/{classroom_id}/recall-analytics",
            headers=outsider_headers,
        )
        assert outsider_recall_analytics.status_code == 403

        from app.services.rahat_ai.recall_retention import purge_expired_recall_reviews_with_factory

        with client.app.state.session_factory.begin() as db:
            expired_at = datetime.now(timezone.utc) - timedelta(days=1)
            db.query(RecallReview).filter(
                RecallReview.snapshot_id == uuid.UUID(snapshot_id),
                (
                    RecallReview.evidence_attempt_id.is_(None)
                    | (RecallReview.evidence_attempt_id != uuid.UUID(first_answer.json()["id"]))
                ),
            ).update(
                {"expires_at": expired_at},
                synchronize_session=False,
            )

        assert purge_expired_recall_reviews_with_factory(
            client.app.state.session_factory
        ) == 3
        with client.app.state.session_factory() as db:
            assert db.query(RecallReview).count() == 1

        deleted_recall = client.delete(
            "/api/v1/students/me/recall",
            headers=student_headers,
        )
        assert deleted_recall.status_code == 200, deleted_recall.text
        assert deleted_recall.json()["deleted_count"] == 1
        assert client.get(
            "/api/v1/students/me/recall",
            headers=student_headers,
        ).json() == []

        history = client.get(
            f"/api/v1/assignments/{assignment_id}/attempts/me",
            headers=student_headers,
        )
        assert history.status_code == 200, history.text
        assert [item["result_status"] for item in history.json()] == [
            "incorrect", "incorrect", "correct"
        ]
        assert [item["attempts_remaining"] for item in history.json()] == [2, 1, 0]
        assert all("submitted_answer" not in item and "answer_key" not in item for item in history.json())

        teacher_history = client.get(
            f"/api/v1/assignments/{assignment_id}/attempts/me",
            headers=teacher_headers,
        )
        assert teacher_history.status_code == 403
        outsider_history = client.get(
            f"/api/v1/assignments/{assignment_id}/attempts/me",
            headers=outsider_headers,
        )
        assert outsider_history.status_code == 403

        exhausted = client.post(
            f"/api/v1/assignments/{assignment_id}/questions/{snapshot_id}/answer",
            headers=student_headers,
            json={"answer": "42"},
        )
        assert exhausted.status_code == 409

        oversized = client.post(
            f"/api/v1/assignments/{assignment_id}/questions/{snapshot_id}/answer",
            headers=student_headers,
            json={"answer": "x" * 2001},
        )
        assert oversized.status_code == 422

        with client.app.state.session_factory.begin() as db:
            attempts = db.query(AnswerAttempt).filter_by(
                snapshot_id=uuid.UUID(snapshot_id)
            ).all()
            assert [row.result_status for row in attempts] == [
                "incorrect", "incorrect", "correct"
            ]
            assert [row.attempt_number for row in attempts] == [1, 2, 3]
            item = db.get(QuestionBankItem, uuid.UUID(question_id))
            item.prompt = "Mənbə sualı dəyişdirildi"
            item.answer_key = {"value": 999}
            snapshot = db.query(AssignmentQuestionSnapshot).filter_by(
                assignment_id=uuid.UUID(assignment_id)
            ).one()
            assert snapshot.snapshot["prompt"] == "6 × 7 neçədir?"
            assert snapshot.snapshot["answer_key"] == {"value": 42}

        learner_view_after_edit = client.get(
            f"/api/v1/assignments/{assignment_id}/questions",
            headers=student_headers,
        )
        assert learner_view_after_edit.status_code == 200
        assert learner_view_after_edit.json()[0]["prompt"] == "6 × 7 neçədir?"

    app.state.db_engine.dispose()
