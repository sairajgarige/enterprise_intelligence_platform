"""Backblaze B2 S3ObjectStorage compatibility, multi-format, and tenant-isolation tests.

Uses an in-memory fake boto3 S3 client so tests run deterministically without
requiring live credentials or network access. Live bucket verification is
performed separately once Backblaze B2 secrets are configured.
"""

from __future__ import annotations

import hashlib
import io
import sys
import types
import uuid
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_application
from app.services.storage_service import S3ObjectStorage, get_object_storage


class _FakeS3Client:
    def __init__(self, init_kwargs: dict[str, Any], backing_store: dict[tuple[str, str], bytes]) -> None:
        self.init_kwargs = init_kwargs
        self.objects = backing_store

    def put_object(self, *, Bucket: str, Key: str, Body: bytes) -> None:
        self.objects[(Bucket, Key)] = bytes(Body)

    def get_object(self, *, Bucket: str, Key: str) -> dict[str, Any]:
        if (Bucket, Key) not in self.objects:
            raise KeyError(f"Object not found: s3://{Bucket}/{Key}")
        return {"Body": io.BytesIO(self.objects[(Bucket, Key)])}

    def delete_object(self, *, Bucket: str, Key: str) -> None:
        self.objects.pop((Bucket, Key), None)


@pytest.fixture()
def fake_b2(monkeypatch: pytest.MonkeyPatch):
    captured: list[_FakeS3Client] = []
    shared_store: dict[tuple[str, str], bytes] = {}

    fake_boto3 = types.ModuleType("boto3")

    def _client(service: str, **kwargs: Any) -> _FakeS3Client:
        assert service == "s3"
        inst = _FakeS3Client(kwargs, shared_store)
        captured.append(inst)
        return inst

    fake_boto3.client = _client  # type: ignore[attr-defined]

    fake_botocore = types.ModuleType("botocore")
    fake_botocore_config = types.ModuleType("botocore.config")

    class _FakeConfig:
        def __init__(self, **kwargs: Any) -> None:
            self.kwargs = kwargs

    fake_botocore_config.Config = _FakeConfig  # type: ignore[attr-defined]

    monkeypatch.setitem(sys.modules, "boto3", fake_boto3)
    monkeypatch.setitem(sys.modules, "botocore", fake_botocore)
    monkeypatch.setitem(sys.modules, "botocore.config", fake_botocore_config)
    return captured


@pytest.mark.parametrize(
    ("ext", "payload"),
    [
        (".pdf", b"%PDF-1.4\n1 0 obj << /Type /Catalog >> endobj\n%%EOF\n"),
        (".docx", b"PK\x03\x04fake-docx-binary-content-for-storage-test"),
        (".csv", b"date,product,revenue\n2026-01-01,CloudSuite,42000\n"),
        (".xlsx", b"PK\x03\x04fake-xlsx-binary-content-for-storage-test"),
    ],
)
def test_b2_s3_upload_download_resolve_and_delete_all_formats(
    fake_b2: list[_FakeS3Client], ext: str, payload: bytes
) -> None:
    org_id = uuid.uuid4()
    storage = S3ObjectStorage(
        bucket="eip-documents-prod",
        region="us-west-004",
        endpoint_url="https://s3.us-west-004.backblazeb2.com",
        access_key_id="fake-key-id",
        secret_access_key="fake-secret-key",
        prefix="documents",
    )

    client = fake_b2[-1]
    assert client.init_kwargs["endpoint_url"] == "https://s3.us-west-004.backblazeb2.com"
    assert client.init_kwargs["region_name"] == "us-west-004"
    assert client.init_kwargs["config"].kwargs["signature_version"] == "s3v4"
    assert client.init_kwargs["config"].kwargs["s3"]["addressing_style"] == "path"

    uri, sha = storage.save_document(organization_id=org_id, extension=ext, content=payload)
    assert uri.startswith(f"s3://eip-documents-prod/documents/{org_id}/")
    assert uri.endswith(ext)
    assert sha == hashlib.sha256(payload).hexdigest()

    # Read back raw bytes
    assert storage.read_bytes(uri) == payload

    # Resolve to temp path for document extractors and clean up
    local_tmp = storage.resolve_path(uri)
    try:
        assert local_tmp.exists()
        assert local_tmp.read_bytes() == payload
    finally:
        local_tmp.unlink(missing_ok=True)

    # Delete removes object from bucket
    storage.delete_document(uri)
    with pytest.raises(KeyError):
        storage.read_bytes(uri)


def test_b2_s3_rejects_wrong_bucket_and_traversal(fake_b2: list[_FakeS3Client]) -> None:
    storage = S3ObjectStorage(
        bucket="eip-documents-prod",
        region="us-west-004",
        endpoint_url="https://s3.us-west-004.backblazeb2.com",
        access_key_id="fake-key-id",
        secret_access_key="fake-secret-key",
    )

    with pytest.raises(ValueError, match="bucket"):
        storage.read_bytes("s3://other-bucket/documents/org/file.pdf")

    with pytest.raises(ValueError, match="traversal"):
        storage.read_bytes("s3://eip-documents-prod/documents/../secrets/key.pdf")


def test_b2_factory_and_cross_org_document_isolation(
    fake_b2: list[_FakeS3Client], tmp_path: Path
) -> None:
    db_file = tmp_path / "b2_iso.db"
    settings = Settings(
        environment="test",
        secret_key="test-secret-for-b2-isolation-verification",
        database_url=f"sqlite:///{db_file.as_posix()}",
        rate_limit_enabled=False,
        storage_backend="s3",
        s3_bucket="eip-documents-prod",
        s3_region="us-west-004",
        s3_endpoint_url="https://s3.us-west-004.backblazeb2.com",
        s3_access_key_id="fake-key-id",
        s3_secret_access_key="fake-secret-key",
        s3_prefix="documents",
    )
    assert isinstance(get_object_storage(settings), S3ObjectStorage)

    app = create_application(settings)
    with TestClient(app) as client:
        from app.db.base import Base
        from app.db.session import get_engine

        Base.metadata.create_all(bind=get_engine())

        org_a = client.post(
            "/api/v1/auth/register",
            json={
                "email": "admin@companya.example",
                "full_name": "Admin A",
                "password": "StrongPassword!123",
                "organization_name": "Company A",
            },
        )
        org_b = client.post(
            "/api/v1/auth/register",
            json={
                "email": "admin@companyb.example",
                "full_name": "Admin B",
                "password": "StrongPassword!123",
                "organization_name": "Company B",
            },
        )
        assert org_a.status_code == 201 and org_b.status_code == 201
        hdr_a = {"Authorization": f"Bearer {org_a.json()['access_token']}"}
        hdr_b = {"Authorization": f"Bearer {org_b.json()['access_token']}"}
        org_a_id = org_a.json()["user"]["organization_id"]

        # Upload CSV as Company A directly into mocked Backblaze B2 storage
        up = client.post(
            "/api/v1/documents/upload",
            headers=hdr_a,
            files={"file": ("company_a_sales.csv", b"region,sales\nSouth,100\n", "text/csv")},
            data={"title": "Company A Sales"},
        )
        assert up.status_code == 202, up.text
        doc_a_id = up.json()["id"]
        assert "storage_uri" not in up.json()  # Private storage URI must not leak to API clients!

        from app.db.session import get_session_factory
        from app.models.document import Document

        with get_session_factory()() as db:
            stored = db.get(Document, uuid.UUID(doc_a_id))
            assert stored is not None
            assert stored.storage_uri.startswith(f"s3://eip-documents-prod/documents/{org_a_id}/")

        # Company B must NOT list or read Company A's document
        assert client.get("/api/v1/documents", headers=hdr_b).json() == []
        assert client.get(f"/api/v1/documents/{doc_a_id}", headers=hdr_b).status_code in (403, 404)
        assert client.delete(f"/api/v1/documents/{doc_a_id}", headers=hdr_b).status_code in (403, 404)

        # Cleanup via Company A delete
        assert client.delete(f"/api/v1/documents/{doc_a_id}", headers=hdr_a).status_code == 204
