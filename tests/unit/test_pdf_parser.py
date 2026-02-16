"""Unit tests for PDF parsing with real sample files in tests/data."""

import pytest
from pathlib import Path

from pypdf import PdfReader

TESTS_DATA = Path(__file__).resolve().parent.parent / "data"
SAMPLE_PDF = TESTS_DATA / "test_document.pdf"


@pytest.fixture
def sample_pdf_path() -> Path:
    """Path to the real sample PDF in tests/data."""
    return SAMPLE_PDF


def test_sample_pdf_exists(sample_pdf_path: Path) -> None:
    """Sample PDF file must exist in tests/data."""
    assert sample_pdf_path.exists()
    assert sample_pdf_path.suffix.lower() == ".pdf"


def test_pdf_parser_returns_pages(sample_pdf_path: Path) -> None:
    """Parser must return at least one page from real PDF."""
    reader = PdfReader(str(sample_pdf_path))
    assert len(reader.pages) >= 1


def test_pdf_parser_extracts_text(sample_pdf_path: Path) -> None:
    """Parser must extract text from real PDF without error."""
    reader = PdfReader(str(sample_pdf_path))
    text_parts = [page.extract_text() or "" for page in reader.pages]
    full_text = " ".join(text_parts).strip()
    assert isinstance(full_text, str)


def test_pdf_parser_rejects_empty_file(tmp_path: Path) -> None:
    """Parser must reject empty file."""
    empty_pdf = tmp_path / "empty.pdf"
    empty_pdf.write_bytes(b"")
    with pytest.raises(Exception):
        PdfReader(str(empty_pdf))


def test_pdf_parser_rejects_corrupt_file(tmp_path: Path) -> None:
    """Parser must reject corrupt non-PDF bytes."""
    corrupt = tmp_path / "corrupt.pdf"
    corrupt.write_bytes(b"not a pdf at all")
    with pytest.raises(Exception):
        PdfReader(str(corrupt))
