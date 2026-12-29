"""Use cases on items."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Protocol
from uuid import uuid4

from app.domain.items import Item


class ItemStore(Protocol):
    """Where items are kept. An implementer keeps names unique."""

    def add(self, item: Item) -> None:
        """Store a new item.

        Args:
            item: The item to store.

        Raises:
            DuplicateItem: An item with this name is already stored.
        """

    def all(self) -> list[Item]:
        """List the stored items.

        Returns:
            Every item, oldest first.
        """
        ...


class ItemService:
    """Creates and lists items."""

    def __init__(self, store: ItemStore) -> None:
        """Set up the service.

        Args:
            store: Where items are kept.
        """
        self._store = store

    def create(self, name: str) -> Item:
        """Create and store an item.

        Args:
            name: The name asked for; surrounding spaces are dropped.

        Returns:
            The stored item.

        Raises:
            InvalidItem: The name is empty or too long.
            DuplicateItem: The name is taken.
        """
        item = Item(id=uuid4(), name=name.strip(), created_at=datetime.now(UTC))
        self._store.add(item)
        return item

    def list_all(self) -> list[Item]:
        """List the items.

        Returns:
            Every item, oldest first.
        """
        return self._store.all()
