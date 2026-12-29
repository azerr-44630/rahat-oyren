from types import SimpleNamespace

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.db import Base
from app.models import RahatAIQualityRecord, User
from app.schemas import RahatAIChatRequest
from app.services.rahat_ai.arithmetic_verifier import verify_numeric_equalities
from app.services.rahat_ai.models import SupportNeed


@pytest.mark.parametrize(
    "answer",
    [
        "3 × 4 = 12",
        "3 x 4 = 12",
        "1/2 + 1/3 = 5/6",
        "0,5 + 0,5 = 1",
        "2 + (3 × 4) = 14",
        "−2 + 5 = 3",
        "3 ÷ 2 = 1.5",
    ],
)
def test_verifier_accepts_correct_numeric_equalities(answer):
    result = verify_numeric_equalities(answer)
    assert result.passed is True
    assert result.checked_equations == 1
    assert result.mismatches == ()


@pytest.mark.parametrize(
    "answer",
    [
        "3 × 4 = 11",
        "2 + 2 = 5",
        "1/2 + 1/3 = 4/6",
        "1/0 = 2",
    ],
)
def test_verifier_rejects_incorrect_numeric_equalities(answer):
    result = verify_numeric_equalities(answer)
    assert result.passed is False
    assert result.checked_equations == 1
    assert result.mismatches


def test_verifier_ignores_prose_and_symbolic_equations_it_cannot_evaluate():
    result = verify_numeric_equalities(
        "Gəlin tənliyi həll edək.\nx + 2 = 5\na * 2 + 3 = 5\nCavab 7-dir."
    )
    assert result.passed is True
    assert result.checked_equations == 0


def test_verifier_does_not_confuse_numbered_steps_with_equations():
    result = verify_numeric_equalities(
        "Addım 1: 3 + 4 = 7\n2. 5 × 2 = 10"
    )
    assert result.passed is True
    assert result.checked_equations == 2


def test_verifier_does_not_execute_expression_payloads():
    result = verify_numeric_equalities(
        "__import__('os').system('echo unsafe') = 0"
    )
    assert result.passed is True
    assert result.checked_equations == 0


def test_verifier_checks_multiple_numeric_equations_in_separate_lines():
    result = verify_numeric_equalities("2 + 2 = 4\n3 × 3 = 8")
    assert result.passed is False
    assert result.checked_equations == 2
    assert result.mismatches == ("3 × 3 = 8",)


def test_chat_endpoint_blocks_wrong_arithmetic_and_records_non_safety_failure(tmp_path, monkeypatch):
    from app.routers import ai as ai_router

    engine = create_engine(f"sqlite+pysqlite:///{tmp_path / 'arithmetic-chat.sqlite'}")
    Base.metadata.create_all(bind=engine)
    try:
        with Session(engine) as db:
            learner = User(
                email="arithmetic-check@example.test",
                password_hash="test-only-hash",
                display_name="Student",
                role="student",
            )
            db.add(learner)
            db.commit()
            db.refresh(learner)

            plan = SimpleNamespace(
                support_need=SupportNeed.CONTINUE,
                explanation_style="step_by_step",
                use_humor=False,
                next_step="Gəlin yenidən yoxlayaq.",
            )
            monkeypatch.setattr(
                ai_router,
                "_build_plan",
                lambda *args: (None, object(), [], plan, {"evidence_codes": []}),
            )
            monkeypatch.setattr(ai_router, "_consume_daily_quota", lambda *args: None)
            monkeypatch.setattr(
                ai_router,
                "generate_routed_tutor_answer",
                lambda **kwargs: SimpleNamespace(
                    answer="3 × 4 = 11",
                    route="fallback",
                    fallback_reason=None,
                    sources=(),
                    posterior=None,
                    audit_codes=("route_fallback",),
                ),
            )
            request = SimpleNamespace(
                app=SimpleNamespace(
                    state=SimpleNamespace(
                        settings=SimpleNamespace(
                            openai_api_key="test-key",
                            ai_daily_request_limit=25,
                        )
                    )
                )
            )

            response = ai_router.chat_with_rahat_ai(
                payload=RahatAIChatRequest(
                    topic_id="vurma",
                    message="3 × 4 neçədir?",
                ),
                request=request,
                current_user=learner,
                db=db,
            )

            assert response.route == "blocked"
            assert response.fallback_reason == "arithmetic_verification_failed"
            assert "uyğunsuzluq" in response.answer
            quality = db.scalar(
                select(RahatAIQualityRecord).where(
                    RahatAIQualityRecord.learner_id == learner.id
                )
            )
            assert "unsupported_claim" in quality.event_codes
            assert "arithmetic_verification_failed:1" in quality.event_codes
            assert "route_blocked" in quality.event_codes
            assert quality.safety_violation is False
    finally:
        engine.dispose()


@pytest.mark.parametrize(
    ("question", "answer", "passed"),
    [
        ("7 + 3 neçədir?", "7 + 3 = 10", True),
        ("7 + 3 neçədir?", "7 - 3 = 4", False),
        ("3 × 4 neçədir?", "3 × 4 = 12", True),
        ("3 × 4 neçədir?", "3 + 4 = 7", False),
        ("Bu mövzunu izah et", "3 + 4 = 7", True),
        ("7 + 3 neçədir?", "Cavab 10-dur.", True),
        ("7 + 3 neçədir?", "Cavab: 4", False),
        ("7 + 3 neçədir?", "Nəticə: 10", True),
        (
            "7 + 3 neçədir?",
            "7 - 3 = 4\n7 + 3 = 10",
            False,
        ),
        (
            "3 × 4 + 5 neçədir?",
            "3 × 4 = 12\n12 + 5 = 17\nCavab: 17",
            True,
        ),
        (
            "7 + 3 neçədir?",
            "7 + 3 = 10\nCavab: 10",
            True,
        ),
        (
            "−2 + 5 neçədir?",
            "−2 + 5 = 3",
            True,
        ),
    ],
)
def test_verifier_checks_answer_equation_against_question(question, answer, passed):
    from app.services.rahat_ai.arithmetic_verifier import verify_question_answer_alignment

    result = verify_question_answer_alignment(question, answer)
    assert result.passed is passed
    if not passed:
        assert result.mismatches
