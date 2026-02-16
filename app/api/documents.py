"""Document API: upload PDF, status, list. Uses services and ApiError."""

from pathlib import Path

from fastapi import APIRouter, File, HTTPException, UploadFile, status
from fastapi.responses import JSONResponse

from app.api.models import ApiError
from app.services.pdf_ingest import validate_pdf_upload, save_and_ingest_pdf
from app.services.knowledge_service import get_document_status, list_documents

router = APIRouter(prefix="/api/documents", tags=["documents"])


def _api_error(code: str, message: str, detail: str | None = None) -> dict:
    return ApiError(code=code, message=message, detail=detail).model_dump()


@router.post("/upload")
async def upload_document(file: UploadFile = File(...)) -> JSONResponse:
    """Upload a PDF and ingest into the knowledge base."""
    file_path: Path | None = None
    try:
        validate_pdf_upload(file)
        file_id, filename, file_path = await save_and_ingest_pdf(file)
        return JSONResponse(
            status_code=status.HTTP_200_OK,
            content={
                "message": "PDF uploaded and processed successfully",
                "file_id": file_id,
                "filename": filename,
                "status": "processing",
            },
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=_api_error("validation_error", str(e)),
        )
    except Exception as e:
        if file_path and file_path.exists():
            try:
                file_path.unlink()
            except OSError:
                pass
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=_api_error("upload_failed", "Failed to upload PDF", str(e)),
        )


@router.get("/status/{file_id}")
async def document_status(file_id: str) -> JSONResponse:
    """Get processing status for a document."""
    result = await get_document_status(file_id)
    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=_api_error("not_found", f"File {file_id} not found"),
        )
    status_val, message = result
    return JSONResponse(
        status_code=status.HTTP_200_OK,
        content={"file_id": file_id, "status": status_val, "message": message},
    )


@router.get("/list")
async def list_docs() -> JSONResponse:
    """List all uploaded documents with status."""
    uploads = await list_documents()
    return JSONResponse(
        status_code=status.HTTP_200_OK,
        content={"uploads": uploads, "total": len(uploads)},
    )
