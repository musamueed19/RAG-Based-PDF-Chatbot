"""Streaming chat over SSE with explicit event types: meta, status, token, done, error."""

import inspect
import uuid

from fastapi import APIRouter, HTTPException, status
from fastapi.responses import StreamingResponse
from agno.agent import Agent

from app.agent.agent import create_agent
from app.api.models import ChatMessage

router = APIRouter(prefix="/api/chat", tags=["chat"])


def _sse(event: str, data: str) -> str:
    """Format one SSE message: event type + data and double newline."""
    return f"event: {event}\ndata: {data}\n\n"


async def _stream_agent_response(
    agent: Agent, message: str, session_id: str | None = None
) -> str:
    """Stream agent response as SSE events: meta, status, token, done (or error)."""
    user_id = session_id if session_id else str(uuid.uuid4())
    try:
        yield _sse("meta", f'{{"session_id":"{user_id}"}}')
        yield _sse("status", "Received")

        response_coro = agent.arun(input=message, stream=True, user_id=user_id)
        if inspect.iscoroutine(response_coro):
            response_stream = await response_coro
        else:
            response_stream = response_coro

        yield _sse("status", "Generating")
        async for chunk in response_stream:
            if not chunk:
                continue
            chunk_content = (
                chunk
                if isinstance(chunk, str)
                else (chunk.content if hasattr(chunk, "content") else str(chunk))
            )
            # Escape newlines in data for SSE
            escaped = chunk_content.replace("\n", "\\n").replace("\r", "\\r")
            yield _sse("token", escaped)

        yield _sse("done", "{}")
    except Exception as e:
        err_msg = str(e).replace('"', '\\"').replace("\n", " ")
        yield _sse("error", f'{{"code":"agent_error","message":"{err_msg}"}}')


@router.post("/stream")
async def stream_chat(request: ChatMessage) -> StreamingResponse:
    """Stream agent response with SSE events: meta, status, token, done (or error)."""
    try:
        agent = create_agent()

        async def generate() -> str:
            async for chunk in _stream_agent_response(
                agent=agent,
                message=request.message,
                session_id=request.session_id,
            ):
                yield chunk

        return StreamingResponse(
            generate(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
            },
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create streaming response: {str(e)}",
        )


@router.post("/", response_model=None)
async def chat(request: ChatMessage) -> StreamingResponse:
    """Chat endpoint that streams responses (alias for /stream)."""
    return await stream_chat(request)
