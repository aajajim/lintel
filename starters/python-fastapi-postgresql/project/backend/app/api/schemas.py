"""The shapes of requests and responses."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class NewItem(BaseModel):
    """What a caller sends to create an item.

    Attributes:
        name: The name asked for.
    """

    name: str


class ItemOut(BaseModel):
    """An item as callers see it.

    Attributes:
        id: Its identity.
        name: Its name.
        created_at: When it was created.
    """

    id: UUID
    name: str
    created_at: datetime


class Health(BaseModel):
    """The answer of the health endpoint.

    Attributes:
        status: Always `ok`; an unhealthy application answers 503 instead.
        version: The version being run.
    """

    status: str
    version: str


class Problem(BaseModel):
    """Why a request was refused.

    Attributes:
        detail: The reason, for a person.
    """

    detail: str
