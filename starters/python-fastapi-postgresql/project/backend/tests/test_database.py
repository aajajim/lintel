from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.exc import IntegrityError, ProgrammingError

from app.adapters.db.items import PostgresDatabase, PostgresItemStore
from app.domain.items import DuplicateItem, Item

NOW = datetime(2026, 1, 1, tzinfo=UTC)


def test_items_are_stored_and_listed_oldest_first(app_database: str) -> None:
    store = PostgresItemStore(PostgresDatabase(app_database))
    newer = Item(uuid4(), "table", NOW + timedelta(seconds=1))
    older = Item(uuid4(), "chair", NOW)
    store.add(newer)
    store.add(older)
    assert store.all() == [older, newer]


def test_a_name_is_stored_once(app_database: str) -> None:
    store = PostgresItemStore(PostgresDatabase(app_database))
    store.add(Item(uuid4(), "chair", NOW))
    with pytest.raises(DuplicateItem):
        store.add(Item(uuid4(), "chair", NOW))
    assert len(store.all()) == 1


def test_the_database_refuses_a_bad_name_on_its_own(app_database: str) -> None:
    with create_engine(app_database).connect() as connection, pytest.raises(IntegrityError):
        connection.execute(text("INSERT INTO items VALUES (gen_random_uuid(), ' a', now())"))


def test_the_application_role_cannot_change_the_schema(app_database: str) -> None:
    for statement in ("DROP TABLE items", "CREATE TABLE other (id int)", "DELETE FROM items"):
        with create_engine(app_database).connect() as connection, pytest.raises(ProgrammingError):
            connection.execute(text(statement))


def test_migrations_apply_reverse_and_apply_again(
    empty_database: str, alembic_config: Config
) -> None:
    engine = create_engine(empty_database)
    command.upgrade(alembic_config, "head")
    assert "items" in inspect(engine).get_table_names()
    command.downgrade(alembic_config, "base")
    assert "items" not in inspect(engine).get_table_names()
    command.upgrade(alembic_config, "head")
    assert "items" in inspect(engine).get_table_names()
    engine.dispose()


def test_models_match_the_migrations(empty_database: str, alembic_config: Config) -> None:
    command.upgrade(alembic_config, "head")
    command.check(alembic_config)  # raises when a migration is missing
