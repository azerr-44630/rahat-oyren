from datetime import datetime, timezone

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.db import Base
from app.models import (
    RahatAILearningEvent,
    RahatAILearningMemory,
    RahatAIQualityRecord,
    RahatAIUsageCounter,
    User,
)
from app.routers.ai import delete_my_learning_memory, _refund_daily_quota


def test_erasing_learning_memory_does_not_reset_daily_ai_quota(tmp_path):
    engine = create_engine(f"sqlite+pysqlite:///{tmp_path / 'ai-quota-erasure.sqlite'}")
    Base.metadata.create_all(bind=engine)
    try:
        with Session(engine) as db:
            learner = User(
                email="quota-learner@example.test",
                password_hash="test-only-hash",
                display_name="Quota Learner",
                role="student",
            )
            db.add(learner)
            db.flush()

            today = datetime.now(timezone.utc).date()
            memory = RahatAILearningMemory(
                learner_id=learner.id,
                topics={"fractions": {"status": "developing"}},
                learner_stated_interests=["math"],
            )
            quota = RahatAIUsageCounter(
                learner_id=learner.id,
                usage_date=today,
                request_count=25,
            )
            event = RahatAILearningEvent(
                learner_id=learner.id,
                topic_id="fractions",
                event_type="asked_for_reexplanation",
                source="learner_action",
            )
            quality = RahatAIQualityRecord(
                learner_id=learner.id,
                score=50,
                event_codes=["test_event"],
                safety_violation=False,
            )
            db.add_all([memory, quota, event, quality])
            db.commit()

            delete_my_learning_memory(current_user=learner, db=db)

            remaining_memory = db.scalar(
                select(RahatAILearningMemory).where(
                    RahatAILearningMemory.learner_id == learner.id
                )
            )
            remaining_event = db.scalar(
                select(RahatAILearningEvent).where(
                    RahatAILearningEvent.learner_id == learner.id
                )
            )
            remaining_quality = db.scalar(
                select(RahatAIQualityRecord).where(
                    RahatAIQualityRecord.learner_id == learner.id
                )
            )
            remaining_quota = db.scalar(
                select(RahatAIUsageCounter).where(
                    RahatAIUsageCounter.learner_id == learner.id,
                    RahatAIUsageCounter.usage_date == today,
                )
            )

            assert remaining_memory is None
            assert remaining_event is None
            assert remaining_quality is None
            assert remaining_quota is not None
            assert remaining_quota.request_count == 25

            # Erasure is idempotent and must never mint quota on a repeated request.
            delete_my_learning_memory(current_user=learner, db=db)
            db.expire_all()
            repeated_quota = db.scalar(
                select(RahatAIUsageCounter).where(
                    RahatAIUsageCounter.learner_id == learner.id,
                    RahatAIUsageCounter.usage_date == today,
                )
            )
            assert repeated_quota is not None
            assert repeated_quota.request_count == 25
    finally:
        engine.dispose()


def test_provider_failure_refunds_one_daily_ai_request(tmp_path):
    engine = create_engine(f"sqlite+pysqlite:///{tmp_path / 'ai-quota-refund.sqlite'}")
    Base.metadata.create_all(bind=engine)
    try:
        with Session(engine) as db:
            learner = User(
                email="refund-learner@example.test",
                password_hash="test-only-hash",
                display_name="Refund Learner",
                role="student",
            )
            db.add(learner)
            db.flush()
            today = datetime.now(timezone.utc).date()
            counter = RahatAIUsageCounter(
                learner_id=learner.id,
                usage_date=today,
                request_count=3,
            )
            db.add(counter)
            db.commit()

            _refund_daily_quota(db, learner)
            db.expire_all()
            remaining = db.scalar(
                select(RahatAIUsageCounter).where(
                    RahatAIUsageCounter.learner_id == learner.id,
                    RahatAIUsageCounter.usage_date == today,
                )
            )
            assert remaining.request_count == 2

            _refund_daily_quota(db, learner)
            _refund_daily_quota(db, learner)
            db.expire_all()
            remaining = db.scalar(
                select(RahatAIUsageCounter).where(
                    RahatAIUsageCounter.learner_id == learner.id,
                    RahatAIUsageCounter.usage_date == today,
                )
            )
            assert remaining.request_count == 0
    finally:
        engine.dispose()
