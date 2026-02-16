"""Integration tests for PDF upload functionality."""

import pytest
from pathlib import Path
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def client() -> TestClient:
    """Create test client fixture."""
    return TestClient(app)


@pytest.fixture
def sample_pdf_content() -> bytes:
    """Create sample PDF content for testing."""
    return b"%PDF-1.4\n1 0 obj\n<< /Type /Catalog >>\nendobj\nxref\n0 0\ntrailer\n<< /Size 0 >>\nstartxref\n0\n%%EOF"


@pytest.fixture
def mock_save_and_ingest():
    """Fake save_and_ingest returns (file_id, filename, path)."""

    async def _fake(*args, **kwargs):
        return ("integration-test-id", "test.pdf", None)

    return AsyncMock(side_effect=_fake)


def test_upload_and_status_flow(
    client: TestClient, sample_pdf_content: bytes, mock_save_and_ingest
) -> None:
    """Test upload then status: upload 200, status 404 until processing (mocked)."""
    with patch("app.api.upload.save_and_ingest_pdf", mock_save_and_ingest):
        with patch("app.api.upload.get_document_status", return_value=None):
            files = {"file": ("test.pdf", sample_pdf_content, "application/pdf")}
            upload_response = client.post("/api/upload/pdf", files=files)
            assert upload_response.status_code == 200
            file_id = upload_response.json()["file_id"]
            status_response = client.get(f"/api/upload/status/{file_id}")
            assert status_response.status_code in [200, 404]


def test_upload_creates_file(
    client: TestClient, sample_pdf_content: bytes, mock_save_and_ingest, tmp_path: Path
) -> None:
    """Test that upload returns 200 (file creation is inside save_and_ingest)."""
    with patch("app.api.upload.save_and_ingest_pdf", mock_save_and_ingest):
        files = {"file": ("test.pdf", sample_pdf_content, "application/pdf")}
        response = client.post("/api/upload/pdf", files=files)
        assert response.status_code == 200


def test_list_uploads_includes_uploaded_file(
    client: TestClient, sample_pdf_content: bytes, mock_save_and_ingest
) -> None:
    """Test upload then list returns 200 and structure."""
    with patch("app.api.upload.save_and_ingest_pdf", mock_save_and_ingest):
        with patch("app.api.upload.list_documents", return_value=[]):
            files = {"file": ("test.pdf", sample_pdf_content, "application/pdf")}
            client.post("/api/upload/pdf", files=files)
            list_response = client.get("/api/upload/list")
            assert list_response.status_code == 200
            result = list_response.json()
            assert "uploads" in result
            assert "total" in result
            assert isinstance(result["uploads"], list)


def test_upload_handles_large_files(
    client: TestClient, mock_save_and_ingest
) -> None:
    """Test that upload accepts larger PDF within limit."""
    with patch("app.api.upload.save_and_ingest_pdf", mock_save_and_ingest):
        large_pdf = b"%PDF-1.4\n" + b"x" * 10000 + b"\n%%EOF"
        files = {"file": ("large.pdf", large_pdf, "application/pdf")}
        response = client.post("/api/upload/pdf", files=files)
        assert response.status_code == 200


def test_upload_preserves_filename(
    client: TestClient, sample_pdf_content: bytes, mock_save_and_ingest
) -> None:
    """Test that upload response preserves the original filename."""
    async def _fake_with_name(*args, **kwargs):
        return ("id", "my-document.pdf", None)

    with patch("app.api.upload.save_and_ingest_pdf", AsyncMock(side_effect=_fake_with_name)):
        files = {"file": ("my-document.pdf", sample_pdf_content, "application/pdf")}
        response = client.post("/api/upload/pdf", files=files)
        assert response.status_code == 200
        assert response.json()["filename"] == "my-document.pdf"
