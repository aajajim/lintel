"""Serves the screens and the service at one address: `uvicorn --factory app.web:start`.

`/api/...` and `/health` go to the service; any other address is a file of the
screens, or the page that starts them. One address means one image, one route
to open, and no cross-site rule to get wrong.
"""

from __future__ import annotations

from pathlib import Path

from starlette.applications import Starlette
from starlette.datastructures import MutableHeaders
from starlette.exceptions import HTTPException
from starlette.responses import Response
from starlette.routing import Mount
from starlette.staticfiles import StaticFiles
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.main import start as start_service

SCREENS = Path(__file__).resolve().parent.parent / "screens"
HEADERS = {
    # The component library writes its styles in the page; scripts only come from files.
    "Content-Security-Policy": "default-src 'self'; style-src 'self' 'unsafe-inline'; "
    "img-src 'self' data:; object-src 'none'; base-uri 'self'; frame-ancestors 'none'",
    "Referrer-Policy": "same-origin",
    "X-Content-Type-Options": "nosniff",
}


class Screens(StaticFiles):
    """The files of the screens. An address that is not a file is one of the application's own."""

    async def get_response(self, path: str, scope: Scope) -> Response:
        """Answer one request.

        Args:
            path: The file asked for.
            scope: The request.

        Returns:
            The file, or the page that starts the screens.

        Raises:
            HTTPException: There is no such file, or the method is not one that reads.
        """
        try:
            response = await super().get_response(path, scope)
        except HTTPException as error:
            if error.status_code != 404 or Path(path).suffix:
                raise
            path, response = "index.html", await super().get_response("index.html", scope)
        # The build puts a hash of the content in every name, that page's aside.
        hashed = Path(path).suffix in {".js", ".css"}
        kept = "public, max-age=31536000, immutable" if hashed else "no-cache"
        response.headers["Cache-Control"] = kept
        return response


def with_screens(service: ASGIApp, folder: Path) -> ASGIApp:
    """Put the screens in front of the service.

    Args:
        service: The service.
        folder: The built screens.

    Returns:
        The two as one application.
    """
    screens = Starlette(routes=[Mount("/", Screens(directory=folder, html=True))])

    async def answer(scope: Scope, receive: Receive, send: Send) -> None:
        path = scope.get("path", "")
        if scope["type"] != "http" or path == "/health":
            await service(scope, receive, send)
            return

        async def send_with_headers(message: Message) -> None:
            if message["type"] == "http.response.start":
                MutableHeaders(scope=message).update(HEADERS)
            await send(message)

        if path.startswith("/api/"):
            inner = dict(scope, path=path.removeprefix("/api"), raw_path=None)
            await service(inner, receive, send_with_headers)
        else:
            await screens(scope, receive, send_with_headers)

    return answer


def start() -> ASGIApp:
    """Build the whole application.

    Returns:
        The service and its screens.
    """
    return with_screens(start_service(), SCREENS)
