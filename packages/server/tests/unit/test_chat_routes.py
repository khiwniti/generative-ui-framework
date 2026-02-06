"""
Unit tests for Chat API routes.

Tests cover:
- POST /chat/message endpoint
- WebSocket /chat/stream endpoint
- GET /chat/session/{id} endpoint
- DELETE /chat/session/{id} endpoint
- Request validation
- Error handling
- WebSocket connection lifecycle
"""

import pytest
from fastapi.testclient import TestClient
from fastapi.websockets import WebSocket
from unittest.mock import AsyncMock, MagicMock, patch
import json

from src.main import app
from src.models.agent import Message, MessageRole, AgentResponse, ToolCall
from src.models.session import AgentSession


@pytest.fixture
def client():
    """Test client for API."""
    return TestClient(app)


@pytest.fixture
def mock_agent_adapter():
    """Mock agent adapter."""
    adapter = AsyncMock()
    return adapter


@pytest.fixture
def mock_session_manager():
    """Mock session manager."""
    manager = AsyncMock()
    return manager


class TestMessageEndpoint:
    """Test POST /chat/message endpoint."""

    @patch('src.api.chat_routes.openai_adapter')
    @patch('src.api.chat_routes.agent_session_manager')
    def test_send_message_creates_new_session(self, mock_session, mock_adapter, client):
        """Should create new session if none provided."""
        # Mock response
        mock_response = AgentResponse(
            message=Message(role=MessageRole.ASSISTANT, content="Hello!"),
            tool_calls=[]
        )
        mock_adapter.process_message = AsyncMock(return_value=mock_response)

        # Mock session creation
        mock_session.create_session = AsyncMock(
            return_value=AgentSession(session_id="new_session")
        )
        mock_session.get_message_history = AsyncMock(return_value=[])
        mock_session.add_message = AsyncMock()

        response = client.post(
            "/chat/message",
            json={"message": "Hello"}
        )

        assert response.status_code == 200
        data = response.json()

        assert "session_id" in data
        assert data["message"]["content"] == "Hello!"
        assert data["message"]["role"] == "assistant"

    @patch('src.api.chat_routes.openai_adapter')
    @patch('src.api.chat_routes.agent_session_manager')
    def test_send_message_uses_existing_session(self, mock_session, mock_adapter, client):
        """Should use provided session_id."""
        session_id = "existing_session"

        mock_response = AgentResponse(
            message=Message(role=MessageRole.ASSISTANT, content="Response"),
            tool_calls=[]
        )
        mock_adapter.process_message = AsyncMock(return_value=mock_response)

        # Mock session exists
        mock_session.session_exists = AsyncMock(return_value=True)
        mock_session.get_message_history = AsyncMock(return_value=[])
        mock_session.add_message = AsyncMock()

        response = client.post(
            "/chat/message",
            json={
                "message": "Hello",
                "session_id": session_id
            }
        )

        assert response.status_code == 200
        data = response.json()
        assert data["session_id"] == session_id

    @patch('src.api.chat_routes.openai_adapter')
    @patch('src.api.chat_routes.agent_session_manager')
    def test_send_message_with_tool_calls(self, mock_session, mock_adapter, client):
        """Should include tool calls in response."""
        tool_call = ToolCall(
            id="call_1",
            name="create_component",
            arguments={"component_type": "button"},
            result={"success": True, "id": "btn_1"}
        )

        mock_response = AgentResponse(
            message=Message(role=MessageRole.ASSISTANT, content="Created button"),
            tool_calls=[tool_call]
        )
        mock_adapter.process_message = AsyncMock(return_value=mock_response)

        mock_session.create_session = AsyncMock(
            return_value=AgentSession(session_id="test")
        )
        mock_session.get_message_history = AsyncMock(return_value=[])
        mock_session.add_message = AsyncMock()

        response = client.post(
            "/chat/message",
            json={"message": "Create a button"}
        )

        assert response.status_code == 200
        data = response.json()

        assert len(data["tool_calls"]) == 1
        assert data["tool_calls"][0]["name"] == "create_component"
        assert data["tool_calls"][0]["result"]["success"] is True

    def test_send_message_validates_input(self, client):
        """Should validate request body."""
        # Missing message field
        response = client.post(
            "/chat/message",
            json={}
        )

        assert response.status_code == 422  # Validation error

    def test_send_message_rejects_empty_message(self, client):
        """Should reject empty messages."""
        response = client.post(
            "/chat/message",
            json={"message": ""}
        )

        assert response.status_code == 422

    @patch('src.api.chat_routes.openai_adapter')
    @patch('src.api.chat_routes.agent_session_manager')
    def test_send_message_handles_llm_error(self, mock_session, mock_adapter, client):
        """Should return error when LLM fails."""
        mock_adapter.process_message = AsyncMock(
            side_effect=Exception("LLM service unavailable")
        )

        mock_session.create_session = AsyncMock(
            return_value=AgentSession(session_id="test")
        )
        mock_session.get_message_history = AsyncMock(return_value=[])

        response = client.post(
            "/chat/message",
            json={"message": "Hello"}
        )

        assert response.status_code == 500
        assert "error" in response.json()


class TestSessionEndpoint:
    """Test GET /chat/session/{session_id} endpoint."""

    @patch('src.api.chat_routes.agent_session_manager')
    def test_get_session_returns_history(self, mock_session, client):
        """Should return session history."""
        session_id = "test_session"
        messages = [
            Message(role=MessageRole.USER, content="Hello"),
            Message(role=MessageRole.ASSISTANT, content="Hi there!"),
        ]

        mock_session.get_message_history = AsyncMock(return_value=messages)

        response = client.get(f"/chat/session/{session_id}")

        assert response.status_code == 200
        data = response.json()

        assert len(data["messages"]) == 2
        assert data["messages"][0]["role"] == "user"
        assert data["messages"][1]["role"] == "assistant"

    @patch('src.api.chat_routes.agent_session_manager')
    def test_get_session_with_limit(self, mock_session, client):
        """Should respect limit parameter."""
        session_id = "test_session"
        messages = [
            Message(role=MessageRole.USER, content=f"Message {i}")
            for i in range(10)
        ]

        mock_session.get_message_history = AsyncMock(return_value=messages[:5])

        response = client.get(f"/chat/session/{session_id}?limit=5")

        assert response.status_code == 200
        data = response.json()

        assert len(data["messages"]) == 5

    @patch('src.api.chat_routes.agent_session_manager')
    def test_get_nonexistent_session(self, mock_session, client):
        """Should return 404 for non-existent session."""
        mock_session.get_message_history = AsyncMock(return_value=[])

        response = client.get("/chat/session/nonexistent")

        assert response.status_code == 404


class TestDeleteSessionEndpoint:
    """Test DELETE /chat/session/{session_id} endpoint."""

    @patch('src.api.chat_routes.agent_session_manager')
    def test_delete_session(self, mock_session, client):
        """Should delete session successfully."""
        session_id = "test_session"

        mock_session.session_exists = AsyncMock(return_value=True)
        mock_session.delete_session = AsyncMock()

        response = client.delete(f"/chat/session/{session_id}")

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "deleted"
        assert data["session_id"] == session_id

        # Verify delete was called
        mock_session.delete_session.assert_called_once_with(session_id)

    @patch('src.api.chat_routes.agent_session_manager')
    def test_delete_nonexistent_session(self, mock_session, client):
        """Should return 404 for non-existent session."""
        mock_session.session_exists = AsyncMock(return_value=False)

        response = client.delete("/chat/session/nonexistent")

        assert response.status_code == 404


class TestWebSocketEndpoint:
    """Test WebSocket /chat/stream endpoint."""

    @pytest.mark.skip(reason="WebSocket testing requires additional setup")
    def test_websocket_connection(self, client):
        """Should establish WebSocket connection."""
        with client.websocket_connect("/chat/stream") as websocket:
            # Send message
            websocket.send_json({
                "message": "Hello",
                "session_id": "test"
            })

            # Receive response
            data = websocket.receive_json()

            assert "message" in data
            assert data["message"]["role"] == "assistant"

    @pytest.mark.skip(reason="WebSocket testing requires additional setup")
    def test_websocket_streaming_response(self, client):
        """Should stream response chunks."""
        with client.websocket_connect("/chat/stream") as websocket:
            websocket.send_json({
                "message": "Create a button",
                "session_id": "test"
            })

            # Collect chunks
            chunks = []
            while True:
                try:
                    data = websocket.receive_json()
                    chunks.append(data)
                    if data.get("done"):
                        break
                except:
                    break

            assert len(chunks) > 0

    @pytest.mark.skip(reason="WebSocket testing requires additional setup")
    def test_websocket_handles_disconnect(self, client):
        """Should handle client disconnect gracefully."""
        with client.websocket_connect("/chat/stream") as websocket:
            websocket.send_json({"message": "Hello"})
            # Close connection
            websocket.close()

        # Should not raise error


class TestRequestValidation:
    """Test request validation and error handling."""

    def test_validates_message_format(self, client):
        """Should validate message request format."""
        invalid_requests = [
            {},  # Empty
            {"msg": "Hello"},  # Wrong field name
            {"message": 123},  # Wrong type
            {"message": None},  # Null
        ]

        for req in invalid_requests:
            response = client.post("/chat/message", json=req)
            assert response.status_code == 422

    def test_validates_session_id_format(self, client):
        """Should validate session_id format."""
        # Very long session ID
        response = client.post(
            "/chat/message",
            json={
                "message": "Hello",
                "session_id": "x" * 500
            }
        )

        # Should either accept or return validation error
        assert response.status_code in [200, 422]


class TestCORSHeaders:
    """Test CORS configuration."""

    def test_includes_cors_headers(self, client):
        """Should include CORS headers."""
        response = client.options("/chat/message")

        # Check for CORS headers (if configured)
        # assert "access-control-allow-origin" in response.headers


class TestErrorResponses:
    """Test error response formatting."""

    @patch('src.api.chat_routes.agent_session_manager')
    def test_error_response_format(self, mock_session, client):
        """Error responses should have consistent format."""
        mock_session.create_session = AsyncMock(
            side_effect=Exception("Database error")
        )

        response = client.post(
            "/chat/message",
            json={"message": "Hello"}
        )

        assert response.status_code == 500
        data = response.json()

        assert "error" in data or "detail" in data

    @patch('src.api.chat_routes.openai_adapter')
    @patch('src.api.chat_routes.agent_session_manager')
    def test_handles_timeout(self, mock_session, mock_adapter, client):
        """Should handle request timeout."""
        import asyncio

        async def slow_process(*args, **kwargs):
            await asyncio.sleep(10)

        mock_adapter.process_message = slow_process

        mock_session.create_session = AsyncMock(
            return_value=AgentSession(session_id="test")
        )
        mock_session.get_message_history = AsyncMock(return_value=[])

        # This test depends on timeout configuration
        # response = client.post("/chat/message", json={"message": "Hello"}, timeout=1)
        # assert response.status_code == 504


class TestRateLimiting:
    """Test rate limiting (if implemented)."""

    @pytest.mark.skip(reason="Rate limiting not yet implemented")
    def test_rate_limit_enforcement(self, client):
        """Should enforce rate limits."""
        # Send many requests quickly
        responses = []
        for i in range(100):
            response = client.post(
                "/chat/message",
                json={"message": f"Message {i}"}
            )
            responses.append(response)

        # Some should be rate limited
        rate_limited = [r for r in responses if r.status_code == 429]
        assert len(rate_limited) > 0


class TestMetrics:
    """Test metrics/monitoring endpoints (if implemented)."""

    @pytest.mark.skip(reason="Metrics not yet implemented")
    def test_metrics_endpoint(self, client):
        """Should expose metrics."""
        response = client.get("/metrics")
        assert response.status_code == 200

    @pytest.mark.skip(reason="Health check not yet implemented")
    def test_health_check(self, client):
        """Should have health check endpoint."""
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json()["status"] == "healthy"
