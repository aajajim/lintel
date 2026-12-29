"""A stored file: what is known of it, and which files are accepted."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

NAME_LIMIT = 200
SIZE_LIMIT = 10 * 1024 * 1024
# How each accepted type begins. Text is recognised apart: it has no signature.
SIGNATURES = {
    b"%PDF-": "application/pdf",
    b"\x89PNG\r\n\x1a\n": "image/png",
    b"\xff\xd8\xff": "image/jpeg",
}


class InvalidFile(ValueError):
    """A file breaks one of its own rules."""


class UnknownFile(LookupError):
    """No file has this identity."""


class DamagedFile(Exception):
    """What the storage gave back is not what was stored."""


@dataclass(frozen=True)
class StoredFile:
    """What is known of a file. Its content is in the storage.

    Attributes:
        id: Its identity, given when it is stored; the storage knows it by nothing else.
        name: The name its user gave it: trimmed, 1 to 200 characters, no path.
        size: Its size in bytes, 1 to 10 MB.
        content_type: What its content is, read from the content itself.
        sha256: The checksum of its content, in hexadecimal.
        created_at: When it was stored, with a time zone.
    """

    id: UUID
    name: str
    size: int
    content_type: str
    sha256: str
    created_at: datetime

    def __post_init__(self) -> None:
        """Refuse a file that breaks its rules.

        Raises:
            InvalidFile: The name or the size is not allowed, or the time has no zone.
        """
        if self.name != self.name.strip() or not 1 <= len(self.name) <= NAME_LIMIT:
            raise InvalidFile(f"a file's name is trimmed and has 1 to {NAME_LIMIT} characters")
        if not self.name.isprintable() or set(self.name) & set("/\\"):
            raise InvalidFile("a file's name holds no path and no hidden character")
        if not 1 <= self.size <= SIZE_LIMIT:
            raise InvalidFile(f"a file has 1 byte to {SIZE_LIMIT // 1024 // 1024} MB")
        if self.created_at.tzinfo is None:
            raise InvalidFile("the time needs a time zone")


def recognise(content: bytes) -> str:
    """Tell what a file is from its content. Its name and what the caller says prove nothing.

    Args:
        content: The content.

    Returns:
        Its content type.

    Raises:
        InvalidFile: It is none of the accepted types.
    """
    for signature, content_type in SIGNATURES.items():
        if content.startswith(signature):
            return content_type
    try:
        text = content.decode("utf-8")
    except UnicodeDecodeError:
        text = "\0"
    if "\0" in text:
        raise InvalidFile("only PDF, PNG, JPEG and text files are accepted")
    return "text/plain"


def checksum(content: bytes) -> str:
    """Compute the checksum of a content.

    Args:
        content: The content.

    Returns:
        Its sha256, in hexadecimal.
    """
    return hashlib.sha256(content).hexdigest()
