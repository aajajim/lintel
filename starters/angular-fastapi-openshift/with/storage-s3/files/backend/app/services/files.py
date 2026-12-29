"""Use cases on files."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Protocol
from uuid import UUID, uuid4

from app.domain.files import DamagedFile, StoredFile, UnknownFile, checksum, recognise


class FileStorage(Protocol):
    """Where contents are kept. An implementer keeps them private."""

    def put(self, file_id: UUID, content: bytes, content_type: str) -> None:
        """Keep a content.

        Args:
            file_id: The identity of its file.
            content: The content.
            content_type: What it is.
        """

    def get(self, file_id: UUID) -> bytes:
        """Read a content.

        Args:
            file_id: The identity of its file.

        Returns:
            The content.

        Raises:
            DamagedFile: The storage does not have it.
        """
        ...


class FileRecords(Protocol):
    """Where what is known of each file is kept."""

    def add(self, file: StoredFile) -> None:
        """Keep a new record.

        Args:
            file: What is known of the file.
        """

    def get(self, file_id: UUID) -> StoredFile | None:
        """Find a record.

        Args:
            file_id: The identity of the file.

        Returns:
            What is known of it, or None.
        """
        ...

    def all(self) -> list[StoredFile]:
        """List the records.

        Returns:
            Every one, oldest first.
        """
        ...


class FileService:
    """Stores files and gives them back."""

    def __init__(self, storage: FileStorage, records: FileRecords) -> None:
        """Set up the service.

        Args:
            storage: Where contents are kept.
            records: Where what is known of them is kept.
        """
        self._storage = storage
        self._records = records

    def store(self, name: str, content: bytes) -> StoredFile:
        """Check a file, then store it.

        Args:
            name: The name its user gave it; surrounding spaces are dropped.
            content: Its content.

        Returns:
            What is known of it.

        Raises:
            InvalidFile: Its name, its size or its type is not allowed.
        """
        now, of = datetime.now(UTC), recognise(content)
        file = StoredFile(uuid4(), name.strip(), len(content), of, checksum(content), now)
        # In this order, a failure in between leaves a content nobody sees, never an empty file.
        self._storage.put(file.id, content, of)
        self._records.add(file)
        return file

    def list_all(self) -> list[StoredFile]:
        """List the files.

        Returns:
            Every one, oldest first.
        """
        return self._records.all()

    def read(self, file_id: UUID) -> tuple[StoredFile, bytes]:
        """Give a file back, once it is seen to be what was stored.

        Args:
            file_id: Its identity.

        Returns:
            What is known of it, and its content.

        Raises:
            UnknownFile: There is no such file.
            DamagedFile: The storage lost it or gave back something else.
        """
        file = self._records.get(file_id)
        if file is None:
            raise UnknownFile("there is no such file")
        content = self._storage.get(file_id)
        if checksum(content) != file.sha256:
            raise DamagedFile(f"the content of {file_id} is not the one that was stored")
        return file, content
