"""
Unit tests for OpenAIAdapter
"""

import pytest
from unittest.mock import AsyncMock, MagicMock

from src.adapters.openai_adapter import OpenAIAdapter
from src.models.message import MessageRole, MessageType
from src.models.agent import Message, ToolCall, AgentResponse
from src.services.llm_service import LLMService
from src.core.ui_action_registry import UIActionRegistry


@pytest.fixture
def mock_llm():
    svc = AsyncMock(spec=LLMService)
    svc.complete = AsyncMock(return_value={"content": "Hello!", "tool_calls": []})
    svc.complete_with_tools = AsyncMock(return_value={
        "message": {"content": "Done.", "tool_calls": []}
    })
    return svc


@pytest.fixture
def mock_actions():
    reg = MagicMock()
    reg.get_actions.return_value = []
    reg.get_action.return_value = None
    reg.actions = {}
    reg.execute_action = AsyncMock(side_effect=ValueError("Action not found"))
    return reg


@pytest.fixture
def mock_sessions():
    mgr = AsyncMock()
    mgr.get_session = AsyncMock(return_value=None)
    mgr.create_session = AsyncMock()
    mgr.add_message = AsyncMock()
    return mgr


@pytest.fixture
def adapter(mock_llm, mock_actions, mock_sessions):
    return OpenAIAdapter(
        llm_service=mock_llm,
        ui_actions=mock_actions,
        session_manager=mock_sessions,
    )


class TestMessageProcessing:
    @pytest.mark.asyncio
    async def test_send_message_calls_llm(self, adapter, mock_llm):
        mock_llm.complete_with_tools.return_value = {
            "message": {"content": "I'll help.", "tool_calls": []}
        }
        resp = await adapter.send_message("s1", "Test")
        assert resp.message == "I'll help."
        assert mock_llm.complete_with_tools.called

    @pytest.mark.asyncio
    async def test_send_message_includes_system_prompt(self, adapter, mock_llm):
        mock_llm.complete_with_tools.return_value = {
            "message": {"content": "Done.", "tool_calls": []}
        }
        await adapter.send_message("s1", "Test")
        call_kwargs = mock_llm.complete_with_tools.call_args.kwargs
        messages = call_kwargs.get("messages", [])
        assert messages[0]["role"] == "system"

    @pytest.mark.asyncio
    async def test_send_message_with_history(self, adapter, mock_llm, mock_sessions):
        mock_sessions.get_session.return_value = MagicMock(
            messages=[Message(type=MessageType.CONNECT, role=MessageRole.USER, content="Hi")]
        )
        mock_llm.complete_with_tools.return_value = {
            "message": {"content": "Hi back!", "tool_calls": []}
        }
        await adapter.send_message("s1", "Hello again")
        call_kwargs = mock_llm.complete_with_tools.call_args.kwargs
        messages = call_kwargs.get("messages", [])
        assert len(messages) >= 2


class TestToolExecution:
    @pytest.mark.asyncio
    async def test_execute_tool_calls_handler(self, adapter, mock_actions):
        mock_actions.execute_action = AsyncMock(return_value={"success": True})
        result = await adapter.execute_tool("create_component", {"type": "button"}, "s1")
        assert result["success"] is True

    @pytest.mark.asyncio
    async def test_execute_unknown_tool_raises(self, adapter, mock_actions):
        mock_actions.execute_action = AsyncMock(side_effect=ValueError("Action not found"))
        with pytest.raises(ValueError):
            await adapter.execute_tool("nonexistent", {}, "s1")


class TestResponseFormatting:
    @pytest.mark.asyncio
    async def test_creates_agent_response(self, adapter, mock_llm):
        mock_llm.complete_with_tools.return_value = {
            "message": {"content": "Done.", "tool_calls": []}
        }
        resp = await adapter.send_message("s1", "Test")
        assert isinstance(resp, AgentResponse)
        assert resp.message == "Done."

    @pytest.mark.asyncio
    async def test_empty_content_with_tools(self, adapter, mock_llm):
        mock_llm.complete_with_tools.return_value = {
            "message": {"content": "", "tool_calls": [
                {"id": "c1", "function": {"name": "create", "arguments": "{}"}}
            ]}
        }
        resp = await adapter.send_message("s1", "Create")
        assert resp is not None


class TestConversationManagement:
    @pytest.mark.asyncio
    async def test_get_history(self, adapter, mock_sessions):
        mock_sessions.get_session.return_value = MagicMock(
            messages=[
                Message(type=MessageType.CONNECT, role=MessageRole.USER, content="Hi"),
                Message(type=MessageType.CONNECT, role=MessageRole.ASSISTANT, content="Hello!"),
            ]
        )
        history = await adapter.get_history("s1")
        assert len(history) == 2

    @pytest.mark.asyncio
    async def test_clear_history(self, adapter, mock_sessions):
        await adapter.clear_history("s1")
        mock_sessions.clear_session.assert_called_once_with("s1")


class TestErrorHandling:
    @pytest.mark.asyncio
    async def test_handles_llm_error(self, adapter, mock_llm):
        mock_llm.complete_with_tools.side_effect = Exception("API down")
        resp = await adapter.send_message("s1", "Test")
        assert resp.error is not None

    @pytest.mark.asyncio
    async def test_handles_invalid_tool(self, adapter, mock_actions):
        mock_actions.execute_action = AsyncMock(side_effect=ValueError("not found"))
        with pytest.raises(ValueError):
            await adapter.execute_tool("bad", {}, "s1")


class TestSystemPrompt:
    def test_build_system_prompt(self, adapter):
        prompt = adapter._build_system_prompt()
        assert "AI assistant" in prompt
        assert "UI components" in prompt

    def test_system_prompt_includes_actions(self, adapter, mock_actions):
        from src.core.ui_action_registry import UIAction
        mock_actions.get_actions.return_value = [
            UIAction(name="create_component", description="Create a component", schema={})
        ]
        prompt = adapter._build_system_prompt()
        assert "create_component" in prompt
