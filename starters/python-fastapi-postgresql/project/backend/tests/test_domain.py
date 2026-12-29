from datetime import UTC, datetime
from uuid import uuid4

import pytest
from hypothesis import given
from hypothesis import strategies as st

from app.domain.items import InvalidItem, Item

NOW = datetime(2026, 1, 1, tzinfo=UTC)


@given(st.text(max_size=120))
def test_an_item_exists_only_with_a_valid_name(name: str) -> None:
    valid = name == name.strip() and 1 <= len(name) <= 100
    try:
        Item(uuid4(), name, NOW)
    except InvalidItem:
        assert not valid
    else:
        assert valid


def test_the_limits_of_a_name() -> None:
    assert Item(uuid4(), "a", NOW).name == "a"
    assert len(Item(uuid4(), "a" * 100, NOW).name) == 100
    for refused in ("", " a", "a ", "a" * 101):
        with pytest.raises(InvalidItem, match="^a name is trimmed and has 1 to 100 characters$"):
            Item(uuid4(), refused, NOW)


def test_a_time_without_a_zone_is_refused() -> None:
    with pytest.raises(InvalidItem, match="^the creation time needs a time zone$"):
        Item(uuid4(), "a", datetime(2026, 1, 1))
