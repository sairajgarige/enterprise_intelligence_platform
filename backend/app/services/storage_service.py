"""Tenant-isolated object storage abstraction supporting local disk and S3 / Cloudflare R2."""

from __future__ import annotations

import hashlib
import tempfile
import uuid
from pathlib import Path
from typing import Protocol

from app.core.config import Settings


class ObjectStorage(Protocol):
    """Unified interface for tenant-isolated document storage backends."""

    def compute_sha256(self, content: bytes) -> str: ...

    def save_document(
        self,
        *,
        organization_id: uuid.UUID,
        extension: str,
        content: bytes,
    ) -> tuple[str, str]: ...

    def read_bytes(self, storage_uri: str) -> bytes: ...

    def resolve_path(self, storage_uri: str) -> Path: ...

    def delete_document(self, storage_uri: str) -> None: ...


class LocalObjectStorage:
    """Stores uploaded documents safely beneath a configured root directory."""

    def __init__(self, root_dir: str) -> None:
        self._root = Path(root_dir).resolve()
        self._root.mkdir(parents=True, exist_ok=True)

    @property
    def root(self) -> Path:
        return self._root

    def compute_sha256(self, content: bytes) -> str:
        """Compute SHA-256 hex digest for integrity verification and deduplication."""
        return hashlib.sha256(content).hexdigest()

    def save_document(
        self,
        *,
        organization_id: uuid.UUID,
        extension: str,
        content: bytes,
    ) -> tuple[str, str]:
        """Persist bytes inside a tenant-scoped directory and return `(storage_uri, sha256)`."""
        org_dir = (self._root / str(organization_id)).resolve()
        if self._root not in org_dir.parents:
            raise ValueError("Resolved storage directory escaped storage root.")
        org_dir.mkdir(parents=True, exist_ok=True)

        object_name = f"{uuid.uuid4()}{extension}"
        target_path = (org_dir / object_name).resolve()
        if org_dir not in target_path.parents:
            raise ValueError("Resolved target file escaped organization directory.")

        target_path.write_bytes(content)
        relative_uri = f"local://{organization_id}/{object_name}"
        return relative_uri, self.compute_sha256(content)

    def read_bytes(self, storage_uri: str) -> bytes:
        return self.resolve_path(storage_uri).read_bytes()

    def resolve_path(self, storage_uri: str) -> Path:
        """Resolve a `local://` storage URI back to a verified path inside root."""
        prefix = "local://"
        if not storage_uri.startswith(prefix):
            raise ValueError("Unsupported storage URI scheme.")
        relative = storage_uri[len(prefix) :].lstrip("/")
        candidate = (self._root / relative).resolve()
        if self._root not in candidate.parents:
            raise ValueError("Storage URI attempted path traversal.")
        return candidate

    def delete_document(self, storage_uri: str) -> None:
        """Delete a stored object file if it exists."""
        try:
            path = self.resolve_path(storage_uri)
            if path.exists():
                path.unlink()
        except ValueError:
            return


class S3ObjectStorage:
    """Backblaze B2, Amazon S3, and S3-compatible persistent private object storage backend."""

    def __init__(
        self,
        *,
        bucket: str,
        region: str = "",
        endpoint_url: str = "",
        access_key_id: str = "",
        secret_access_key: str = "",
        prefix: str = "documents",
    ) -> None:
        if not bucket:
            raise ValueError("S3_BUCKET must be configured for S3ObjectStorage.")
        try:
            import boto3
            from botocore.config import Config
        except ImportError as exc:  # pragma: no cover
            raise RuntimeError(
                "boto3 is required when STORAGE_BACKEND='s3'. Install boto3."
            ) from exc

        client_kwargs: dict[str, object] = {
            "config": Config(
                signature_version="s3v4",
                s3={"addressing_style": "path"},
            )
        }
        if region:
            client_kwargs["region_name"] = region
        if endpoint_url:
            client_kwargs["endpoint_url"] = endpoint_url
        if access_key_id and secret_access_key:
            client_kwargs["aws_access_key_id"] = access_key_id
            client_kwargs["aws_secret_access_key"] = secret_access_key

        self._bucket = bucket
        self._prefix = prefix.strip("/")
        self._client = boto3.client("s3", **client_kwargs)

    def compute_sha256(self, content: bytes) -> str:
        return hashlib.sha256(content).hexdigest()

    def _split_uri(self, storage_uri: str) -> tuple[str, str]:
        if not storage_uri.startswith("s3://"):
            raise ValueError("Expected s3:// storage URI.")
        rest = storage_uri[len("s3://") :]
        bucket, _, key = rest.partition("/")
        if bucket != self._bucket or not key or ".." in key.split("/"):
            raise ValueError("Storage URI does not match configured bucket or contains traversal.")
        return bucket, key

    def save_document(
        self,
        *,
        organization_id: uuid.UUID,
        extension: str,
        content: bytes,
    ) -> tuple[str, str]:
        object_name = f"{uuid.uuid4()}{extension}"
        key_parts = [p for p in (self._prefix, str(organization_id), object_name) if p]
        object_key = "/".join(key_parts)
        self._client.put_object(Bucket=self._bucket, Key=object_key, Body=content)
        return f"s3://{self._bucket}/{object_key}", self.compute_sha256(content)

    def read_bytes(self, storage_uri: str) -> bytes:
        bucket, key = self._split_uri(storage_uri)
        resp = self._client.get_object(Bucket=bucket, Key=key)
        return resp["Body"].read()

    def resolve_path(self, storage_uri: str) -> Path:
        """Download object to a temporary file when a local path is required."""
        _, key = self._split_uri(storage_uri)
        suffix = Path(key).suffix or ".bin"
        tmp = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
        tmp.write(self.read_bytes(storage_uri))
        tmp.flush()
        tmp.close()
        return Path(tmp.name)

    def delete_document(self, storage_uri: str) -> None:
        try:
            bucket, key = self._split_uri(storage_uri)
        except ValueError:
            return
        self._client.delete_object(Bucket=bucket, Key=key)


def get_object_storage(settings: Settings) -> ObjectStorage:
    """Instantiate the configured persistent or local object storage provider."""
    if settings.storage_backend == "s3":
        return S3ObjectStorage(
            bucket=settings.s3_bucket,
            region=settings.s3_region,
            endpoint_url=settings.s3_endpoint_url,
            access_key_id=settings.s3_access_key_id,
            secret_access_key=settings.s3_secret_access_key,
            prefix=settings.s3_prefix,
        )
    return LocalObjectStorage(settings.upload_storage_dir)
