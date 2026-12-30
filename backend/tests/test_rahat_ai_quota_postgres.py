"""Real PostgreSQL race tests for request-idempotent AI quota accounting."""
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace
import os
import threading
import time
import uuid

import pytest
from sqlalchemy import MetaData, create_engine, select, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from app.db import normalize_database_url
from app.models import RahatAIQuotaLedger, RahatAIUsageCounter, User
from app.services.rahat_ai.quota_ledger import (
    DuplicateQuotaRequest,
    QuotaLimitExceeded,
    commit_quota_reservation,
    refund_quota_reservation,
    reserve_daily_quota,
)


@pytest.fixture()
def quota_postgres_engine():
    raw_url = os.getenv("DATABASE_URL")
    if not raw_url:
        pytest.skip("PostgreSQL concurrency tests require DATABASE_URL")
    url = make_url(normalize_database_url(raw_url))
    if (url.host or "").lower() not in {"localhost", "127.0.0.1", "::1"}:
        pytest.skip("Quota race tests only run against a local disposable PostgreSQL service")

    admin_engine = create_engine(url, pool_pre_ping=True, pool_size=40, max_overflow=0)
    schema = f"quota_it_{uuid.uuid4().hex[:12]}"
    with admin_engine.begin() as connection:
        connection.execute(text(f'CREATE SCHEMA "{schema}"'))

    scoped_engine = admin_engine.execution_options(
        schema_translate_map={None: schema}
    )
    metadata = MetaData()
    for table_name in ("users", "rahat_ai_usage_counters", "rahat_ai_quota_ledger"):
        User.metadata.tables[table_name].to_metadata(metadata)
    metadata.create_all(scoped_engine)

    try:
        yield scoped_engine
    finally:
        with admin_engine.begin() as connection:
            connection.execute(text(f'DROP SCHEMA IF EXISTS "{schema}" CASCADE'))
        admin_engine.dispose()


def _create_learner(engine) -> SimpleNamespace:
    with Session(engine) as db:
        learner = User(
            email=f"quota-race-{uuid.uuid4().hex}@example.test",
            display_name="Quota Race Learner",
            role="student",
            password_hash="test-only-hash",
        )
        db.add(learner)
        db.commit()
        learner_id = learner.id
        return SimpleNamespace(id=learner_id)


def test_postgres_40_parallel_reservations_enforce_daily_limit(quota_postgres_engine):
    learner = _create_learner(quota_postgres_engine)

    def reserve(index: int):
        with Session(quota_postgres_engine) as db:
            try:
                reserve_daily_quota(db, learner, 25, f"parallel-{index}")
                return "reserved"
            except QuotaLimitExceeded:
                return "limited"

    with ThreadPoolExecutor(max_workers=40) as pool:
        outcomes = list(pool.map(reserve, range(40)))

    assert outcomes.count("reserved") == 25
    assert outcomes.count("limited") == 15
    with Session(quota_postgres_engine) as db:
        counter = db.scalar(
            select(RahatAIUsageCounter).where(
                RahatAIUsageCounter.learner_id == learner.id
            )
        )
        ledgers = db.scalars(
            select(RahatAIQuotaLedger).where(
                RahatAIQuotaLedger.learner_id == learner.id
            )
        ).all()
        assert counter.request_count == 25
        assert len(ledgers) == 25
        assert all(row.status == "reserved" for row in ledgers)


def test_postgres_same_idempotency_key_parallel_requests_charge_once(quota_postgres_engine):
    learner = _create_learner(quota_postgres_engine)
    barrier = threading.Barrier(12)

    def reserve(_index: int):
        with Session(quota_postgres_engine) as db:
            barrier.wait(timeout=5)
            try:
                row = reserve_daily_quota(db, learner, 25, "one-retried-request")
                return ("created", row.request_id)
            except DuplicateQuotaRequest as exc:
                return ("duplicate", exc.request_id)

    with ThreadPoolExecutor(max_workers=12) as pool:
        outcomes = list(pool.map(reserve, range(12)))

    assert sum(kind == "created" for kind, _ in outcomes) == 1
    assert len({request_id for _, request_id in outcomes}) == 1
    with Session(quota_postgres_engine) as db:
        counter = db.scalar(
            select(RahatAIUsageCounter).where(
                RahatAIUsageCounter.learner_id == learner.id
            )
        )
        assert counter.request_count == 1


def test_postgres_parallel_commit_and_refund_have_one_terminal_transition(quota_postgres_engine):
    learner = _create_learner(quota_postgres_engine)
    with Session(quota_postgres_engine) as db:
        reservation = reserve_daily_quota(db, learner, 25, "commit-refund-race")

    barrier = threading.Barrier(2)

    def transition(operation: str):
        with Session(quota_postgres_engine) as db:
            barrier.wait(timeout=5)
            if operation == "commit":
                return commit_quota_reservation(db, reservation.request_id)
            return refund_quota_reservation(db, reservation.request_id)

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(transition, ("commit", "refund")))

    assert sorted(results) == [False, True]
    with Session(quota_postgres_engine) as db:
        ledger = db.scalar(
            select(RahatAIQuotaLedger).where(
                RahatAIQuotaLedger.request_id == reservation.request_id
            )
        )
        counter = db.scalar(
            select(RahatAIUsageCounter).where(
                RahatAIUsageCounter.learner_id == learner.id
            )
        )
        assert ledger.status in {"committed", "refunded"}
        assert counter.request_count == (1 if ledger.status == "committed" else 0)
        assert counter.request_count >= 0


def test_postgres_lock_timeout_bounds_waiting_quota_worker(quota_postgres_engine):
    learner = _create_learner(quota_postgres_engine)
    with Session(quota_postgres_engine) as db:
        reserve_daily_quota(db, learner, 25, "lock-owner-reservation")

    lock_holder = Session(quota_postgres_engine)
    try:
        lock_holder.execute(
            select(RahatAIUsageCounter)
            .where(RahatAIUsageCounter.learner_id == learner.id)
            .with_for_update()
        ).scalar_one()

        started = time.monotonic()
        with Session(quota_postgres_engine) as contender:
            with pytest.raises(OperationalError):
                reserve_daily_quota(
                    contender, learner, 25, "lock-contender-reservation"
                )
        elapsed = time.monotonic() - started
        assert 1.0 <= elapsed < 4.0
    finally:
        lock_holder.rollback()
        lock_holder.close()

    with Session(quota_postgres_engine) as db:
        reservation = reserve_daily_quota(
            db, learner, 25, "lock-contender-reservation"
        )
        assert reservation.status == "reserved"
