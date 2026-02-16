"""Legacy PDF upload endpoint. Delegates to services (asyncio.to_thread) for ingest."""

from pathlib import Path

from fastapi import APIRouter, File, HTTPException, UploadFile, status
from fastapi.responses import JSONResponse

from app.services.knowledge_service import get_document_status, list_documents
from app.services.pdf_ingest import validate_pdf_upload, save_and_ingest_pdf

router = APIRouter(prefix="/api/upload", tags=["upload"])


@router.post("/pdf")
async def upload_pdf(file: UploadFile = File(...)) -> JSONResponse:
    """Upload a PDF file and add it to the knowledge base (uses service layer)."""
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
            detail=str(e),
        )
    except Exception as e:
        if file_path and file_path.exists():
            try:
                file_path.unlink()
            except OSError:
                pass
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to upload PDF: {str(e)}",
        )


@router.get("/status/{file_id}")
async def get_upload_status(file_id: str) -> JSONResponse:
    """Get the processing status of an uploaded PDF (uses service layer)."""
    result = await get_document_status(file_id)
    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"File with ID {file_id} not found",
        )
    status_val, message = result
    return JSONResponse(
        status_code=status.HTTP_200_OK,
        content={"file_id": file_id, "status": status_val, "message": message},
    )


@router.get("/list")
async def list_uploads() -> JSONResponse:
    """List all uploaded PDFs in the knowledge base (uses service layer)."""
    uploads = await list_documents()
    return JSONResponse(
        status_code=status.HTTP_200_OK,
        content={"uploads": uploads, "total": len(uploads)},
    )

