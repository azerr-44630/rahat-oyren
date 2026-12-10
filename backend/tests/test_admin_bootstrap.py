from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

import app.models  # noqa: F401
from app.bootstrap_admin import create_first_admin
from app.db import Base
from app.deps import verify_password
from app.models import User


def _database(tmp_path):
    engine = create_engine(f"sqlite+pysqlite:///{tmp_path / 'bootstrap.sqlite'}")
    Base.metadata.create_all(bind=engine)
    return engine


def test_bootstrap_creates_one_verified_admin_with_argon2_hash(tmp_path):
    engine = _database(tmp_path)
    try:
        with Session(engine) as db, db.begin():
            admin = create_first_admin(
                db,
                email="  OWNER@RAHAT.AZ ",
                secret="StrongBootstrapSecret123!",
            )
            admin_id = admin.id

        with Session(engine) as db:
            saved = db.get(User, admin_id)
            assert saved is not None
            assert saved.email == "owner@rahat.az"
            assert saved.role == "admin"
            assert saved.email_verified is True
            assert saved.is_active is True
            assert saved.password_hash != "StrongBootstrapSecret123!"
            assert verify_password("StrongBootstrapSecret123!", saved.password_hash)
    finally:
        engine.dispose()


def test_bootstrap_refuses_a_second_admin(tmp_path):
    engine = _database(tmp_path)
    try:
        with Session(engine) as db, db.begin():
            create_first_admin(
                db,
                email="owner@rahat.az",
                secret="StrongBootstrapSecret123!",
            )

        with Session(engine) as db, db.begin():
            try:
                create_first_admin(
                    db,
                    email="second@rahat.az",
                    secret="AnotherStrongSecret123!",
                )
            except RuntimeError as exc:
                assert "artıq mövcuddur" in str(exc)
            else:
                raise AssertionError("A second platform admin must be rejected")
    finally:
        engine.dispose()


def test_bootstrap_refuses_an_existing_email(tmp_path):
    engine = _database(tmp_path)
    try:
        with Session(engine) as db, db.begin():
            db.add(
                User(
                    email="used@rahat.az",
                    display_name="Existing Student",
                    role="student",
                    password_hash="not-used-in-this-test",
                    email_verified=True,
                    is_active=True,
                )
            )

        with Session(engine) as db, db.begin():
            try:
                create_first_admin(
                    db,
                    email="USED@RAHAT.AZ",
                    secret="StrongBootstrapSecret123!",
                )
            except RuntimeError as exc:
                assert "artıq istifadə olunur" in str(exc)
            else:
                raise AssertionError("An existing account must not be promoted")
    finally:
        engine.dispose()


def test_bootstrap_rejects_weak_secret(tmp_path):
    engine = _database(tmp_path)
    try:
        with Session(engine) as db, db.begin():
            try:
                create_first_admin(db, email="owner@rahat.az", secret="short")
            except ValueError as exc:
                assert "16–128" in str(exc)
            else:
                raise AssertionError("A weak bootstrap secret must be rejected")
    finally:
        engine.dispose()
