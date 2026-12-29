from datetime import UTC, datetime

import pytest

from app.domain.items import DuplicateItem, InvalidItem
from app.services.items import ItemService
from tests.fakes import MemoryItemStore


def test_a_created_item_is_trimmed_dated_and_listed() -> None:
    service = ItemService(MemoryItemStore())
    before = datetime.now(UTC)
    item = service.create("  chair ")
    assert item.name == "chair"
    assert before <= item.created_at <= datetime.now(UTC)
    assert service.list_all() == [item]


def test_a_refused_item_is_not_stored() -> None:
    service = ItemService(MemoryItemStore())
    kept = service.create("chair")
    with pytest.raises(DuplicateItem):
        service.create("chair")
    with pytest.raises(InvalidItem):
        service.create("   ")
    assert service.list_all() == [kept]
