from app.domain.items import DuplicateItem, Item


class MemoryItemStore:
    """Keeps items in a list, under the same rules as the real store."""

    def __init__(self) -> None:
        self.items: list[Item] = []

    def add(self, item: Item) -> None:
        if any(kept.name == item.name for kept in self.items):
            raise DuplicateItem(item.name)
        self.items.append(item)

    def all(self) -> list[Item]:
        return list(self.items)
