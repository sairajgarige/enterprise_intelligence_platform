"""Tenant-isolated local object storage abstraction with path-traversal protection."""

from __future__ import annotations

import hashlib
import uuid
from pathlib import Path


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
            if path.is_file():
                path.unlink()
        except ValueError:
            pass
