from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.web import with_screens
from tests.test_api import AUTH, fake_client


@pytest.fixture
def client(tmp_path: Path) -> TestClient:
    (tmp_path / "index.html").write_text("<app-root></app-root>")
    (tmp_path / "main-ABC.js").write_text("run()")
    return TestClient(with_screens(fake_client().app, tmp_path))


def test_the_service_is_under_api_and_still_closed(client: TestClient) -> None:
    assert client.get("/api/items").status_code == 401
    assert client.get("/api/items", headers=AUTH).json() == []
    assert client.get("/health").json()["status"] == "ok"


def test_an_address_of_the_application_opens_its_page(client: TestClient) -> None:
    for address in ("/", "/items", "/items/12/edit"):
        answer = client.get(address)
        assert (answer.status_code, answer.text) == (200, "<app-root></app-root>")
        assert answer.headers["Cache-Control"] == "no-cache"


def test_a_missing_file_is_missing(client: TestClient) -> None:
    assert client.get("/old-DEF.js").status_code == 404
    assert client.get("/../pyproject.toml").status_code == 404
    assert client.get("/main-ABC.js").headers["Cache-Control"].endswith("immutable")


def test_a_page_cannot_be_framed_nor_run_a_script_from_elsewhere(client: TestClient) -> None:
    for address in ("/", "/main-ABC.js", "/api/items"):
        policy = client.get(address).headers["Content-Security-Policy"]
        assert "default-src 'self'" in policy
        assert "frame-ancestors 'none'" in policy
