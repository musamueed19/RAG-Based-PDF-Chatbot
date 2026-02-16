"""Unit tests for UI and chat endpoint accessibility.
UI page and chat stream reachable they must. No mocks in integration; here we only check routes.
"""

import pytest
import pytest_check as check
from fastapi.testclient import TestClient
from unittest.mock import AsyncMock, MagicMock, patch

from app.main import app

try:
    from nicegui import ui
    ui.run_with(app)
except RuntimeError:
    pass  # NiceGUI already initialized; setup only, not hiding test failure


@pytest.fixture
def client() -> TestClient:
    """Test client fixture, create you must."""
    return TestClient(app)


def test_ui_page_returns_200(client: TestClient) -> None:
    """UI page at / return 200 it must. 404 it shall not."""
    response = client.get("/")
    check.equal(response.status_code, 200)


def test_chat_stream_returns_sse_with_mock_agent(client: TestClient) -> None:
    """Chat stream endpoint SSE return it must. Mock agent for unit speed we use."""
    async def mock_stream():
        yield "Hello"
        yield " "
        yield "World"

    mock_agent = MagicMock()
    async def mock_arun(*args, **kwargs):
        return mock_stream()
    mock_agent.arun = mock_arun

    with patch("app.api.chat_stream.create_agent", return_value=mock_agent):
        response = client.post("/api/chat/stream", json={"message": "Test"})
        check.equal(response.status_code, 200)
        check.is_in("text/event-stream", response.headers.get("content-type", ""))
        content = response.text
        check.is_in("event:", content)
        check.is_in("data:", content)
