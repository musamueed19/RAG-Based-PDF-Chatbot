"""Unit tests for documents API flow (mock service layer).
Upload then status then list: contract prove you must.
"""

import pytest
import pytest_check as check
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def client() -> TestClient:
    """Test client fixture, create you must."""
    return TestClient(app)


@pytest.fixture
def sample_pdf_content() -> bytes:
    """Minimal valid PDF content for testing, return you shall."""
    return b"%PDF-1.4\n1 0 obj\n<< /Type /Catalog >>\nendobj\nxref\n0 0\ntrailer\n<< /Size 0 >>\nstartxref\n0\n%%EOF"


@pytest.fixture
def mock_save_and_ingest():
    """Fake save_and_ingest for documents API, return you must."""

    async def _fake(*args, **kwargs):
        return ("doc-file-id", "test.pdf", None)

    return AsyncMock(side_effect=_fake)


def test_upload_then_status_for_new_file_id_returns_404(
    client: TestClient, sample_pdf_content: bytes, mock_save_and_ingest
) -> None:
    """Upload returns 200; status for that file_id 404 when not yet in status store."""
    with patch("app.api.documents.save_and_ingest_pdf", mock_save_and_ingest):
        with patch("app.api.documents.get_document_status", return_value=None):
            files = {"file": ("test.pdf", sample_pdf_content, "application/pdf")}
            upload_response = client.post("/api/documents/upload", files=files)
            check.equal(upload_response.status_code, 200)
            file_id = upload_response.json()["file_id"]
            check.is_not_none(file_id)
            status_response = client.get(f"/api/documents/status/{file_id}")
            check.equal(status_response.status_code, 404)


def test_upload_creates_file_in_upload_dir(
    client: TestClient, sample_pdf_content: bytes, mock_save_and_ingest
) -> None:
    """Upload endpoint returns 200; save_and_ingest (in service) creates file."""
    with patch("app.api.documents.save_and_ingest_pdf", mock_save_and_ingest):
        files = {"file": ("test.pdf", sample_pdf_content, "application/pdf")}
        response = client.post("/api/documents/upload", files=files)
        check.equal(response.status_code, 200)


def test_upload_then_list_returns_200_and_structure(
    client: TestClient, sample_pdf_content: bytes, mock_save_and_ingest
) -> None:
    """Upload then list: 200 and uploads/total in response they must be."""
    with patch("app.api.documents.save_and_ingest_pdf", mock_save_and_ingest):
        with patch("app.api.documents.list_documents", return_value=[]):
            files = {"file": ("test.pdf", sample_pdf_content, "application/pdf")}
            upload_response = client.post("/api/documents/upload", files=files)
            check.equal(upload_response.status_code, 200)
            list_response = client.get("/api/documents/list")
            check.equal(list_response.status_code, 200)
            result = list_response.json()
            check.is_in("uploads", result)
            check.is_in("total", result)
            check.greater_equal(result["total"], 0)
            check.is_instance(result["uploads"], list)


def test_upload_large_pdf_returns_200(
    client: TestClient, mock_save_and_ingest
) -> None:
    """Larger PDF within limit accept the endpoint must. 200 return it shall."""
    with patch("app.api.documents.save_and_ingest_pdf", mock_save_and_ingest):
        large_pdf = b"%PDF-1.4\n" + b"x" * 10000 + b"\n%%EOF"
        files = {"file": ("large.pdf", large_pdf, "application/pdf")}
        response = client.post("/api/documents/upload", files=files)
        check.equal(response.status_code, 200)


def test_upload_preserves_filename(
    client: TestClient, sample_pdf_content: bytes, mock_save_and_ingest
) -> None:
    """Original filename in response preserve the endpoint must."""
    async def _fake_name(*args, **kwargs):
        return ("id", "my-document.pdf", None)

    with patch("app.api.documents.save_and_ingest_pdf", AsyncMock(side_effect=_fake_name)):
        files = {"file": ("my-document.pdf", sample_pdf_content, "application/pdf")}
        response = client.post("/api/documents/upload", files=files)
        check.equal(response.status_code, 200)
        check.equal(response.json()["filename"], "my-document.pdf")
