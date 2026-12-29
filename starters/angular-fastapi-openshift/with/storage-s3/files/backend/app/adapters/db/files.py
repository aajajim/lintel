"""What is known of each file, kept in PostgreSQL."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.adapters.db.items import PostgresDatabase
from app.adapters.db.models import FileRow
from app.domain.files import StoredFile


class PostgresFileRecords:
    """Keeps records in the `files` table."""

    def __init__(self, database: PostgresDatabase) -> None:
        """Set up the records.

        Args:
            database: The database that holds the table.
        """
        self._engine = database.engine

    @staticmethod
    def _file(row: FileRow) -> StoredFile:
        """Turn a row into what the domain knows.

        Args:
            row: The row.

        Returns:
            The file.
        """
        return StoredFile(row.id, row.name, row.size, row.content_type, row.sha256, row.created_at)

    def add(self, file: StoredFile) -> None:
        """Keep a new record.

        Args:
            file: What is known of the file.
        """
        with Session(self._engine) as session, session.begin():
            session.add(
                FileRow(
                    id=file.id,
                    name=file.name,
                    size=file.size,
                    content_type=file.content_type,
                    sha256=file.sha256,
                    created_at=file.created_at,
                )
            )

    def get(self, file_id: UUID) -> StoredFile | None:
        """Find a record.

        Args:
            file_id: The identity of the file.

        Returns:
            What is known of it, or None.
        """
        with Session(self._engine) as session:
            row = session.get(FileRow, file_id)
            return self._file(row) if row else None

    def all(self) -> list[StoredFile]:
        """List the records.

        Returns:
            Every one, oldest first.
        """
        with Session(self._engine) as session:
            rows = session.scalars(select(FileRow).order_by(FileRow.created_at, FileRow.id))
            return [self._file(row) for row in rows]
