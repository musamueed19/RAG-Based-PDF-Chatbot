"""Knowledge base operations: add content, list, status. Uses asyncio.to_thread for sync Agno calls."""

import asyncio
from typing import Any

from app.agent.knowledge import get_knowledge, get_pdf_reader


async def add_pdf_to_knowledge(
    path: str,
    *,
    filename: str,
    file_id: str,
) -> None:
    """Add a PDF file to the knowledge base (chunk, embed, store). Runs in thread to avoid blocking."""
    knowledge = get_knowledge()
    pdf_reader = get_pdf_reader()
    await asyncio.to_thread(
        knowledge.add_content,
        path=path,
        reader=pdf_reader,
        metadata={
            "filename": filename,
            "file_id": file_id,
            "type": "pdf",
        },
    )


async def list_documents() -> list[dict[str, Any]]:
    """List all PDF documents in the knowledge base with status. Returns list of dicts."""
    knowledge = get_knowledge()
    content_list, _ = await asyncio.to_thread(knowledge.get_content)
    result = []
    for content in content_list:
        if not content.metadata or content.metadata.get("type") != "pdf":
            continue
        status_info, message = await asyncio.to_thread(
            knowledge.get_content_status, content.id
        )
        status_val = (
            status_info.value if hasattr(status_info, "value") else str(status_info)
        )
        result.append({
            "file_id": content.metadata.get("file_id"),
            "filename": content.metadata.get("filename"),
            "status": status_val,
            "message": message,
        })
    return result


async def get_document_status(file_id: str) -> tuple[str, str] | None:
    """
    Get processing status for a document by file_id.
    Returns (status_value, message) or None if not found.
    """
    knowledge = get_knowledge()
    content_list, _ = await asyncio.to_thread(knowledge.get_content)
    for content in content_list:
        if content.metadata and content.metadata.get("file_id") == file_id:
            status_info, message = await asyncio.to_thread(
                knowledge.get_content_status, content.id
            )
            status_val = (
                status_info.value if hasattr(status_info, "value") else str(status_info)
            )
            return (status_val, message)
    return None
