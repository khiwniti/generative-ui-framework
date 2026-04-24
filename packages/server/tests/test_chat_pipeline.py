"""
Integration tests for the chat pipeline: chat -> agent adapter -> LLM -> response.
"""

import pytest
from unittest.mock import AsyncMock, patch, MagicMock

from src.api.chat_routes import ChatRequest, ChatResponse, chat
from src.core.agent_session_manager import AgentSessionManager
from src.services.llm_service import LLMService
from src.models.agent import AgentResponse, ToolCall


# -- LLMService stub tests ----------------------------------------------------

@pytest.mark.asyncio
async def test_llm_service_complete_returns_content():
    svc = LLMService()
    result = await svc.complete(
        messages=[{"role": "user", "content": "hello"}],
        model="test-model",
    )
    assert result["model"] == "test-model"
    assert "hello" in result["content"]
    assert result["tool_calls"] == []


@pytest.mark.asyncio
async def test_llm_service_complete_with_tools_returns_tools():
    svc = LLMService()
    tools = [{"type": "function", "function": {"name": "create_component"}}]
    result = await svc.complete_with_tools(
        messages=[{"role": "user", "content": "make a button"}],
        tools=tools,
    )
    assert "message" in result
    assert "content" in result["message"]
    assert "tool_calls" in result["message"]


@pytest.mark.asyncio
async def test_llm_service_stream_yields_chunk():
    svc = LLMService()
    chunks = []
    async for chunk in svc.stream(
        messages=[{"role": "user", "content": "stream me"}],
    ):
        chunks.append(chunk)
    assert len(chunks) == 1
    assert "stream me" in chunks[0]


# -- AgentSessionManager tests ------------------------------------------------

@pytest.mark.asyncio
async def test_session_create_and_get():
    mgr = AgentSessionManager()
    session = await mgr.create_session("test-1", {"model": "gpt-4"})
    assert session.session_id == "test-1"
    assert session.agent_config["model"] == "gpt-4"

    retrieved = await mgr.get_session("test-1")
    assert retrieved is not None
    assert retrieved.session_id == "test-1"


@pytest.mark.asyncio
async def test_session_add_message():
    mgr = AgentSessionManager()
    await mgr.create_session("test-2")
    from src.models.message import Message, MessageType, MessageRole, MessageType
    await mgr.add_message(
        "test-2",
        Message(type=MessageType.AGENT_RESPONSE, role=MessageRole.USER, content="hello"),
    )
    session = await mgr.get_session("test-2")
    assert len(session.messages) == 1
    assert session.messages[0].content == "hello"


@pytest.mark.asyncio
async def test_session_close_removes():
    mgr = AgentSessionManager()
    await mgr.create_session("test-3")
    await mgr.close_session("test-3")
    assert await mgr.get_session("test-3") is None


# -- Chat route tests ---------------------------------------------------------
@pytest.mark.asyncio
async def test_chat_returns_agent_response():
    """Chat endpoint routes through mock adapter and returns response."""
    from src.api.chat_routes import set_agent_adapter, chat
    from unittest.mock import AsyncMock

    mock_response = AgentResponse(
        message="Here is your component",
        tool_calls=[
            ToolCall(
                name="create_component",
                arguments={"component_type": "button", "id": "btn-1"},
                result={"status": "ok"},
            )
        ],
    )
    mock_adapter = AsyncMock()
    mock_adapter.send_message.return_value = mock_response
    set_agent_adapter(mock_adapter)

    # Mock request
    mock_req = AsyncMock()
    mock_req.headers = {}
    mock_req.query_params = {}

    request = ChatRequest(session_id="sess-1", message="Create a button")
    response = await chat(request, mock_req)

    assert isinstance(response, ChatResponse)
    assert response.message == "Here is your component"
    assert len(response.tool_calls) == 1
    assert response.tool_calls[0]["name"] == "create_component"
    assert response.error is None

    mock_adapter.send_message.assert_awaited_once_with(
        session_id="sess-1",
        message="Create a button",
        context=None,
    )


@pytest.mark.asyncio
async def test_chat_returns_error_when_adapter_fails():
    from src.api.chat_routes import set_agent_adapter, chat
    from unittest.mock import AsyncMock

    mock_response = AgentResponse(
        message="",
        error="LLM service unavailable",
    )
    mock_adapter = AsyncMock()
    mock_adapter.send_message.return_value = mock_response
    set_agent_adapter(mock_adapter)

    mock_req = AsyncMock()
    mock_req.headers = {}
    mock_req.query_params = {}

    request = ChatRequest(session_id="sess-2", message="test")
    response = await chat(request, mock_req)

    assert response.error == "LLM service unavailable"
    assert response.message == ""
