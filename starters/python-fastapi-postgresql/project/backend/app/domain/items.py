"""The starter's one entity. Replace it with the first entity of your spec."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

NAME_LIMIT = 100


class InvalidItem(ValueError):
    """An item breaks one of its own rules."""


class DuplicateItem(Exception):
    """An item with the same name is already stored."""


@dataclass(frozen=True)
class Item:
    """A named thing.

    Attributes:
        id: Its identity, given when it is created.
        name: Its name: trimmed, 1 to 100 characters.
        created_at: When it was created, with a time zone.
    """

    id: UUID
    name: str
    created_at: datetime

    def __post_init__(self) -> None:
        """Refuse an item that breaks its rules.

        Raises:
            InvalidItem: The name is empty, padded or too long, or the time has no zone.
        """
        if self.name != self.name.strip() or not 1 <= len(self.name) <= NAME_LIMIT:
            raise InvalidItem(f"a name is trimmed and has 1 to {NAME_LIMIT} characters")
        if self.created_at.tzinfo is None:
            raise InvalidItem("the creation time needs a time zone")
