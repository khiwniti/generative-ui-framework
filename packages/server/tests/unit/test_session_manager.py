"""
Unit tests for AgentSessionManager.

Tests cover:
- Session creation and retrieval
- Message persistence and history
- Session lifecycle
- Redis integration
- Error handling
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
import json
import time

from src.core.agent_session_manager import AgentSessionManager
from src.models.message import Message, MessageType, MessageRole


@pytest.fixture
def mock_state_manager():
    """Mock StateManager."""
    mgr = MagicMock()
    mgr.redis_client = AsyncMock()
    mgr.redis_client.get = AsyncMock(return_value=None)
    mgr.redis_client.set = AsyncMock(return_value=True)
    mgr.redis_client.setex = AsyncMock(return_value=True)
    mgr.redis_client.delete = AsyncMock(return_value=1)
    mgr.redis_client.keys = AsyncMock(return_value=[])
    mgr.redis_client.lpush = AsyncMock(return_value=1)
    mgr.redis_client.ltrim = AsyncMock(return_value=True)
    mgr.redis_client.lrange = AsyncMock(return_value=[])
    mgr.redis_client.pipeline = AsyncMock(return_value=AsyncMock())
    mgr.redis_client.publish = AsyncMock(return_value=1)
    return mgr


@pytest.fixture
def session_manager(mock_state_manager):
    """Create SessionManager with mocked StateManager."""
    return AgentSessionManager(state_manager=mock_state_manager, ttl=3600)


class TestSessionCreation:
    """Test session creation and initialization."""

    @pytest.mark.asyncio
    async def test_create_session_generates_id(self, session_manager):
        """Should create session with generated ID."""
        session = await session_manager.create_session("test-1")
        assert session.session_id == "test-1"
        assert session.created_at is not None
        assert session.messages == []

    @pytest.mark.asyncio
    async def test_create_session_with_config(self, session_manager):
        """Should accept agent config."""
        config = {"model": "gpt-4", "temperature": 0.5}
        session = await session_manager.create_session("test-2", agent_config=config)
        assert session.agent_config["model"] == "gpt-4"

    @pytest.mark.asyncio
    async def test_create_session_persists_to_redis(self, session_manager, mock_state_manager):
        """Should persist session to Redis."""
        await session_manager.create_session("test-3")
        mock_state_manager.redis_client.setex.assert_called()


class TestSessionRetrieval:
    """Test session retrieval."""

    @pytest.mark.asyncio
    async def test_get_session_returns_existing(self, session_manager):
        """Should return existing session."""
        await session_manager.create_session("test-4")
        session = await session_manager.get_session("test-4")
        assert session is not None
        assert session.session_id == "test-4"

    @pytest.mark.asyncio
    async def test_get_session_returns_none_for_nonexistent(self, session_manager):
        """Should return None for non-existent session."""
        session = await session_manager.get_session("nonexistent")
        assert session is None


class TestMessageManagement:
    """Test message management."""

    @pytest.mark.asyncio
    async def test_add_message_to_session(self, session_manager):
        """Should add message to session."""
        await session_manager.create_session("test-5")
        msg = Message(type=MessageType.AGENT_RESPONSE, role=MessageRole.USER, content="hello")
        await session_manager.add_message("test-5", msg)
        
        session = await session_manager.get_session("test-5")
        assert len(session.messages) == 1
        assert session.messages[0].content == "hello"

    @pytest.mark.asyncio
    async def test_add_multiple_messages(self, session_manager):
        """Should add multiple messages."""
        await session_manager.create_session("test-6")
        for i in range(3):
            msg = Message(type=MessageType.AGENT_RESPONSE, role=MessageRole.USER, content=f"msg-{i}")
            await session_manager.add_message("test-6", msg)
        
        session = await session_manager.get_session("test-6")
        assert len(session.messages) == 3


class TestSessionDeletion:
    """Test session deletion."""

    @pytest.mark.asyncio
    async def test_close_session(self, session_manager):
        """Should close and remove session."""
        await session_manager.create_session("test-7")
        await session_manager.close_session("test-7")
        session = await session_manager.get_session("test-7")
        assert session is None

    @pytest.mark.asyncio
    async def test_close_nonexistent_session(self, session_manager):
        """Should handle closing non-existent session gracefully."""
        await session_manager.close_session("nonexistent")  # Should not raise


class TestTTLManagement:
    """Test TTL management."""

    @pytest.mark.asyncio
    async def test_session_created_with_ttl(self, session_manager, mock_state_manager):
        """Session should be created with TTL."""
        await session_manager.create_session("test-8")
        # setex should have been called with TTL
        calls = mock_state_manager.redis_client.setex.call_args_list
        assert len(calls) > 0
        # Second argument should be TTL (3600)
        assert calls[0][0][1] == 3600


class TestErrorHandling:
    """Test error handling."""

    @pytest.mark.asyncio
    async def test_handles_redis_connection_error(self, mock_state_manager):
        """Should handle Redis errors gracefully."""
        mock_state_manager.redis_client.setex = AsyncMock(side_effect=Exception("Redis down"))
        mgr = AgentSessionManager(state_manager=mock_state_manager, ttl=3600)
        
        # Should not raise - falls back to in-memory
        session = await mgr.create_session("test-9")
        assert session.session_id == "test-9"

    @pytest.mark.asyncio
    async def test_add_message_to_nonexistent_session(self, session_manager):
        """Should auto-create session when adding message."""
        msg = Message(type=MessageType.AGENT_RESPONSE, role=MessageRole.USER, content="auto")
        await session_manager.add_message("auto-session", msg)
        
        session = await session_manager.get_session("auto-session")
        assert session is not None
        assert len(session.messages) == 1
