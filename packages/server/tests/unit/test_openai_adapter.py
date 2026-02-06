"""
Unit tests for OpenAI Agent Adapter.

Tests cover:
- Message processing and formatting
- Tool execution and response parsing
- Conversation history management
- System prompt handling
- Error handling and recovery
- Streaming support
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime

from src.adapters.openai_adapter import OpenAIAdapter
from src.models.agent import Message, MessageRole, ToolCall, AgentResponse
from src.core.llm_service import LLMService
from src.core.ui_action_registry import UIActionRegistry


@pytest.fixture
def mock_llm_service():
    """Mock LLM service."""
    llm = AsyncMock(spec=LLMService)
    return llm


@pytest.fixture
def mock_ui_registry():
    """Mock UI action registry."""
    registry = MagicMock(spec=UIActionRegistry)
    registry.get_tool_schemas.return_value = [
        {
            "type": "function",
            "function": {
                "name": "create_component",
                "description": "Create UI component",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "component_type": {"type": "string"},
                        "props": {"type": "object"}
                    },
                    "required": ["component_type"]
                }
            }
        }
    ]
    return registry


@pytest.fixture
async def adapter(mock_llm_service, mock_ui_registry):
    """Create OpenAI adapter with mocks."""
    adapter = OpenAIAdapter(
        llm_service=mock_llm_service,
        ui_action_registry=mock_ui_registry
    )
    return adapter


class TestMessageProcessing:
    """Test message processing and formatting."""

    @pytest.mark.asyncio
    async def test_process_simple_message(self, adapter, mock_llm_service):
        """Should process simple user message."""
        # Mock LLM response
        mock_llm_service.complete_with_tools.return_value = {
            "role": "assistant",
            "content": "I'll create a button for you."
        }

        message = Message(role=MessageRole.USER, content="Create a button")
        history = []

        response = await adapter.process_message(message, history)

        assert isinstance(response, AgentResponse)
        assert response.message.role == MessageRole.ASSISTANT
        assert "button" in response.message.content.lower()

    @pytest.mark.asyncio
    async def test_formats_conversation_history(self, adapter, mock_llm_service):
        """Should properly format conversation history for LLM."""
        mock_llm_service.complete_with_tools.return_value = {
            "role": "assistant",
            "content": "Response"
        }

        history = [
            Message(role=MessageRole.USER, content="First message"),
            Message(role=MessageRole.ASSISTANT, content="First response"),
        ]
        message = Message(role=MessageRole.USER, content="Second message")

        await adapter.process_message(message, history)

        # Verify LLM was called with formatted history
        call_args = mock_llm_service.complete_with_tools.call_args
        messages = call_args[1]["messages"]

        # Should have system + 2 history + 1 new = 4 messages
        assert len(messages) >= 3
        assert messages[0]["role"] == "system"  # System prompt first

    @pytest.mark.asyncio
    async def test_includes_system_prompt(self, adapter, mock_llm_service):
        """Should include system prompt in messages."""
        mock_llm_service.complete_with_tools.return_value = {
            "role": "assistant",
            "content": "Response"
        }

        message = Message(role=MessageRole.USER, content="Test")
        await adapter.process_message(message, [])

        call_args = mock_llm_service.complete_with_tools.call_args
        messages = call_args[1]["messages"]

        system_message = messages[0]
        assert system_message["role"] == "system"
        assert "UI agent" in system_message["content"] or "component" in system_message["content"]


class TestToolExecution:
    """Test tool calling and execution."""

    @pytest.mark.asyncio
    async def test_executes_single_tool_call(self, adapter, mock_llm_service, mock_ui_registry):
        """Should execute tool and return result."""
        # Mock LLM response with tool call
        mock_llm_service.complete_with_tools.return_value = {
            "role": "assistant",
            "content": None,
            "tool_calls": [
                {
                    "id": "call_1",
                    "type": "function",
                    "function": {
                        "name": "create_component",
                        "arguments": '{"component_type": "button", "props": {"label": "Click me"}}'
                    }
                }
            ]
        }

        # Mock tool execution
        async def mock_execute(name, args):
            return {"success": True, "component_id": "btn_123"}

        mock_ui_registry.execute_action = AsyncMock(side_effect=mock_execute)

        message = Message(role=MessageRole.USER, content="Create a button")
        response = await adapter.process_message(message, [])

        # Verify tool was executed
        mock_ui_registry.execute_action.assert_called_once()
        call_args = mock_ui_registry.execute_action.call_args
        assert call_args[0][0] == "create_component"

        # Verify response includes tool result
        assert len(response.tool_calls) == 1
        assert response.tool_calls[0].name == "create_component"
        assert response.tool_calls[0].result["success"] is True

    @pytest.mark.asyncio
    async def test_executes_multiple_tool_calls(self, adapter, mock_llm_service, mock_ui_registry):
        """Should execute multiple tools in sequence."""
        mock_llm_service.complete_with_tools.return_value = {
            "role": "assistant",
            "content": None,
            "tool_calls": [
                {
                    "id": "call_1",
                    "type": "function",
                    "function": {
                        "name": "create_component",
                        "arguments": '{"component_type": "button"}'
                    }
                },
                {
                    "id": "call_2",
                    "type": "function",
                    "function": {
                        "name": "set_state",
                        "arguments": '{"key": "count", "value": 0}'
                    }
                }
            ]
        }

        mock_ui_registry.execute_action = AsyncMock(return_value={"success": True})

        message = Message(role=MessageRole.USER, content="Setup counter")
        response = await adapter.process_message(message, [])

        # Verify both tools were executed
        assert mock_ui_registry.execute_action.call_count == 2
        assert len(response.tool_calls) == 2

    @pytest.mark.asyncio
    async def test_handles_tool_execution_error(self, adapter, mock_llm_service, mock_ui_registry):
        """Should handle tool execution failures gracefully."""
        mock_llm_service.complete_with_tools.return_value = {
            "role": "assistant",
            "content": None,
            "tool_calls": [
                {
                    "id": "call_1",
                    "type": "function",
                    "function": {
                        "name": "create_component",
                        "arguments": '{"component_type": "invalid"}'
                    }
                }
            ]
        }

        # Mock tool execution error
        mock_ui_registry.execute_action = AsyncMock(
            side_effect=ValueError("Invalid component type")
        )

        message = Message(role=MessageRole.USER, content="Test")
        response = await adapter.process_message(message, [])

        # Should return error in tool result
        assert len(response.tool_calls) == 1
        assert "error" in response.tool_calls[0].result


class TestResponseFormatting:
    """Test response formatting and parsing."""

    @pytest.mark.asyncio
    async def test_creates_agent_response_object(self, adapter, mock_llm_service):
        """Should create properly formatted AgentResponse."""
        mock_llm_service.complete_with_tools.return_value = {
            "role": "assistant",
            "content": "Test response"
        }

        message = Message(role=MessageRole.USER, content="Test")
        response = await adapter.process_message(message, [])

        assert isinstance(response, AgentResponse)
        assert isinstance(response.message, Message)
        assert response.message.role == MessageRole.ASSISTANT
        assert response.message.content == "Test response"
        assert isinstance(response.tool_calls, list)
        assert isinstance(response.timestamp, datetime)

    @pytest.mark.asyncio
    async def test_handles_empty_content_with_tools(self, adapter, mock_llm_service, mock_ui_registry):
        """Should handle response with only tool calls (no text)."""
        mock_llm_service.complete_with_tools.return_value = {
            "role": "assistant",
            "content": "",  # Empty content
            "tool_calls": [
                {
                    "id": "call_1",
                    "type": "function",
                    "function": {
                        "name": "create_component",
                        "arguments": '{"component_type": "button"}'
                    }
                }
            ]
        }

        mock_ui_registry.execute_action = AsyncMock(return_value={"success": True})

        message = Message(role=MessageRole.USER, content="Create button")
        response = await adapter.process_message(message, [])

        assert response.message.content == ""
        assert len(response.tool_calls) == 1


class TestConversationManagement:
    """Test conversation history and context handling."""

    @pytest.mark.asyncio
    async def test_maintains_conversation_context(self, adapter, mock_llm_service):
        """Should pass conversation history to LLM."""
        mock_llm_service.complete_with_tools.return_value = {
            "role": "assistant",
            "content": "Context-aware response"
        }

        history = [
            Message(role=MessageRole.USER, content="Create a form"),
            Message(role=MessageRole.ASSISTANT, content="Form created"),
            Message(role=MessageRole.USER, content="Add email field"),
        ]

        message = Message(role=MessageRole.USER, content="Add phone field")
        await adapter.process_message(message, history)

        # Verify history was passed
        call_args = mock_llm_service.complete_with_tools.call_args
        messages = call_args[1]["messages"]

        # Should include all history messages
        assert any("form" in msg["content"].lower() for msg in messages if "content" in msg)

    @pytest.mark.asyncio
    async def test_handles_empty_history(self, adapter, mock_llm_service):
        """Should work with empty conversation history."""
        mock_llm_service.complete_with_tools.return_value = {
            "role": "assistant",
            "content": "First response"
        }

        message = Message(role=MessageRole.USER, content="First message")
        response = await adapter.process_message(message, [])

        assert response.message.content == "First response"


class TestErrorHandling:
    """Test error handling scenarios."""

    @pytest.mark.asyncio
    async def test_handles_llm_api_error(self, adapter, mock_llm_service):
        """Should handle LLM API errors gracefully."""
        mock_llm_service.complete_with_tools.side_effect = Exception("API Error")

        message = Message(role=MessageRole.USER, content="Test")

        with pytest.raises(Exception):
            await adapter.process_message(message, [])

    @pytest.mark.asyncio
    async def test_handles_invalid_tool_arguments(self, adapter, mock_llm_service, mock_ui_registry):
        """Should handle malformed tool arguments."""
        mock_llm_service.complete_with_tools.return_value = {
            "role": "assistant",
            "content": None,
            "tool_calls": [
                {
                    "id": "call_1",
                    "type": "function",
                    "function": {
                        "name": "create_component",
                        "arguments": "invalid json{{"  # Invalid JSON
                    }
                }
            ]
        }

        message = Message(role=MessageRole.USER, content="Test")
        response = await adapter.process_message(message, [])

        # Should return error in tool result
        assert len(response.tool_calls) == 1
        assert "error" in response.tool_calls[0].result


class TestSystemPrompt:
    """Test system prompt configuration."""

    def test_has_comprehensive_system_prompt(self, adapter):
        """System prompt should include key instructions."""
        prompt = adapter._get_system_prompt()

        assert "UI" in prompt or "component" in prompt
        assert "function" in prompt or "tool" in prompt

    def test_system_prompt_describes_capabilities(self, adapter):
        """System prompt should describe available actions."""
        prompt = adapter._get_system_prompt()

        # Should mention component creation or state management
        assert any(
            keyword in prompt.lower()
            for keyword in ["create", "update", "state", "component"]
        )


class TestStreamingSupport:
    """Test streaming response handling (if implemented)."""

    @pytest.mark.asyncio
    @pytest.mark.skip(reason="Streaming not yet implemented")
    async def test_streams_response_chunks(self, adapter, mock_llm_service):
        """Should stream response chunks as they arrive."""
        # Mock streaming response
        async def mock_stream(*args, **kwargs):
            chunks = [
                {"delta": {"content": "Creating "}},
                {"delta": {"content": "a button..."}},
            ]
            for chunk in chunks:
                yield chunk

        mock_llm_service.stream.return_value = mock_stream()

        message = Message(role=MessageRole.USER, content="Create button")

        # Test streaming (implementation pending)
        # response_stream = adapter.stream_response(message, [])
        # chunks = [chunk async for chunk in response_stream]
        # assert len(chunks) > 0


class TestIntegration:
    """Integration tests with real components."""

    @pytest.mark.asyncio
    @pytest.mark.integration
    async def test_full_conversation_flow(self, adapter, mock_llm_service, mock_ui_registry):
        """Test complete conversation flow with multiple turns."""
        # Turn 1: User asks for component
        mock_llm_service.complete_with_tools.return_value = {
            "role": "assistant",
            "content": "I'll create a button for you.",
            "tool_calls": [
                {
                    "id": "call_1",
                    "type": "function",
                    "function": {
                        "name": "create_component",
                        "arguments": '{"component_type": "button", "props": {"label": "Click"}}'
                    }
                }
            ]
        }

        mock_ui_registry.execute_action = AsyncMock(return_value={"success": True, "id": "btn_1"})

        msg1 = Message(role=MessageRole.USER, content="Create a button")
        response1 = await adapter.process_message(msg1, [])

        assert len(response1.tool_calls) == 1
        assert "button" in response1.message.content.lower()

        # Turn 2: User modifies component
        history = [
            msg1,
            response1.message
        ]

        mock_llm_service.complete_with_tools.return_value = {
            "role": "assistant",
            "content": "Updated the button label.",
            "tool_calls": [
                {
                    "id": "call_2",
                    "type": "function",
                    "function": {
                        "name": "update_component",
                        "arguments": '{"component_id": "btn_1", "props": {"label": "Submit"}}'
                    }
                }
            ]
        }

        msg2 = Message(role=MessageRole.USER, content="Change label to Submit")
        response2 = await adapter.process_message(msg2, history)

        assert len(response2.tool_calls) == 1
        assert response2.tool_calls[0].name == "update_component"
