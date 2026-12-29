"""Tables as the code sees them. The migrations must produce the same schema."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import CheckConstraint, DateTime, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """The base of every table class."""


class ItemRow(Base):
    """A row of `items`.

    Attributes:
        id: Primary key.
        name: Unique, trimmed, 1 to 100 characters; the database checks it too.
        created_at: When the item was created.
    """

    __tablename__ = "items"
    __table_args__ = (
        CheckConstraint("name = btrim(name) AND length(name) BETWEEN 1 AND 100", name="items_name"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(Text, unique=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
