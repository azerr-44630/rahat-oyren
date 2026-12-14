from datetime import datetime, timezone

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.db import Base
from app.models import RahatAILearningMemory, RahatAIUsageCounter, User
from app.routers.ai import delete_my_learning_memory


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

            memory = RahatAILearningMemory(
                learner_id=learner.id,
                topics={"fractions": {"status": "developing"}},
                learner_stated_interests=["math"],
            )
            quota = RahatAIUsageCounter(
                learner_id=learner.id,
                usage_date=datetime.now(timezone.utc).date(),
                request_count=25,
            )
            db.add_all([memory, quota])
            db.commit()

            delete_my_learning_memory(current_user=learner, db=db)

            remaining_memory = db.scalar(
                select(RahatAILearningMemory).where(
                    RahatAILearningMemory.learner_id == learner.id
                )
            )
            remaining_quota = db.scalar(
                select(RahatAIUsageCounter).where(
                    RahatAIUsageCounter.learner_id == learner.id,
                    RahatAIUsageCounter.usage_date == datetime.now(timezone.utc).date(),
                )
            )

            assert remaining_memory is None
            assert remaining_quota is not None
            assert remaining_quota.request_count == 25
    finally:
        engine.dispose()
