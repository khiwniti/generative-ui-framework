"""
Unit tests for chat_routes
"""

import pytest
from unittest.mock import AsyncMock, MagicMock
from pydantic import ValidationError
from fastapi import HTTPException

from src.api import chat_routes
from src.api.chat_routes import ChatRequest, ChatResponse
from src.models.agent import AgentResponse, ToolCall
from src.models.message import Message, MessageType, MessageRole, MessageType


@pytest.fixture
def mock_agent_adapter():
    adapter = AsyncMock()
    chat_routes.set_agent_adapter(adapter)
    chat_routes.set_security_middleware(None, None, None)
    return adapter


@pytest.fixture
def mock_req():
    r = MagicMock()
    r.headers = {}
    r.query_params = {}
    return r


class TestChatEndpoint:
    @pytest.mark.asyncio
    async def test_send_message_returns_response(self, mock_agent_adapter, mock_req):
        mock_agent_adapter.send_message.return_value = AgentResponse(
            message="Hello!", tool_calls=[], session_id="test-session",
        )
        from src.api.chat_routes import chat
        result = await chat(ChatRequest(session_id="test-session", message="Hi"), mock_req)
        assert result.message == "Hello!"

    @pytest.mark.asyncio
    async def test_send_message_with_tool_calls(self, mock_agent_adapter, mock_req):
        mock_agent_adapter.send_message.return_value = AgentResponse(
            message="Created a button",
            tool_calls=[ToolCall(name="create_component", arguments={"type": "button"}, result={"id": "btn-1"})],
            session_id="test-session",
        )
        from src.api.chat_routes import chat
        result = await chat(ChatRequest(session_id="test-session", message="Create button"), mock_req)
        assert len(result.tool_calls) == 1

    def test_send_message_validates_input(self):
        from pydantic import ValidationError
        with pytest.raises(ValidationError):
            ChatRequest()

    def test_send_message_accepts_empty_message(self):
        req = ChatRequest(session_id="test", message="")
        assert req.message == ""

    @pytest.mark.asyncio
    async def test_send_message_handles_adapter_error(self, mock_agent_adapter, mock_req):
        mock_agent_adapter.send_message.side_effect = Exception("Adapter failed")
        from src.api.chat_routes import chat
        with pytest.raises(HTTPException) as exc_info:
            await chat(ChatRequest(session_id="test-session", message="Hi"), mock_req)
        assert exc_info.value.status_code == 500

    @pytest.mark.asyncio
    async def test_send_message_unconfigured_adapter(self, mock_req):
        chat_routes.set_agent_adapter(None)
        from src.api.chat_routes import chat
        with pytest.raises(HTTPException) as exc_info:
            await chat(ChatRequest(session_id="test", message="Hi"), mock_req)
        assert exc_info.value.status_code == 503


class TestHistoryEndpoint:
    @pytest.mark.asyncio
    async def test_get_history_returns_messages(self, mock_agent_adapter, mock_req):
        mock_agent_adapter.get_history.return_value = [
            Message(type=MessageType.CONNECT, role=MessageRole.USER, content="Hi"),
        ]
        from src.api.chat_routes import get_history
        result = await get_history("test-session", mock_req)
        assert len(result["messages"]) == 1

    @pytest.mark.asyncio
    async def test_get_nonexistent_history(self, mock_agent_adapter, mock_req):
        mock_agent_adapter.get_history.return_value = []
        from src.api.chat_routes import get_history
        result = await get_history("nonexistent", mock_req)
        assert result["messages"] == []


class TestClearHistoryEndpoint:
    @pytest.mark.asyncio
    async def test_clear_history(self, mock_agent_adapter, mock_req):
        mock_agent_adapter.clear_history.return_value = None
        from src.api.chat_routes import clear_history
        result = await clear_history("test-session", mock_req)
        assert result["status"] == "cleared"

    @pytest.mark.asyncio
    async def test_clear_history_handles_error(self, mock_agent_adapter, mock_req):
        mock_agent_adapter.clear_history.side_effect = Exception("Failed")
        from src.api.chat_routes import clear_history
        with pytest.raises(HTTPException):
            await clear_history("test-session", mock_req)


class TestErrorResponses:
    def test_error_response_format(self):
        resp = ChatResponse(session_id="test", message="", error="Something went wrong")
        assert resp.error == "Something went wrong"

    @pytest.mark.asyncio
    async def test_handles_timeout(self, mock_agent_adapter, mock_req):
        import asyncio
        async def slow_response(*args, **kwargs):
            await asyncio.sleep(100)
        mock_agent_adapter.send_message.side_effect = slow_response
        from src.api.chat_routes import chat
        with pytest.raises(asyncio.TimeoutError):
            await asyncio.wait_for(
                chat(ChatRequest(session_id="test", message="Hi"), mock_req),
                timeout=0.1
            )
