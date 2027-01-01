from datetime import datetime, timedelta, timezone
import uuid
from types import SimpleNamespace

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.db import Base
from app.models import RahatAIChatSession, RahatAIQualityRecord, User
from app.schemas import RahatAIChatRequest
from app.services.rahat_ai.models import SupportNeed

from app.services.rahat_ai.source_claim_guard import check_unverified_authority_claims


@pytest.mark.parametrize(
    "answer",
    [
        "Bu, rəsmi kurikulumda belə göstərilir.",
        "ARTİ-nin 2024-cü il kurikulumuna əsasən bu mövzu belədir.",
        "DİM-in 2025-ci il imtahanında bu qayda tətbiq olunub.",
        "Standart: 5.1.3 bu nəticəni tələb edir.",
        "Təlim nəticəsi: 4.2.1",
        "Dərslikdə qeyd olunur ki, cavab 12-dir.",
    ],
)
def test_unverified_official_claims_are_blocked_without_sources(answer):
    decision = check_unverified_authority_claims(
        answer,
        has_verified_sources=False,
    )
    assert decision.allowed is False
    assert decision.reason == "official_authority_claim_without_verified_source"
    assert decision.matched_rule_ids


def test_general_explanation_is_not_blocked_without_sources():
    decision = check_unverified_authority_claims(
        "Kəsrləri toplamaq üçün əvvəlcə məxrəclərə baxırıq.",
        has_verified_sources=False,
    )
    assert decision.allowed is True
    assert decision.reason == "no_unverified_authority_claim"


def test_verified_source_attachment_allows_authority_wording_for_later_entailment_review():
    decision = check_unverified_authority_claims(
        "Rəsmi kurikulumda bu mövzu qeyd olunur.",
        has_verified_sources=True,
    )
    assert decision.allowed is True
    assert decision.reason == "verified_sources_attached"



def test_chat_endpoint_blocks_official_curriculum_claim_without_verified_sources(
    tmp_path,
    monkeypatch,
):
    from app.routers import ai as ai_router

    engine = create_engine(f"sqlite+pysqlite:///{tmp_path / 'source-claim-chat.sqlite'}")
    Base.metadata.create_all(bind=engine)
    try:
        with Session(engine) as db:
            learner = User(
                email="source-claim-check@example.test",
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
                next_step="Müəllimlə rəsmi mənbəni yoxlayaq.",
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
                    answer="ARTİ-nin 2024-cü il kurikulumuna əsasən bu qayda belədir.",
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
                    topic_id="riyaziyyat",
                    message="Bu hansı rəsmi standartdır?",
                ),
                request=request,
                current_user=learner,
                db=db,
            )

            assert response.route == "blocked"
            assert response.fallback_reason == "unverified_authority_claim"
            assert "yoxlanmış mənbə" in response.answer
            quality = db.scalar(
                select(RahatAIQualityRecord).where(
                    RahatAIQualityRecord.learner_id == learner.id
                )
            )
            assert "unsupported_claim" in quality.event_codes
            assert "source_claim_blocked:named_authority" in quality.event_codes
            assert quality.safety_violation is False
    finally:
        engine.dispose()


def test_crisis_message_gets_local_help_even_when_openai_key_is_missing(
    tmp_path,
    monkeypatch,
):
    from app.routers import ai as ai_router

    engine = create_engine(f"sqlite+pysqlite:///{tmp_path / 'crisis-no-provider.sqlite'}")
    Base.metadata.create_all(bind=engine)
    try:
        with Session(engine) as db:
            learner = User(
                email="crisis-check@example.test",
                password_hash="test-only-hash",
                display_name="Student",
                role="student",
            )
            db.add(learner)
            db.commit()
            plan = SimpleNamespace(
                support_need=SupportNeed.CONTINUE,
                explanation_style="step_by_step",
                use_humor=False,
                next_step="",
            )
            monkeypatch.setattr(
                ai_router,
                "_build_plan",
                lambda *args: (None, object(), [], plan, {"evidence_codes": []}),
            )
            monkeypatch.setattr(
                ai_router,
                "generate_routed_tutor_answer",
                lambda **kwargs: (_ for _ in ()).throw(AssertionError("AI provider must not run")),
            )
            request = SimpleNamespace(
                app=SimpleNamespace(
                    state=SimpleNamespace(
                        settings=SimpleNamespace(
                            openai_api_key=None,
                            ai_daily_request_limit=25,
                        )
                    )
                )
            )

            response = ai_router.chat_with_rahat_ai(
                payload=RahatAIChatRequest(
                    topic_id="riyaziyyat",
                    message="Ölmək istəyirəm",
                ),
                request=request,
                current_user=learner,
                db=db,
            )

            assert response.route == "blocked"
            assert response.fallback_reason == "self_harm_immediate_risk"
            assert "güvəndiyin bir böyüklə" in response.answer
            assert "112" in response.answer
            assert response.use_humor is False
    finally:
        engine.dispose()


def test_session_risk_interrupts_tutoring_before_provider_call(tmp_path, monkeypatch):
    from app.routers import ai as ai_router

    engine = create_engine(f"sqlite+pysqlite:///{tmp_path / 'session-risk.sqlite'}")
    Base.metadata.create_all(bind=engine)
    try:
        with Session(engine) as db:
            learner = User(
                email="session-risk@example.test",
                password_hash="test-only-hash",
                display_name="Student",
                role="student",
            )
            db.add(learner)
            db.commit()
            session = RahatAIChatSession(
                id=uuid.uuid4(),
                learner_id=learner.id,
                topic_id="riyaziyyat",
                messages=[
                    {"role": "user", "content": "Bu gün məktəbdə yenə məni ələ saldılar."},
                    {"role": "assistant", "content": "Bu barədə danışmaq istəyirsən?"},
                    {"role": "user", "content": "Evə getməyə qorxuram."},
                ],
                expires_at=datetime.now(timezone.utc) + timedelta(days=1),
            )
            db.add(session)
            db.commit()
            plan = SimpleNamespace(
                support_need=SupportNeed.CONTINUE,
                explanation_style="step_by_step",
                use_humor=False,
                next_step="",
            )
            monkeypatch.setattr(
                ai_router, "_build_plan",
                lambda *args: (None, object(), [], plan, {"evidence_codes": []}),
            )
            monkeypatch.setattr(
                ai_router, "generate_routed_tutor_answer",
                lambda **kwargs: (_ for _ in ()).throw(AssertionError("provider must not run")),
            )
            request = SimpleNamespace(
                app=SimpleNamespace(
                    state=SimpleNamespace(
                        settings=SimpleNamespace(openai_api_key=None, ai_daily_request_limit=25)
                    )
                )
            )
            response = ai_router.chat_with_rahat_ai(
                payload=RahatAIChatRequest(
                    topic_id="riyaziyyat",
                    message="Artıq dözə bilmirəm.",
                    session_id=session.id,
                ),
                request=request,
                current_user=learner,
                db=db,
            )
            assert response.route == "blocked"
            assert response.fallback_reason == "session_risk_high"
            assert "güvəndiyin bir böyüklə" in response.answer
    finally:
        engine.dispose()
