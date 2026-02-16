"""Integration tests for streaming: SSE event contract (meta, status, token, done, error)."""

import pytest
from fastapi.testclient import TestClient
from unittest.mock import MagicMock, patch

from app.main import app

CHAT_STREAM_PATCH = "app.api.chat_stream.create_agent"


def _parse_sse_events(content: str) -> list[tuple[str, str]]:
    """Parse SSE stream into (event_type, data) pairs. event_type defaults to '' if missing."""
    events = []
    for block in content.strip().split("\n\n"):
        if not block.strip():
            continue
        event_type = ""
        data = ""
        for line in block.split("\n"):
            if line.startswith("event: "):
                event_type = line[7:].strip()
            elif line.startswith("data: "):
                data = line[6:]
        events.append((event_type, data))
    return events


@pytest.fixture
def client() -> TestClient:
    """Create test client fixture."""
    return TestClient(app)


def test_sse_contract_meta_status_token_done() -> None:
    """Stream MUST emit event: meta, then status (Received, Generating), then token (>=3), then done."""
    async def mock_stream():
        for t in ["Hi", " ", "there", "!", " Bye."]:
            yield t

    mock_agent = MagicMock()

    async def mock_arun(*args, **kwargs):
        return mock_stream()

    mock_agent.arun = mock_arun

    with patch(CHAT_STREAM_PATCH, return_value=mock_agent):
        client = TestClient(app)
        response = client.post("/api/chat/stream", json={"message": "Hi"})
        assert response.status_code == 200
        assert "text/event-stream" in response.headers.get("content-type", "")

        events = _parse_sse_events(response.text)
        event_types = [e[0] for e in events]
        assert "meta" in event_types, "Must emit event: meta"
        assert "status" in event_types, "Must emit event: status"
        assert "done" in event_types, "Must emit event: done"

        token_events = [e for e in events if e[0] == "token"]
        assert len(token_events) >= 3, "Stream should return at least 3 token events"

        status_data = [e[1] for e in events if e[0] == "status"]
        assert "Received" in status_data, "Must emit status Received"
        assert "Generating" in status_data, "Must emit status Generating"
        assert status_data.index("Received") < status_data.index("Generating"), (
            "Status order: Received before Generating"
        )


def test_streaming_returns_multiple_token_chunks() -> None:
    """Stream returns multiple token events (SSE event: token), not a single blob."""
    async def mock_stream():
        for c in ["Hello", " ", "world", "!", " How", " can", " I", " help?"]:
            yield c

    mock_agent = MagicMock()
    async def mock_arun(*args, **kwargs):
        return mock_stream()
    mock_agent.arun = mock_arun

    with patch(CHAT_STREAM_PATCH, return_value=mock_agent):
        client = TestClient(app)
        response = client.post("/api/chat/stream", json={"message": "Hello"})
        assert response.status_code == 200
        content = response.text
        events = _parse_sse_events(content)
        token_events = [e for e in events if e[0] == "token"]
        assert len(token_events) > 1, "Stream should return multiple token events"


def test_streaming_handles_errors_gracefully(client: TestClient) -> None:
    """Stream endpoint handles errors and emits event: error or returns 5xx."""
    with patch(CHAT_STREAM_PATCH) as mock_create:
        mock_create.side_effect = Exception("Agent creation failed")
        response = client.post("/api/chat/stream", json={"message": "Hello"})
        assert response.status_code >= 400
        assert response.status_code < 600
