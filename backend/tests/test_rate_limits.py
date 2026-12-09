from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import create_engine, select, update
from sqlalchemy.orm import Session

from app.db import Base
from app.models import AuthRateLimitBucket
from app.rate_limit import _bucket_key, consume_rate_limit


@pytest.fixture()
def rate_limit_db(tmp_path):
    engine = create_engine(f"sqlite+pysqlite:///{tmp_path / 'rate-limit.sqlite'}")
    Base.metadata.create_all(bind=engine)
    with Session(engine) as db:
        yield db
    engine.dispose()


def test_database_rate_limit_is_atomic_and_resets_expired_window(rate_limit_db):
    assert consume_rate_limit(
        rate_limit_db,
        scope="login",
        identity="person@example.test",
        limit=2,
        window_seconds=60,
    )
    assert consume_rate_limit(
        rate_limit_db,
        scope="login",
        identity="person@example.test",
        limit=2,
        window_seconds=60,
    )
    assert not consume_rate_limit(
        rate_limit_db,
        scope="login",
        identity="person@example.test",
        limit=2,
        window_seconds=60,
    )

    key = _bucket_key("login", "person@example.test")
    stored = rate_limit_db.scalar(
        select(AuthRateLimitBucket).where(AuthRateLimitBucket.bucket_key == key)
    )
    assert stored is not None
    assert "person@example.test" not in stored.bucket_key

    rate_limit_db.execute(
        update(AuthRateLimitBucket)
        .where(AuthRateLimitBucket.bucket_key == key)
        .values(window_started_at=datetime.now(timezone.utc) - timedelta(minutes=2))
    )
    rate_limit_db.commit()

    assert consume_rate_limit(
        rate_limit_db,
        scope="login",
        identity="person@example.test",
        limit=2,
        window_seconds=60,
    )


@pytest.mark.parametrize(
    "kwargs",
    [
        {"scope": "", "identity": "x", "limit": 1, "window_seconds": 10},
        {"scope": "login", "identity": "", "limit": 1, "window_seconds": 10},
        {"scope": "login", "identity": "x", "limit": 0, "window_seconds": 10},
        {"scope": "login", "identity": "x", "limit": 1, "window_seconds": 0},
    ],
)
def test_invalid_rate_limit_configuration_is_rejected(rate_limit_db, kwargs):
    with pytest.raises(ValueError):
        consume_rate_limit(rate_limit_db, **kwargs)
