"""
Unit tests for LLMService

Tests the OpenAI-compatible LLM service client including:
- Basic completions
- Streaming responses
- Tool calling
- Error handling and retries
"""

import pytest
from unittest.mock import AsyncMock, Mock, patch
import httpx
from src.services.llm_service import LLMService
from src.models.agent import ToolCall, ToolCallResponse


@pytest.fixture
def llm_service():
    """Create LLMService instance for testing"""
    return LLMService(base_url="http://test.example.com", api_key="test_key")


@pytest.fixture
def mock_response():
    """Create mock HTTP response"""
    response = Mock(spec=httpx.Response)
    response.status_code = 200
    return response


class TestLLMServiceBasicCompletion:
    """Test basic completion functionality"""

    @pytest.mark.asyncio
    async def test_complete_success(self, llm_service, mock_response):
        """Test successful completion"""
        mock_response.json.return_value = {
            "choices": [{"message": {"content": "Hello, world!"}}]
        }

        with patch.object(llm_service.client, 'post', return_value=mock_response):
            result = await llm_service.complete([
                {"role": "user", "content": "Say hello"}
            ])

            assert result == "Hello, world!"

    @pytest.mark.asyncio
    async def test_complete_with_system_message(self, llm_service, mock_response):
        """Test completion with system message"""
        mock_response.json.return_value = {
            "choices": [{"message": {"content": "I am an assistant"}}]
        }

        with patch.object(llm_service.client, 'post', return_value=mock_response) as mock_post:
            result = await llm_service.complete([
                {"role": "system", "content": "You are helpful"},
                {"role": "user", "content": "Who are you?"}
            ])

            # Verify correct message format sent
            call_args = mock_post.call_args
            assert len(call_args[1]["json"]["messages"]) == 2

    @pytest.mark.asyncio
    async def test_complete_with_temperature(self, llm_service, mock_response):
        """Test completion with custom temperature"""
        mock_response.json.return_value = {
            "choices": [{"message": {"content": "Creative response"}}]
        }

        with patch.object(llm_service.client, 'post', return_value=mock_response) as mock_post:
            await llm_service.complete(
                [{"role": "user", "content": "Be creative"}],
                temperature=0.9
            )

            # Verify temperature parameter sent
            call_args = mock_post.call_args
            assert call_args[1]["json"]["temperature"] == 0.9


class TestLLMServiceToolCalling:
    """Test function/tool calling functionality"""

    @pytest.mark.asyncio
    async def test_complete_with_tools_no_calls(self, llm_service, mock_response):
        """Test tool calling when LLM doesn't use tools"""
        mock_response.json.return_value = {
            "choices": [{
                "message": {
                    "content": "I'll help with that",
                    "tool_calls": None
                }
            }]
        }

        with patch.object(llm_service.client, 'post', return_value=mock_response):
            result = await llm_service.complete_with_tools(
                messages=[{"role": "user", "content": "Help me"}],
                tools=[{
                    "type": "function",
                    "function": {
                        "name": "create_component",
                        "description": "Create UI component",
                        "parameters": {}
                    }
                }]
            )

            assert isinstance(result, ToolCallResponse)
            assert result.text == "I'll help with that"
            assert len(result.tool_calls) == 0

    @pytest.mark.asyncio
    async def test_complete_with_tools_single_call(self, llm_service, mock_response):
        """Test tool calling with single tool invocation"""
        mock_response.json.return_value = {
            "choices": [{
                "message": {
                    "content": "",
                    "tool_calls": [{
                        "id": "call_123",
                        "type": "function",
                        "function": {
                            "name": "create_component",
                            "arguments": '{"type": "button", "props": {"label": "Click me"}}'
                        }
                    }]
                }
            }]
        }

        with patch.object(llm_service.client, 'post', return_value=mock_response):
            result = await llm_service.complete_with_tools(
                messages=[{"role": "user", "content": "Create a button"}],
                tools=[{
                    "type": "function",
                    "function": {"name": "create_component", "parameters": {}}
                }]
            )

            assert len(result.tool_calls) == 1
            assert result.tool_calls[0].name == "create_component"
            assert result.tool_calls[0].parameters["type"] == "button"

    @pytest.mark.asyncio
    async def test_complete_with_tools_multiple_calls(self, llm_service, mock_response):
        """Test tool calling with multiple tool invocations"""
        mock_response.json.return_value = {
            "choices": [{
                "message": {
                    "content": "",
                    "tool_calls": [
                        {
                            "id": "call_1",
                            "type": "function",
                            "function": {
                                "name": "create_component",
                                "arguments": '{"type": "input"}'
                            }
                        },
                        {
                            "id": "call_2",
                            "type": "function",
                            "function": {
                                "name": "create_component",
                                "arguments": '{"type": "button"}'
                            }
                        }
                    ]
                }
            }]
        }

        with patch.object(llm_service.client, 'post', return_value=mock_response):
            result = await llm_service.complete_with_tools(
                messages=[{"role": "user", "content": "Create input and button"}],
                tools=[{"type": "function", "function": {"name": "create_component", "parameters": {}}}]
            )

            assert len(result.tool_calls) == 2
            assert result.tool_calls[0].parameters["type"] == "input"
            assert result.tool_calls[1].parameters["type"] == "button"


class TestLLMServiceStreaming:
    """Test streaming responses"""

    @pytest.mark.asyncio
    async def test_stream_simple(self, llm_service):
        """Test basic streaming"""
        async def mock_aiter_bytes():
            # Simulate SSE streaming
            yield b'data: {"choices":[{"delta":{"content":"Hello"}}]}\n\n'
            yield b'data: {"choices":[{"delta":{"content":" world"}}]}\n\n'
            yield b'data: [DONE]\n\n'

        mock_response = Mock()
        mock_response.aiter_bytes = mock_aiter_bytes
        mock_response.status_code = 200

        with patch.object(llm_service.client, 'stream', return_value=AsyncMock(__aenter__=AsyncMock(return_value=mock_response))):
            chunks = []
            async for chunk in llm_service.stream([{"role": "user", "content": "Say hello"}]):
                chunks.append(chunk)

            assert "Hello" in chunks
            assert " world" in chunks

    @pytest.mark.asyncio
    async def test_stream_error_handling(self, llm_service):
        """Test stream error handling"""
        async def mock_aiter_bytes():
            yield b'data: {"error": {"message": "Rate limit exceeded"}}\n\n'

        mock_response = Mock()
        mock_response.aiter_bytes = mock_aiter_bytes
        mock_response.status_code = 429

        with patch.object(llm_service.client, 'stream', return_value=AsyncMock(__aenter__=AsyncMock(return_value=mock_response))):
            with pytest.raises(Exception):  # Should raise on error status
                async for _ in llm_service.stream([{"role": "user", "content": "Test"}]):
                    pass


class TestLLMServiceErrorHandling:
    """Test error handling and retries"""

    @pytest.mark.asyncio
    async def test_retry_on_network_error(self, llm_service):
        """Test retry logic on network error"""
        attempt = 0

        async def mock_post(*args, **kwargs):
            nonlocal attempt
            attempt += 1
            if attempt < 3:
                raise httpx.NetworkError("Connection failed")
            # Success on third attempt
            response = Mock()
            response.status_code = 200
            response.json.return_value = {
                "choices": [{"message": {"content": "Success"}}]
            }
            return response

        with patch.object(llm_service.client, 'post', side_effect=mock_post):
            result = await llm_service.complete([{"role": "user", "content": "Test"}])
            assert result == "Success"
            assert attempt == 3  # Verify it retried

    @pytest.mark.asyncio
    async def test_max_retries_exceeded(self, llm_service):
        """Test that max retries are respected"""
        with patch.object(llm_service.client, 'post', side_effect=httpx.NetworkError("Persistent error")):
            with pytest.raises(httpx.NetworkError):
                await llm_service.complete([{"role": "user", "content": "Test"}])

    @pytest.mark.asyncio
    async def test_rate_limit_error(self, llm_service):
        """Test handling of rate limit errors"""
        mock_response = Mock()
        mock_response.status_code = 429
        mock_response.json.return_value = {"error": {"message": "Rate limit exceeded"}}

        with patch.object(llm_service.client, 'post', return_value=mock_response):
            with pytest.raises(Exception):  # Should raise on rate limit
                await llm_service.complete([{"role": "user", "content": "Test"}])

    @pytest.mark.asyncio
    async def test_invalid_api_key(self, llm_service):
        """Test handling of authentication errors"""
        mock_response = Mock()
        mock_response.status_code = 401
        mock_response.json.return_value = {"error": {"message": "Invalid API key"}}

        with patch.object(llm_service.client, 'post', return_value=mock_response):
            with pytest.raises(Exception):  # Should raise on auth error
                await llm_service.complete([{"role": "user", "content": "Test"}])


class TestLLMServiceConfiguration:
    """Test configuration and initialization"""

    def test_init_with_api_key(self):
        """Test initialization with API key"""
        service = LLMService(base_url="http://test.com", api_key="secret_key")
        assert service.base_url == "http://test.com"
        assert service.api_key == "secret_key"

    def test_init_without_api_key(self):
        """Test initialization without API key"""
        service = LLMService(base_url="http://test.com")
        assert service.base_url == "http://test.com"
        assert service.api_key is None

    def test_client_timeout(self):
        """Test that HTTP client has appropriate timeout"""
        service = LLMService(base_url="http://test.com")
        assert service.client.timeout is not None


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
