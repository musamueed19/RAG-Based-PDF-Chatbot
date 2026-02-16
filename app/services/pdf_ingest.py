"""PDF upload handling: validate, save to disk, ingest into knowledge base."""

import uuid
from pathlib import Path

from fastapi import UploadFile

from app.services.knowledge_service import add_pdf_to_knowledge

UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)

MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB


def validate_pdf_upload(file: UploadFile) -> None:
    """Raise ValueError with message if file is invalid."""
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise ValueError("Only PDF files are allowed")


async def save_and_ingest_pdf(file: UploadFile) -> tuple[str, str, Path]:
    """
    Read upload, validate size, save to disk, ingest into knowledge base.
    Returns (file_id, filename, file_path). Caller may delete file_path on error.
    """
    content = await file.read()
    if len(content) == 0:
        raise ValueError("File cannot be empty")
    if len(content) > MAX_FILE_SIZE:
        raise ValueError(
            f"File size exceeds maximum limit of {MAX_FILE_SIZE // (1024 * 1024)}MB"
        )
    file_id = str(uuid.uuid4())
    filename = file.filename or "document.pdf"
    file_path = UPLOAD_DIR / f"{file_id}_{filename}"
    file_path.write_bytes(content)
    await add_pdf_to_knowledge(
        path=str(file_path),
        filename=filename,
        file_id=file_id,
    )
    return (file_id, filename, file_path)
