"""Builds each service with its real adapters. Nothing else does."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from app.adapters.db.items import PostgresDatabase, PostgresItemStore
from app.config import Settings
from app.services.items import ItemService


@dataclass(frozen=True)
class Services:
    """What the routes may call.

    Attributes:
        items: The use cases on items.
        ping_database: Raises when the database does not answer.
    """

    items: ItemService
    ping_database: Callable[[], None]


def build_services(settings: Settings) -> Services:
    """Build the services.

    Args:
        settings: The application's settings.

    Returns:
        The services, connected to the real outside systems.
    """
    database = PostgresDatabase(settings.database_url.get_secret_value())
    return Services(items=ItemService(PostgresItemStore(database)), ping_database=database.ping)
