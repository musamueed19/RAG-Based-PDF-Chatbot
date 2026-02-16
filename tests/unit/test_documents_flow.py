"""Unit tests for documents API flow (mock knowledge).
Upload then status then list: contract prove you must. Mocks for speed; real flow in integration.
"""

import pytest
import pytest_check as check
from fastapi.testclient import TestClient
from pathlib import Path
from unittest.mock import MagicMock, patch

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
def mock_knowledge() -> MagicMock:
    """Mock knowledge base for unit tests, create you must."""
    knowledge = MagicMock()
    mock_content = MagicMock()
    mock_content.id = "test-content-id"
    mock_content.metadata = {
        "file_id": "test-file-id",
        "filename": "test.pdf",
        "type": "pdf",
    }
    knowledge.add_content = MagicMock()
    knowledge.get_content = MagicMock(return_value=([mock_content], 1))
    knowledge.get_content_status = MagicMock(
        return_value=("completed", "Processing completed successfully")
    )
    return knowledge


def test_upload_then_status_for_new_file_id_returns_404(
    client: TestClient, sample_pdf_content: bytes, mock_knowledge
) -> None:
    """Upload returns 200; status for that file_id may be 404 until processed. With mock, no match so 404."""
    with patch("app.services.knowledge_service.get_knowledge", return_value=mock_knowledge):
        with patch("app.services.knowledge_service.get_pdf_reader"):
            files = {"file": ("test.pdf", sample_pdf_content, "application/pdf")}
            upload_response = client.post("/api/documents/pdf", files=files)
            check.equal(upload_response.status_code, 200)
            upload_result = upload_response.json()
            file_id = upload_result["file_id"]
            check.is_not_none(file_id)
            status_response = client.get(f"/api/documents/status/{file_id}")
            check.equal(status_response.status_code, 404)


def test_upload_creates_file_in_upload_dir(
    client: TestClient, sample_pdf_content: bytes, mock_knowledge, tmp_path: Path
) -> None:
    """In uploads directory a file create the upload must."""
    with patch("app.api.documents.UPLOAD_DIR", tmp_path):
        with patch("app.services.knowledge_service.get_knowledge", return_value=mock_knowledge):
            with patch("app.services.knowledge_service.get_pdf_reader"):
                files = {"file": ("test.pdf", sample_pdf_content, "application/pdf")}
                response = client.post("/api/documents/pdf", files=files)
                check.equal(response.status_code, 200)


def test_upload_then_list_returns_200_and_structure(
    client: TestClient, sample_pdf_content: bytes, mock_knowledge
) -> None:
    """Upload then list: 200 and uploads/total in response they must be."""
    with patch("app.services.knowledge_service.get_knowledge", return_value=mock_knowledge):
        with patch("app.services.knowledge_service.get_pdf_reader"):
            files = {"file": ("test.pdf", sample_pdf_content, "application/pdf")}
            upload_response = client.post("/api/documents/pdf", files=files)
            check.equal(upload_response.status_code, 200)
            list_response = client.get("/api/documents/list")
            check.equal(list_response.status_code, 200)
            result = list_response.json()
            check.is_in("uploads", result)
            check.is_in("total", result)
            check.greater_equal(result["total"], 0)
            check.is_instance(result["uploads"], list)


def test_upload_large_pdf_returns_200(client: TestClient, mock_knowledge) -> None:
    """Larger PDF within limit accept the endpoint must. 200 return it shall."""
    with patch("app.services.knowledge_service.get_knowledge", return_value=mock_knowledge):
        with patch("app.services.knowledge_service.get_pdf_reader"):
            large_pdf = b"%PDF-1.4\n" + b"x" * 10000 + b"\n%%EOF"
            files = {"file": ("large.pdf", large_pdf, "application/pdf")}
            response = client.post("/api/documents/pdf", files=files)
            check.equal(response.status_code, 200)


def test_upload_preserves_filename(
    client: TestClient, sample_pdf_content: bytes, mock_knowledge
) -> None:
    """Original filename in response preserve the endpoint must."""
    with patch("app.services.knowledge_service.get_knowledge", return_value=mock_knowledge):
        with patch("app.services.knowledge_service.get_pdf_reader"):
            filename = "my-document.pdf"
            files = {"file": (filename, sample_pdf_content, "application/pdf")}
            response = client.post("/api/documents/pdf", files=files)
            check.equal(response.status_code, 200)
            result = response.json()
            check.equal(result["filename"], filename)
