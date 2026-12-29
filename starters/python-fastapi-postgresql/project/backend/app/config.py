"""Settings, read from the environment in this one place."""

from __future__ import annotations

from pathlib import Path

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """What the application needs to know. It does not start without the required ones.

    Attributes:
        database_url: The database, reached as the less privileged role.
        api_token: What a caller must present; at least 32 characters.
        app_version: The version being run, set when the image is built.
        log_dir: A folder that also receives the logs; none by default.
        metrics_port: Where the monitor reads the figures; none by default.
    """

    database_url: SecretStr
    api_token: SecretStr = Field(min_length=32)
    app_version: str = "dev"
    log_dir: Path | None = None
    metrics_port: int | None = None
