"""The HTTP application. Every route needs the token, except the health check."""

from __future__ import annotations

import hmac
import logging
import re
import time
from collections.abc import Awaitable, Callable
from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, Depends, FastAPI, HTTPException, Request, Response
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app import metrics
from app.api.schemas import Health, ItemOut, NewItem, Problem
from app.config import Settings
from app.domain.items import DuplicateItem, InvalidItem
from app.logs import request_id
from app.wiring import Services

TITLE = "starter-app"
log = logging.getLogger("app.api")
bearer = HTTPBearer(auto_error=False)
SAFE_ID = re.compile(r"[A-Za-z0-9-]{1,64}")
# The one place where an error of the domain becomes an HTTP answer.
ERROR_STATUS: dict[type[Exception], int] = {InvalidItem: 422, DuplicateItem: 409}
MESSAGES: dict[type[Exception], str] = {DuplicateItem: "this name is taken"}


def create_app(settings: Settings, services: Services) -> FastAPI:
    """Build the HTTP application.

    Args:
        settings: The application's settings.
        services: What the routes call.

    Returns:
        The application, ready to serve.
    """

    def require_token(
        given: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
    ) -> None:
        expected = settings.api_token.get_secret_value().encode()
        if given is None or not hmac.compare_digest(given.credentials.encode(), expected):
            raise HTTPException(401, "a valid token is required", {"WWW-Authenticate": "Bearer"})

    app = FastAPI(title=TITLE, docs_url=None, redoc_url=None, openapi_url=None)
    # A route added to this router is closed unless someone decides otherwise.
    closed = APIRouter(dependencies=[Depends(require_token)], responses={401: {"model": Problem}})

    @app.middleware("http")
    async def identify(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        given = request.headers.get("X-Request-ID", "")
        request_id.set(given if SAFE_ID.fullmatch(given) else str(uuid4()))
        began, status = time.perf_counter(), 500
        try:
            response = await call_next(request)
            status = response.status_code
        finally:  # an unexpected error becomes a 500 further out
            if request.url.path != "/health":
                took = time.perf_counter() - began
                metrics.record(settings.app_version, request.method, status, took)
            log.info("%s %s %s", request.method, request.url.path, status)
        response.headers["X-Request-ID"] = request_id.get()
        return response

    async def refuse(request: Request, error: Exception) -> JSONResponse:
        detail = MESSAGES.get(type(error), str(error))
        return JSONResponse({"detail": detail}, ERROR_STATUS[type(error)])

    for kind in ERROR_STATUS:
        app.add_exception_handler(kind, refuse)

    @app.get("/health", responses={503: {"model": Problem}})
    def health() -> Health:
        try:
            services.ping_database()
        except Exception as error:
            log.exception("the database does not answer")
            raise HTTPException(503, "the database does not answer") from error
        return Health(status="ok", version=settings.app_version)

    @closed.post("/items", status_code=201, responses={409: {"model": Problem}})
    def create_item(new: NewItem) -> ItemOut:
        item = services.items.create(new.name)
        return ItemOut(id=item.id, name=item.name, created_at=item.created_at)

    @closed.get("/items")
    def list_items() -> list[ItemOut]:
        return [
            ItemOut(id=i.id, name=i.name, created_at=i.created_at)
            for i in services.items.list_all()
        ]

    app.include_router(closed)
    return app
