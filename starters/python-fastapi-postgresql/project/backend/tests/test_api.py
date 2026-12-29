import json
import logging
import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from prometheus_client import REGISTRY
from pydantic import SecretStr, ValidationError

from app import metrics
from app.api.app import create_app
from app.config import Settings
from app.domain.items import Item
from app.logs import JsonFormatter
from app.services.items import ItemService
from app.wiring import Services, build_services
from tests.fakes import MemoryItemStore

TOKEN = "t" * 32
AUTH = {"Authorization": f"Bearer {TOKEN}"}
SCHEMA = Path(__file__).resolve().parent.parent / "openapi.json"


def settings(url: str = "postgresql+psycopg://nowhere") -> Settings:
    return Settings(database_url=SecretStr(url), api_token=SecretStr(TOKEN), app_version="v1")


def fake_client() -> TestClient:
    services = Services(items=ItemService(MemoryItemStore()), ping_database=lambda: None)
    return TestClient(create_app(settings(), services))


def test_an_item_goes_through_every_layer(app_database: str) -> None:
    real = settings(app_database)
    client = TestClient(create_app(real, build_services(real)))
    created = client.post("/items", json={"name": "chair"}, headers=AUTH)
    assert created.status_code == 201
    assert client.get("/items", headers=AUTH).json() == [created.json()]
    assert client.post("/items", json={"name": "chair"}, headers=AUTH).status_code == 409
    assert client.get("/health").json() == {"status": "ok", "version": "v1"}


def test_access_is_denied_by_default() -> None:
    client = fake_client()
    for headers in ({}, {"Authorization": "Bearer wrong"}, {"Authorization": f"Basic {TOKEN}"}):
        assert client.get("/items", headers=headers).status_code == 401
        assert client.post("/items", json={"name": "a"}, headers=headers).status_code == 401
    assert client.get("/items", headers=AUTH).json() == []


def test_a_broken_rule_is_a_422_with_its_reason() -> None:
    answer = fake_client().post("/items", json={"name": " "}, headers=AUTH)
    assert answer.status_code == 422
    assert "1 to 100 characters" in answer.json()["detail"]


def test_health_fails_when_the_database_does_not_answer() -> None:
    def ping() -> None:
        raise ConnectionError

    services = Services(items=ItemService(MemoryItemStore()), ping_database=ping)
    answer = TestClient(create_app(settings(), services)).get("/health")
    assert answer.status_code == 503


LABELS = {"version": "v1", "method": "GET"}


def answered(status: str) -> float:
    return REGISTRY.get_sample_value("http_requests_total", LABELS | {"status": status}) or 0


def test_the_monitor_sees_requests_failures_included_but_not_health_checks() -> None:
    class Broken(MemoryItemStore):
        def all(self) -> list[Item]:
            raise RuntimeError

    services = Services(items=ItemService(Broken()), ping_database=lambda: None)
    app = create_app(settings(), services)
    client = TestClient(app, raise_server_exceptions=False)
    failed, refused, fine = answered("500"), answered("401"), answered("200")
    assert client.get("/items", headers=AUTH).status_code == 500
    client.get("/items")
    client.get("/health")
    assert (answered("500"), answered("401"), answered("200")) == (failed + 1, refused + 1, fine)


def test_the_monitor_sees_whether_the_database_answers() -> None:
    def ping() -> None:
        raise ConnectionError

    metrics.watch_health(lambda: None)
    assert REGISTRY.get_sample_value("service_healthy") == 1
    metrics.watch_health(ping)
    assert REGISTRY.get_sample_value("service_healthy") == 0


def test_every_log_line_carries_the_request_identifier(caplog: pytest.LogCaptureFixture) -> None:
    lines: list[str] = []

    class Keep(logging.Handler):
        def emit(self, record: logging.LogRecord) -> None:
            lines.append(JsonFormatter().format(record))

    logger, handler = logging.getLogger("app.api"), Keep()
    logger.addHandler(handler)
    try:
        with caplog.at_level(logging.INFO):
            answer = fake_client().get("/health", headers={"X-Request-ID": "abc-1"})
            other = fake_client().get("/health", headers={"X-Request-ID": 'x" y'})
    finally:
        logger.removeHandler(handler)
    assert answer.headers["X-Request-ID"] == "abc-1"
    assert json.loads(lines[0])["request_id"] == "abc-1"
    assert json.loads(lines[1])["request_id"] == other.headers["X-Request-ID"] != 'x" y'


def test_a_short_token_stops_the_start() -> None:
    with pytest.raises(ValidationError):
        Settings(database_url=SecretStr("x"), api_token=SecretStr("short"))


def test_the_published_schema_matches_the_code() -> None:
    schema = fake_client().app.openapi()  # type: ignore[attr-defined]  # typed as a bare ASGI app
    if os.environ.get("UPDATE_SCHEMA"):
        SCHEMA.write_text(json.dumps(schema, indent=2) + "\n", encoding="utf-8")
    assert schema == json.loads(SCHEMA.read_text(encoding="utf-8")), (
        "the API changed: review it, then run the tests once with UPDATE_SCHEMA=1"
    )
