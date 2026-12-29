"""Starts the application: `uvicorn --factory app.main:start`."""

from __future__ import annotations

from fastapi import FastAPI

from app.api.app import create_app
from app.config import Settings
from app.logs import configure_logs
from app.wiring import build_services


def start() -> FastAPI:
    """Read the settings and build the application.

    Returns:
        The application, connected to the real outside systems.
    """
    settings = Settings()
    configure_logs(settings.log_dir)
    return create_app(settings, build_services(settings))
