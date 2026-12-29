"""Items kept in PostgreSQL."""

from __future__ import annotations

from sqlalchemy import Engine, create_engine, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.adapters.db.models import ItemRow
from app.domain.items import DuplicateItem, Item


class PostgresDatabase:
    """The connection to PostgreSQL, shared by the stores built on it."""

    def __init__(self, url: str) -> None:
        """Prepare a pool; nothing connects yet.

        Args:
            url: The database, as a SQLAlchemy URL for `postgresql+psycopg`.
        """
        self.engine: Engine = create_engine(
            url, pool_pre_ping=True, connect_args={"connect_timeout": 3}
        )

    def ping(self) -> None:
        """Run a trivial query, so that a database that cannot answer raises."""
        with self.engine.connect() as connection:
            connection.execute(text("SELECT 1"))


class PostgresItemStore:
    """Keeps items in the `items` table."""

    def __init__(self, database: PostgresDatabase) -> None:
        """Set up the store.

        Args:
            database: The database that holds the table.
        """
        self._engine = database.engine

    def add(self, item: Item) -> None:
        """Store a new item.

        Args:
            item: The item to store.

        Raises:
            DuplicateItem: An item with this name is already stored.
        """
        row = ItemRow(id=item.id, name=item.name, created_at=item.created_at)
        try:
            with Session(self._engine) as session, session.begin():
                session.add(row)
        except IntegrityError as error:
            # Asking first and inserting after would let two requests both pass.
            if getattr(error.orig, "sqlstate", None) == "23505":
                raise DuplicateItem(item.name) from error
            raise

    def all(self) -> list[Item]:
        """List the stored items.

        Returns:
            Every item, oldest first.
        """
        with Session(self._engine) as session:
            rows = session.scalars(select(ItemRow).order_by(ItemRow.created_at, ItemRow.id))
            return [Item(id=r.id, name=r.name, created_at=r.created_at) for r in rows]
