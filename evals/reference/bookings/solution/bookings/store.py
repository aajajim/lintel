"""Where rooms, bookings and the journal are kept: memory, and a JSON file when a path is given."""

import copy
import json
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

EMPTY: dict = {"rooms": {}, "bookings": [], "journal": []}


class Store:
    """The data of the application.

    Attributes:
        data: Rooms by name, the list of bookings and the journal.
    """

    def __init__(self, path: Path | None = None) -> None:
        """Open the store.

        Args:
            path: The JSON file to read and write; nothing is written without one.
        """
        self._path = path
        self.data = json.loads(path.read_text()) if path and path.exists() else copy.deepcopy(EMPTY)

    @contextmanager
    def change(self) -> Iterator[dict]:
        """Change the data, all or nothing.

        Yields:
            The data to change. An exception inside the block restores what was there before.
        """
        before = copy.deepcopy(self.data)
        try:
            yield self.data
        except BaseException:
            self.data = before
            raise
        if self._path:
            self._path.write_text(json.dumps(self.data, indent=1))
