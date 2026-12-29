import os
import urllib.error
import urllib.request
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.adapters.db.files import PostgresFileRecords
from app.adapters.db.items import PostgresDatabase
from app.adapters.storage.s3 import S3Storage
from app.api.app import create_app
from app.domain.files import (
    SIZE_LIMIT,
    DamagedFile,
    InvalidFile,
    StoredFile,
    UnknownFile,
    recognise,
)
from app.services.files import FileService
from app.wiring import build_services
from tests.fakes import MemoryFileRecords, MemoryFileStorage
from tests.test_api import AUTH, fake_client, settings

NOW = datetime(2026, 1, 1, tzinfo=UTC)
PDF = b"%PDF-1.7 something"


def stored(name: str = "a.pdf", size: int = 1, created_at: datetime = NOW) -> StoredFile:
    return StoredFile(uuid4(), name, size, "application/pdf", "0" * 64, created_at)


@pytest.fixture
def s3() -> S3Storage:
    """The storage `tools/check.py` starts."""
    return S3Storage(
        os.environ["S3_ENDPOINT"],
        os.environ["S3_BUCKET"],
        os.environ["S3_ACCESS_KEY"],
        os.environ["S3_SECRET_KEY"],
        "us-east-1",
        Path("/nowhere"),
    )


def test_a_file_that_breaks_a_rule_does_not_exist() -> None:
    wrong: list[Callable[[], StoredFile]] = [
        *(lambda n=n: stored(n) for n in ("", " a", "../a", "a\\b", "a\nb", "a" * 201)),
        *(lambda s=s: stored(size=s) for s in (0, SIZE_LIMIT + 1)),
        lambda: stored(created_at=datetime(2026, 1, 1)),  # noqa: DTZ001 - the case tested
    ]
    for build in wrong:
        with pytest.raises(InvalidFile):
            build()
    assert stored("été 1.pdf", SIZE_LIMIT).size == SIZE_LIMIT


def test_the_type_is_read_from_the_content() -> None:
    assert recognise(PDF) == "application/pdf"
    assert recognise(b"\x89PNG\r\n\x1a\n...") == "image/png"
    assert recognise(b"\xff\xd8\xff...") == "image/jpeg"
    assert recognise("déjà vu".encode()) == "text/plain"
    for refused in (b"MZ\x90\x00\x03", b"PK\x03\x04\xff", b"text\0with a hole"):
        with pytest.raises(InvalidFile):
            recognise(refused)


def test_a_file_comes_back_as_it_was_stored() -> None:
    service = FileService(MemoryFileStorage(), MemoryFileRecords())
    file = service.store("  report.pdf ", PDF)
    assert (file.name, file.size, file.content_type) == ("report.pdf", len(PDF), "application/pdf")
    assert service.read(file.id) == (file, PDF)
    assert service.list_all() == [file]
    with pytest.raises(UnknownFile):
        service.read(uuid4())


def test_a_refused_file_leaves_nothing() -> None:
    storage, records = MemoryFileStorage(), MemoryFileRecords()
    for name, content in (("a/b", PDF), ("a.exe", b"MZ\x90\x00"), ("empty", b"")):
        with pytest.raises(InvalidFile):
            FileService(storage, records).store(name, content)
    assert (storage.kept, records.kept) == ({}, [])


def test_a_content_that_changed_is_not_given() -> None:
    storage = MemoryFileStorage()
    service = FileService(storage, MemoryFileRecords())
    file = service.store("a.pdf", PDF)
    storage.kept[file.id] += b"!"
    with pytest.raises(DamagedFile):
        service.read(file.id)


def test_the_storage_gives_back_what_it_was_given(s3: S3Storage) -> None:
    file_id, content = uuid4(), PDF + bytes(range(256)) * 1000
    s3.put(file_id, content, "application/pdf")
    assert s3.get(file_id) == content
    with pytest.raises(DamagedFile):
        s3.get(uuid4())


def test_nobody_reads_the_bucket_without_the_account(s3: S3Storage) -> None:
    file_id = uuid4()
    s3.put(file_id, PDF, "application/pdf")
    bucket = f"{os.environ['S3_ENDPOINT']}/{os.environ['S3_BUCKET']}"
    for address in (bucket, f"{bucket}/files/{file_id}"):
        with pytest.raises(urllib.error.HTTPError) as refused:
            urllib.request.urlopen(address, timeout=5)  # noqa: S310 - the local storage
        assert refused.value.code == 403


def test_records_are_listed_oldest_first(app_database: str) -> None:
    records = PostgresFileRecords(PostgresDatabase(app_database))
    newer, older = stored("b.pdf", created_at=NOW + timedelta(seconds=1)), stored("a.pdf")
    records.add(newer)
    records.add(older)
    assert records.all() == [older, newer]
    assert records.get(older.id) == older
    assert records.get(UUID(int=0)) is None


def test_a_file_goes_through_every_layer(app_database: str) -> None:
    real = settings(app_database).model_copy(
        update={
            "s3_endpoint": os.environ["S3_ENDPOINT"],
            "s3_bucket": os.environ["S3_BUCKET"],
            "s3_access_key": os.environ["S3_ACCESS_KEY"],
            "s3_secret_key": SecretStr(os.environ["S3_SECRET_KEY"]),
        }
    )
    client = TestClient(create_app(real, build_services(real)))
    created = client.post("/files", params={"name": "été.pdf"}, content=PDF, headers=AUTH)
    assert created.status_code == 201
    assert client.get("/files", headers=AUTH).json() == [created.json()]
    answer = client.get(f"/files/{created.json()['id']}/content", headers=AUTH)
    assert answer.content == PDF
    assert answer.headers["Content-Type"] == "application/pdf"
    assert answer.headers["Content-Disposition"] == "attachment; filename*=UTF-8''%C3%A9t%C3%A9.pdf"


def test_files_are_closed_without_the_token() -> None:
    client = fake_client()
    assert client.get("/files").status_code == 401
    assert client.post("/files", params={"name": "a"}, content=PDF).status_code == 401
    assert client.get(f"/files/{uuid4()}/content").status_code == 401


def test_a_file_too_large_or_of_another_type_is_refused_with_its_reason() -> None:
    client = fake_client()
    for content, reason in ((b"a" * (SIZE_LIMIT + 1), "at most 10 MB"), (b"MZ\x00", "only PDF")):
        answer = client.post("/files", params={"name": "a"}, content=content, headers=AUTH)
        assert answer.status_code == 422
        assert reason in answer.json()["detail"]
    assert client.get(f"/files/{uuid4()}/content", headers=AUTH).status_code == 404
