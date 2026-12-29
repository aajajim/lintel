"""The routes about files. The bucket is private: every content goes through here."""

from __future__ import annotations

from datetime import datetime
from typing import Annotated
from urllib.parse import quote
from uuid import UUID

from fastapi import APIRouter, Query, Request, Response
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel

from app.api.schemas import Problem
from app.domain.files import SIZE_LIMIT, InvalidFile, StoredFile
from app.services.files import FileService

ANY_CONTENT = {"content": {"application/octet-stream": {"schema": {"type": "string"}}}}


class FileOut(BaseModel):
    """A file as callers see it.

    Attributes:
        id: Its identity.
        name: Its name.
        size: Its size in bytes.
        content_type: What its content is.
        created_at: When it was stored.
    """

    id: UUID
    name: str
    size: int
    content_type: str
    created_at: datetime


def shown(file: StoredFile) -> FileOut:
    """Turn a file into what callers see.

    Args:
        file: The file.

    Returns:
        Its public part.
    """
    return FileOut(
        id=file.id,
        name=file.name,
        size=file.size,
        content_type=file.content_type,
        created_at=file.created_at,
    )


async def limited(request: Request) -> bytes:
    """Read what is sent, and stop as soon as it is too much.

    Args:
        request: The request.

    Returns:
        The content.

    Raises:
        InvalidFile: It is over the limit.
    """
    content = bytearray()
    async for part in request.stream():
        content += part
        if len(content) > SIZE_LIMIT:
            raise InvalidFile(f"a file has at most {SIZE_LIMIT // 1024 // 1024} MB")
    return bytes(content)


def file_routes(files: FileService) -> APIRouter:
    """Build the routes.

    Args:
        files: What they call.

    Returns:
        The routes, to put behind the application's access control.
    """
    routes = APIRouter(prefix="/files")

    @routes.post("", status_code=201, openapi_extra={"requestBody": ANY_CONTENT})
    async def store_file(name: Annotated[str, Query()], request: Request) -> FileOut:
        content = await limited(request)
        return shown(await run_in_threadpool(files.store, name, content))

    @routes.get("")
    def list_files() -> list[FileOut]:
        return [shown(file) for file in files.list_all()]

    @routes.get(
        "/{file_id}/content",
        response_class=Response,
        responses={200: ANY_CONTENT, 404: {"model": Problem}},
    )
    def read_file(file_id: UUID) -> Response:
        file, content = files.read(file_id)
        # Always saved, never shown: a file cannot act as a page of the application.
        headers = {
            "Content-Disposition": f"attachment; filename*=UTF-8''{quote(file.name, safe='')}",
            "X-Content-Type-Options": "nosniff",
        }
        return Response(content, media_type=file.content_type, headers=headers)

    return routes
