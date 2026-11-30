import os
from pathlib import Path
import subprocess
import sys

import pytest
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.engine import make_url

from app.db import normalize_database_url


EXPECTED_TABLES = {"users", "classes", "class_members", "assignments", "submissions"}


@pytest.fixture(scope="module")
def migration_test_db_url() -> str:
    base_url = os.getenv("DATABASE_URL")
    if not base_url:
        pytest.skip("DATABASE_URL təyin edilməyib")

    url = make_url(normalize_database_url(base_url))
    test_db_name = "rahat_oyren_test"
    admin_url = url.set(database="postgres")
    target_url = url.set(database=test_db_name)

    admin_engine = create_engine(admin_url, isolation_level="AUTOCOMMIT")
    with admin_engine.connect() as conn:
        exists = conn.execute(
            text("SELECT 1 FROM pg_database WHERE datname = :name"),
            {"name": test_db_name},
        ).scalar()
        if not exists:
            conn.execute(text(f'CREATE DATABASE "{test_db_name}"'))
    admin_engine.dispose()

    target_engine = create_engine(target_url, isolation_level="AUTOCOMMIT")
    with target_engine.connect() as conn:
        conn.execute(text("DROP SCHEMA public CASCADE; CREATE SCHEMA public;"))
    target_engine.dispose()

    return target_url.render_as_string(hide_password=False)


def _run_alembic(args: list[str], db_url: str) -> subprocess.CompletedProcess[str]:
    backend_dir = Path(__file__).resolve().parents[1]
    env = os.environ.copy()
    env["DATABASE_URL"] = db_url
    return subprocess.run(
        [sys.executable, "-m", "alembic", *args],
        cwd=backend_dir,
        env=env,
        capture_output=True,
        text=True,
    )


def test_alembic_upgrade_and_downgrade_cycle(migration_test_db_url: str) -> None:
    upgrade_res = _run_alembic(["upgrade", "head"], migration_test_db_url)
    assert upgrade_res.returncode == 0, upgrade_res.stderr or upgrade_res.stdout

    engine = create_engine(migration_test_db_url)
    inspector = inspect(engine)
    tables_after_upgrade = set(inspector.get_table_names())
    assert EXPECTED_TABLES.issubset(tables_after_upgrade)

    downgrade_res = _run_alembic(["downgrade", "base"], migration_test_db_url)
    assert downgrade_res.returncode == 0, downgrade_res.stderr or downgrade_res.stdout

    inspector_after_down = inspect(engine)
    remaining_tables = set(inspector_after_down.get_table_names()) - {"alembic_version"}
    assert remaining_tables.isdisjoint(EXPECTED_TABLES)

    re_upgrade_res = _run_alembic(["upgrade", "head"], migration_test_db_url)
    assert re_upgrade_res.returncode == 0, re_upgrade_res.stderr or re_upgrade_res.stdout

    engine.dispose()

