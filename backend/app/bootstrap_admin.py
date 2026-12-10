"""One-time, server-side creation of the first platform administrator.

Run explicitly with: python -m app.bootstrap_admin
This module is never invoked during application startup and exposes no HTTP route.
"""
from __future__ import annotations

import os
import sys

from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.db import create_db_engine, create_session_factory
from app.deps import hash_password
from app.models import User


ADVISORY_LOCK_KEY = 7_241_106_203


def create_first_admin(db: Session, *, email: str, secret: str) -> User:
    """Create the first admin exactly once inside the caller's transaction."""
    normalized_email = email.strip().lower()
    if not normalized_email or len(normalized_email) > 255 or "@" not in normalized_email:
        raise ValueError("BOOTSTRAP_ADMIN_EMAIL etibarlı e-poçt ünvanı olmalıdır")
    if len(secret) < 16 or len(secret) > 128:
        raise ValueError("BOOTSTRAP_ADMIN_SECRET 16–128 simvol olmalıdır")

    if db.get_bind().dialect.name == "postgresql":
        # Serialize concurrent bootstrap attempts, including when users is empty.
        db.execute(text("SELECT pg_advisory_xact_lock(:key)"), {"key": ADVISORY_LOCK_KEY})

    existing_admin = db.scalar(select(User.id).where(User.role == "admin").limit(1))
    if existing_admin is not None:
        raise RuntimeError("İlkin admin artıq mövcuddur; bootstrap təkrar icra edilə bilməz")

    existing_email = db.scalar(select(User.id).where(User.email == normalized_email))
    if existing_email is not None:
        raise RuntimeError("Bu e-poçt artıq istifadə olunur; admin hesabı yaradılmadı")

    user = User(
        email=normalized_email,
        display_name="Platform Administrator",
        role="admin",
        password_hash=hash_password(secret),
        email_verified=True,
        is_active=True,
    )
    db.add(user)
    db.flush()
    return user


def main() -> int:
    database_url = (os.getenv("DATABASE_URL") or "").strip()
    email = (os.getenv("BOOTSTRAP_ADMIN_EMAIL") or "").strip()
    secret = os.getenv("BOOTSTRAP_ADMIN_SECRET") or ""

    if not database_url or not email or not secret:
        print(
            "DATABASE_URL, BOOTSTRAP_ADMIN_EMAIL və BOOTSTRAP_ADMIN_SECRET tələb olunur.",
            file=sys.stderr,
        )
        return 2

    engine = create_db_engine(database_url)
    session_factory = create_session_factory(engine)
    try:
        with session_factory.begin() as db:
            admin = create_first_admin(db, email=email, secret=secret)
        print(f"İlkin admin yaradıldı: {admin.email}")
        return 0
    except Exception as exc:
        print(f"İlkin admin yaradılmadı: {exc}", file=sys.stderr)
        return 1
    finally:
        # Do not retain the bootstrap credential in this process after the attempt.
        os.environ.pop("BOOTSTRAP_ADMIN_SECRET", None)
        engine.dispose()


if __name__ == "__main__":
    raise SystemExit(main())
