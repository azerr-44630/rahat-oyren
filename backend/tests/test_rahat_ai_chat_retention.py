from datetime import datetime, timedelta, timezone

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker

from app.db import Base
from app.models import RahatAIChatSession, User
from app.services.rahat_ai.chat_retention import (
    purge_expired_chat_sessions,
    purge_expired_chat_sessions_with_factory,
)


def test_retention_sweep_deletes_expired_sessions_and_keeps_active_ones(tmp_path):
    engine = create_engine(f"sqlite+pysqlite:///{tmp_path / 'chat-retention.sqlite'}")
    Base.metadata.create_all(bind=engine)
    try:
        with Session(engine) as db:
            learner = User(
                email="retention@example.test",
                password_hash="test-only-hash",
                display_name="Student",
                role="student",
            )
            db.add(learner)
            db.flush()
            now = datetime.now(timezone.utc)
            expired = RahatAIChatSession(
                learner_id=learner.id,
                topic_id="fractions",
                messages=[{"role": "user", "content": "old"}],
                expires_at=now - timedelta(seconds=1),
            )
            active = RahatAIChatSession(
                learner_id=learner.id,
                topic_id="multiplication",
                messages=[{"role": "user", "content": "current"}],
                expires_at=now + timedelta(days=1),
            )
            db.add_all([expired, active])
            db.commit()
            expired_id = expired.id
            active_id = active.id

            deleted = purge_expired_chat_sessions(db, now=now)
            db.commit()

            assert deleted == 1
            assert db.scalar(
                select(RahatAIChatSession).where(RahatAIChatSession.id == expired_id)
            ) is None
            assert db.scalar(
                select(RahatAIChatSession).where(RahatAIChatSession.id == active_id)
            ) is not None
    finally:
        engine.dispose()


def test_retention_sweep_session_factory_commits_deletions(tmp_path):
    engine = create_engine(f"sqlite+pysqlite:///{tmp_path / 'chat-retention-factory.sqlite'}")
    Base.metadata.create_all(bind=engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    try:
        with factory() as db:
            learner = User(
                email="retention-factory@example.test",
                password_hash="test-only-hash",
                display_name="Student",
                role="student",
            )
            db.add(learner)
            db.flush()
            record = RahatAIChatSession(
                learner_id=learner.id,
                topic_id="fractions",
                messages=[],
                expires_at=datetime.now(timezone.utc) - timedelta(seconds=1),
            )
            db.add(record)
            db.commit()
            record_id = record.id

        assert purge_expired_chat_sessions_with_factory(factory) == 1
        with factory() as db:
            assert db.get(RahatAIChatSession, record_id) is None
    finally:
        engine.dispose()
