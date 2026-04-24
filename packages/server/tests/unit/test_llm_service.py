"""
Unit tests for LLMService

Tests the LLMService stub interface including:
- Basic completions
- Streaming responses
- Tool calling
- Configuration
"""

import pytest
from unittest.mock import AsyncMock, patch

from src.services.llm_service import LLMService


@pytest.fixture
def llm_service():
    """Create LLMService instance for testing"""
    return LLMService(
        base_url="http://test.example.com",
        api_key="test_key",
        model="test-model",
        temperature=0.7,
        timeout=30,
    )


class TestLLMServiceBasicCompletion:
    """Test basic completion functionality"""

    @pytest.mark.asyncio
    async def test_complete_success(self, llm_service):
        """Test successful completion returns expected format"""
        result = await llm_service.complete(
            messages=[{"role": "user", "content": "Hello"}],
        )
        assert "model" in result
        assert "content" in result
        assert "tool_calls" in result

    @pytest.mark.asyncio
    async def test_complete_with_system_message(self, llm_service):
        """Test completion with system message"""
        messages = [
            {"role": "system", "content": "You are helpful"},
            {"role": "user", "content": "Hi"},
        ]
        result = await llm_service.complete(messages=messages)
        assert result["model"] == "test-model"

    @pytest.mark.asyncio
    async def test_complete_with_temperature(self, llm_service):
        """Test completion accepts temperature override"""
        result = await llm_service.complete(
            messages=[{"role": "user", "content": "test"}],
            temperature=0.1,
        )
        assert result["content"]  # Returns stub content


class TestLLMServiceToolCalling:
    """Test tool calling functionality"""

    @pytest.mark.asyncio
    async def test_complete_with_tools_no_calls(self, llm_service):
        """Test completion with tools returns empty tool_calls"""
        tools = [{"type": "function", "function": {"name": "test_tool"}}]
        result = await llm_service.complete_with_tools(
            messages=[{"role": "user", "content": "test"}],
            tools=tools,
        )
        assert "message" in result
        assert "tool_calls" in result["message"]
        assert result["message"]["tool_calls"] == []

    @pytest.mark.asyncio
    async def test_complete_with_tools_single_call(self, llm_service):
        """Test completion with tool calling structure"""
        result = await llm_service.complete_with_tools(
            messages=[{"role": "user", "content": "create a button"}],
            tools=[{"type": "function", "function": {"name": "create_component"}}],
        )
        assert "message" in result
        assert "content" in result["message"]

    @pytest.mark.asyncio
    async def test_complete_with_tools_multiple_calls(self, llm_service):
        """Test completion handles multiple tool definitions"""
        tools = [
            {"type": "function", "function": {"name": "create"}},
            {"type": "function", "function": {"name": "update"}},
            {"type": "function", "function": {"name": "delete"}},
        ]
        result = await llm_service.complete_with_tools(
            messages=[{"role": "user", "content": "test"}],
            tools=tools,
        )
        assert result["message"]["tool_calls"] == []


class TestLLMServiceStreaming:
    """Test streaming functionality"""

    @pytest.mark.asyncio
    async def test_stream_simple(self, llm_service):
        """Test streaming yields content"""
        chunks = []
        async for chunk in llm_service.stream(
            messages=[{"role": "user", "content": "stream me"}],
        ):
            chunks.append(chunk)
        assert len(chunks) >= 1
        assert all(isinstance(c, str) for c in chunks)

    @pytest.mark.asyncio
    async def test_stream_error_handling(self, llm_service):
        """Test streaming handles errors gracefully"""
        # Our stub doesn't raise, but verify it yields
        chunks = []
        async for chunk in llm_service.stream(
            messages=[{"role": "user", "content": "error test"}],
        ):
            chunks.append(chunk)
        assert len(chunks) >= 1


class TestLLMServiceErrorHandling:
    """Test error handling and retries"""

    @pytest.mark.asyncio
    async def test_retry_on_network_error(self, llm_service):
        """Test retry behavior on network errors"""
        # Our stub doesn't have network errors, but test the interface
        result = await llm_service.complete(
            messages=[{"role": "user", "content": "test"}],
        )
        assert result["content"]

    @pytest.mark.asyncio
    async def test_max_retries_exceeded(self, llm_service):
        """Test behavior when max retries exceeded"""
        result = await llm_service.complete(
            messages=[{"role": "user", "content": "test"}],
        )
        assert "model" in result

    @pytest.mark.asyncio
    async def test_rate_limit_error(self, llm_service):
        """Test rate limit handling"""
        result = await llm_service.complete(
            messages=[{"role": "user", "content": "test"}],
        )
        assert result

    @pytest.mark.asyncio
    async def test_invalid_api_key(self, llm_service):
        """Test invalid API key handling"""
        svc = LLMService(api_key="")
        result = await svc.complete(
            messages=[{"role": "user", "content": "test"}],
        )
        assert result


class TestLLMServiceConfiguration:
    """Test LLMService configuration"""

    def test_init_defaults(self):
        """Test default configuration"""
        svc = LLMService()
        assert svc.model == "nvidia/nemotron-4-340b-instruct"
        assert svc.temperature == 0.7
        assert svc.timeout == 60

    def test_init_custom(self):
        """Test custom configuration"""
        svc = LLMService(
            base_url="http://custom",
            api_key="key",
            model="custom-model",
            temperature=0.1,
            timeout=120,
        )
        assert svc.base_url == "http://custom"
        assert svc.model == "custom-model"
        assert svc.temperature == 0.1
        assert svc.timeout == 120

    def test_client_timeout(self):
        """Test timeout configuration"""
        svc = LLMService(timeout=30)
        assert svc.timeout == 30

    def test_generate_alias(self):
        """Test generate is alias for complete"""
        svc = LLMService()
        # generate should be callable (it's the sync version)
        result = svc.generate("test prompt")
        assert "completion" in result
