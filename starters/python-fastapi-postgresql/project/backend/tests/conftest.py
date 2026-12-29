"""A fresh, migrated database per test, on the engine `tools/check.py` starts."""

from __future__ import annotations

import os
from collections.abc import Iterator
from pathlib import Path
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, make_url, text

BACKEND = Path(__file__).resolve().parent.parent


@pytest.fixture
def empty_database(monkeypatch: pytest.MonkeyPatch) -> Iterator[str]:
    """The owner's URL of a database that has no table."""
    server = make_url(os.environ["TEST_DATABASE_URL"])
    name = f"test_{uuid4().hex}"
    admin = create_engine(server, isolation_level="AUTOCOMMIT")
    with admin.connect() as connection:
        connection.execute(text(f"CREATE DATABASE {name}"))
    url = server.set(database=name).render_as_string(hide_password=False)
    monkeypatch.setenv("MIGRATION_DATABASE_URL", url)
    yield url
    with admin.connect() as connection:
        connection.execute(text(f"DROP DATABASE {name} WITH (FORCE)"))
    admin.dispose()


@pytest.fixture
def alembic_config() -> Config:
    return Config(BACKEND / "alembic.ini")


@pytest.fixture
def app_database(empty_database: str, alembic_config: Config) -> str:
    """The application role's URL of a migrated database."""
    command.upgrade(alembic_config, "head")
    url = make_url(empty_database).set(username="app", password=os.environ["TEST_APP_DB_PASSWORD"])
    return url.render_as_string(hide_password=False)
