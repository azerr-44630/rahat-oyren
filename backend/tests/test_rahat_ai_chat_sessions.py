from datetime import datetime, timedelta, timezone
import uuid

import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.db import Base
from app.models import RahatAIChatSession, User
from app.routers.ai import (
    _append_chat_session_turn,
    _session_recent_messages,
    create_rahat_ai_chat_session,
    delete_rahat_ai_chat_session,
    read_rahat_ai_chat_session,
)
from app.schemas import RahatAIChatSessionCreate


def _make_db(tmp_path):
    engine = create_engine(f"sqlite+pysqlite:///{tmp_path / 'chat-sessions.sqlite'}")
    Base.metadata.create_all(bind=engine)
    return engine


def _make_student(db, email):
    learner = User(
        email=email,
        password_hash="test-only-hash",
        display_name="Student",
        role="student",
    )
    db.add(learner)
    db.commit()
    db.refresh(learner)
    return learner


def test_chat_session_requires_explicit_storage_confirmation():
    with pytest.raises(Exception):
        RahatAIChatSessionCreate(topic_id="fractions")


def test_chat_session_is_opt_in_owner_scoped_and_deletable(tmp_path):
    engine = _make_db(tmp_path)
    try:
        with Session(engine) as db:
            learner = _make_student(db, "session-owner@example.test")
            other = _make_student(db, "session-other@example.test")
            created = create_rahat_ai_chat_session(
                payload=RahatAIChatSessionCreate(
                    topic_id="  ordinary fractions  ",
                    confirm_persistent_storage=True,
                ),
                current_user=learner,
                db=db,
            )
            assert created.topic_id == "ordinary fractions"
            assert created.messages == []
            assert created.expires_at > created.created_at

            loaded = read_rahat_ai_chat_session(
                session_id=created.session_id,
                current_user=learner,
                db=db,
            )
            assert loaded.session_id == created.session_id

            with pytest.raises(HTTPException) as denied:
                read_rahat_ai_chat_session(
                    session_id=created.session_id,
                    current_user=other,
                    db=db,
                )
            assert denied.value.status_code == 404

            delete_rahat_ai_chat_session(
                session_id=created.session_id,
                current_user=learner,
                db=db,
            )
            assert db.scalar(
                select(RahatAIChatSession).where(
                    RahatAIChatSession.id == created.session_id
                )
            ) is None
    finally:
        engine.dispose()


def test_expired_chat_session_is_removed_and_cannot_be_resumed(tmp_path):
    engine = _make_db(tmp_path)
    try:
        with Session(engine) as db:
            learner = _make_student(db, "session-expired@example.test")
            record = RahatAIChatSession(
                learner_id=learner.id,
                topic_id="fractions",
                messages=[{"role": "user", "content": "Sual"}],
                expires_at=datetime.now(timezone.utc) - timedelta(seconds=1),
            )
            db.add(record)
            db.commit()
            session_id = record.id

            with pytest.raises(HTTPException) as missing:
                read_rahat_ai_chat_session(
                    session_id=session_id,
                    current_user=learner,
                    db=db,
                )
            assert missing.value.status_code == 404
            assert db.scalar(
                select(RahatAIChatSession).where(RahatAIChatSession.id == session_id)
            ) is None
    finally:
        engine.dispose()


def test_session_prompt_uses_only_server_owned_history_and_keeps_last_eight():
    learner_id = uuid.uuid4()
    record = RahatAIChatSession(
        learner_id=learner_id,
        topic_id="fractions",
        messages=[
            {"role": "user", "content": f"student-{index}"}
            for index in range(10)
        ],
        expires_at=datetime.now(timezone.utc) + timedelta(days=1),
    )
    recent = _session_recent_messages(record)
    assert len(recent) == 8
    assert recent[0]["content"] == "student-2"
    assert all(item["role"] != "assistant" for item in recent)


def test_session_turn_append_is_bounded_and_refreshes_retention():
    now = datetime.now(timezone.utc)
    record = RahatAIChatSession(
        learner_id=uuid.uuid4(),
        topic_id="fractions",
        messages=[
            {"role": "user", "content": f"old-{index}"}
            for index in range(80)
        ],
        expires_at=now,
    )
    _append_chat_session_turn(record, "  3 × 4 neçədir? ", "12", now=now)
    assert len(record.messages) == 80
    assert record.messages[-2] == {"role": "user", "content": "3 × 4 neçədir?"}
    assert record.messages[-1] == {"role": "assistant", "content": "12"}
    assert record.last_activity_at == now
    assert record.expires_at == now + timedelta(days=30)


def test_safeguarding_interrupt_turn_remains_in_trusted_session_context():
    from app.routers.ai import _session_risk_messages

    now = datetime.now(timezone.utc)
    record = RahatAIChatSession(
        learner_id=uuid.uuid4(),
        topic_id="fractions",
        messages=[],
        expires_at=now + timedelta(days=1),
    )
    _append_chat_session_turn(
        record,
        "Özümə zərər vermək istəyirəm.",
        "Bunu mənimlə bölüşdüyün üçün sağ ol. Güvəndiyin böyüklə danış.",
        now=now,
    )

    trusted_turns = _session_risk_messages(record)
    assert trusted_turns == [
        {"role": "user", "content": "Özümə zərər vermək istəyirəm."}
    ]
