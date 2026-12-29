"""Contents kept in S3-compatible storage. The only code that builds a key."""

from __future__ import annotations

from pathlib import Path
from uuid import UUID

import boto3
from botocore.config import Config
from botocore.exceptions import ClientError

from app.domain.files import DamagedFile

CONFIG = Config(
    # The bucket goes in the path: few storages inside a company have a name per bucket.
    s3={"addressing_style": "path"},
    # Many S3-compatible storages refuse the checksums that newer clients add by themselves.
    # FileService compares its own.
    request_checksum_calculation="when_required",
    response_checksum_validation="when_required",
    connect_timeout=5,
    read_timeout=30,
    retries={"max_attempts": 3, "mode": "standard"},
)


class S3Storage:
    """Keeps contents in one private bucket."""

    def __init__(
        self,
        endpoint: str,
        bucket: str,
        access_key: str,
        secret_key: str,
        region: str,
        certificates: Path | None,
    ) -> None:
        """Prepare a client; nothing connects yet.

        Args:
            endpoint: The address of the storage.
            bucket: The bucket, which exists and is private.
            access_key: The name of the account, limited to this bucket.
            secret_key: Its secret.
            region: The region; most storages inside a company ignore it.
            certificates: Certificates to trust in place of the public ones, when the file
                exists and is not empty.
        """
        own = certificates is not None and certificates.is_file() and certificates.stat().st_size
        self._bucket = bucket
        self._client = boto3.client(
            "s3",
            endpoint_url=endpoint,
            aws_access_key_id=access_key,
            aws_secret_access_key=secret_key,
            region_name=region,
            verify=str(certificates) if own else None,
            config=CONFIG,
        )

    @staticmethod
    def _key(file_id: UUID) -> str:
        """Build the key of a content.

        Args:
            file_id: The identity of its file.

        Returns:
            The key. No name a user gave is part of it.
        """
        return f"files/{file_id}"

    def put(self, file_id: UUID, content: bytes, content_type: str) -> None:
        """Keep a content.

        Args:
            file_id: The identity of its file.
            content: The content.
            content_type: What it is.
        """
        key = self._key(file_id)
        self._client.put_object(
            Bucket=self._bucket, Key=key, Body=content, ContentType=content_type
        )

    def get(self, file_id: UUID) -> bytes:
        """Read a content.

        Args:
            file_id: The identity of its file.

        Returns:
            The content.

        Raises:
            DamagedFile: The storage does not have it.
        """
        try:
            answer = self._client.get_object(Bucket=self._bucket, Key=self._key(file_id))
        except ClientError as error:
            if error.response.get("Error", {}).get("Code") == "NoSuchKey":
                raise DamagedFile(f"the storage has no content for {file_id}") from error
            raise
        return answer["Body"].read()
