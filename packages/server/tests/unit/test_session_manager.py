"""
Unit tests for AgentSessionManager.

Tests cover:
- Session creation and retrieval
- Message persistence and history
- Context management
- Session expiration (TTL)
- Redis integration
- Error handling
"""

import pytest
from datetime import datetime, timedelta
from unittest.mock import AsyncMock, MagicMock, patch
import json

from src.core.agent_session_manager import AgentSessionManager
from src.models.agent import Message, MessageRole
from src.models.session import AgentSession


@pytest.fixture
def mock_redis():
    """Mock Redis client."""
    redis = AsyncMock()
    redis.get = AsyncMock(return_value=None)
    redis.set = AsyncMock(return_value=True)
    redis.delete = AsyncMock(return_value=1)
    redis.exists = AsyncMock(return_value=0)
    redis.expire = AsyncMock(return_value=True)
    return redis


@pytest.fixture
async def session_manager(mock_redis):
    """Create SessionManager with mocked Redis."""
    manager = AgentSessionManager(redis_client=mock_redis, ttl_seconds=3600)
    return manager


class TestSessionCreation:
    """Test session creation and initialization."""

    @pytest.mark.asyncio
    async def test_create_session_generates_id(self, session_manager):
        """Should generate unique session ID."""
        session = await session_manager.create_session()

        assert session.session_id is not None
        assert len(session.session_id) > 0
        assert session.created_at is not None
        assert session.messages == []
        assert session.context == {}

    @pytest.mark.asyncio
    async def test_create_session_with_custom_id(self, session_manager):
        """Should accept custom session ID."""
        custom_id = "custom-session-123"
        session = await session_manager.create_session(session_id=custom_id)

        assert session.session_id == custom_id

    @pytest.mark.asyncio
    async def test_create_session_with_context(self, session_manager):
        """Should initialize with provided context."""
        context = {"user_id": "user123", "theme": "dark"}
        session = await session_manager.create_session(context=context)

        assert session.context == context

    @pytest.mark.asyncio
    async def test_create_session_persists_to_redis(self, session_manager, mock_redis):
        """Should persist new session to Redis."""
        session = await session_manager.create_session()

        # Verify Redis set was called
        mock_redis.set.assert_called_once()
        call_args = mock_redis.set.call_args

        # Check key format
        assert call_args[0][0] == f"agent_session:{session.session_id}"

        # Check TTL was set
        assert "ex" in call_args[1]
        assert call_args[1]["ex"] == 3600


class TestSessionRetrieval:
    """Test session retrieval and existence checks."""

    @pytest.mark.asyncio
    async def test_get_session_returns_existing(self, session_manager, mock_redis):
        """Should retrieve existing session from Redis."""
        # Setup mock session data
        session_id = "test-session"
        session_data = {
            "session_id": session_id,
            "created_at": datetime.now().isoformat(),
            "messages": [],
            "context": {"user": "test"}
        }
        mock_redis.get.return_value = json.dumps(session_data)

        session = await session_manager.get_session(session_id)

        assert session is not None
        assert session.session_id == session_id
        assert session.context == {"user": "test"}

        # Verify Redis was called
        mock_redis.get.assert_called_once_with(f"agent_session:{session_id}")

    @pytest.mark.asyncio
    async def test_get_session_returns_none_for_nonexistent(self, session_manager, mock_redis):
        """Should return None for non-existent session."""
        mock_redis.get.return_value = None

        session = await session_manager.get_session("nonexistent")

        assert session is None

    @pytest.mark.asyncio
    async def test_session_exists_returns_true(self, session_manager, mock_redis):
        """Should return True for existing session."""
        mock_redis.exists.return_value = 1

        exists = await session_manager.session_exists("test-session")

        assert exists is True
        mock_redis.exists.assert_called_once_with("agent_session:test-session")

    @pytest.mark.asyncio
    async def test_session_exists_returns_false(self, session_manager, mock_redis):
        """Should return False for non-existent session."""
        mock_redis.exists.return_value = 0

        exists = await session_manager.session_exists("nonexistent")

        assert exists is False


class TestMessageManagement:
    """Test message addition and history management."""

    @pytest.mark.asyncio
    async def test_add_message_to_session(self, session_manager, mock_redis):
        """Should add message to session history."""
        # Create session
        session = await session_manager.create_session()

        # Add message
        message = Message(
            role=MessageRole.USER,
            content="Hello, agent!"
        )

        # Mock get to return current session
        session_data = session.model_dump_json()
        mock_redis.get.return_value = session_data

        updated = await session_manager.add_message(session.session_id, message)

        assert len(updated.messages) == 1
        assert updated.messages[0].role == MessageRole.USER
        assert updated.messages[0].content == "Hello, agent!"

    @pytest.mark.asyncio
    async def test_add_multiple_messages(self, session_manager, mock_redis):
        """Should maintain message order."""
        session = await session_manager.create_session()

        messages = [
            Message(role=MessageRole.USER, content="First"),
            Message(role=MessageRole.ASSISTANT, content="Second"),
            Message(role=MessageRole.USER, content="Third")
        ]

        # Mock progressive state
        session_states = []
        for i, msg in enumerate(messages):
            session.messages = messages[:i]
            session_states.append(session.model_dump_json())

        mock_redis.get.side_effect = session_states

        for msg in messages:
            await session_manager.add_message(session.session_id, msg)

        # Get final state
        mock_redis.get.side_effect = None
        session.messages = messages
        mock_redis.get.return_value = session.model_dump_json()

        final = await session_manager.get_session(session.session_id)

        assert len(final.messages) == 3
        assert final.messages[0].content == "First"
        assert final.messages[2].content == "Third"

    @pytest.mark.asyncio
    async def test_get_message_history(self, session_manager, mock_redis):
        """Should retrieve full message history."""
        session_id = "test-session"
        messages = [
            {"role": "user", "content": "Hello"},
            {"role": "assistant", "content": "Hi there!"}
        ]

        session_data = {
            "session_id": session_id,
            "created_at": datetime.now().isoformat(),
            "messages": messages,
            "context": {}
        }
        mock_redis.get.return_value = json.dumps(session_data)

        history = await session_manager.get_message_history(session_id)

        assert len(history) == 2
        assert history[0].content == "Hello"
        assert history[1].content == "Hi there!"

    @pytest.mark.asyncio
    async def test_get_message_history_with_limit(self, session_manager, mock_redis):
        """Should respect limit parameter."""
        session_id = "test-session"
        messages = [
            {"role": "user", "content": f"Message {i}"}
            for i in range(10)
        ]

        session_data = {
            "session_id": session_id,
            "created_at": datetime.now().isoformat(),
            "messages": messages,
            "context": {}
        }
        mock_redis.get.return_value = json.dumps(session_data)

        history = await session_manager.get_message_history(session_id, limit=5)

        assert len(history) == 5
        # Should return most recent messages
        assert history[-1].content == "Message 9"


class TestContextManagement:
    """Test session context operations."""

    @pytest.mark.asyncio
    async def test_update_context(self, session_manager, mock_redis):
        """Should update session context."""
        session = await session_manager.create_session()

        # Mock current session
        mock_redis.get.return_value = session.model_dump_json()

        new_context = {"user_id": "user123", "preferences": {"theme": "dark"}}
        updated = await session_manager.update_context(session.session_id, new_context)

        assert updated.context == new_context

    @pytest.mark.asyncio
    async def test_update_context_merges_existing(self, session_manager, mock_redis):
        """Should merge with existing context."""
        initial_context = {"user_id": "user123", "language": "en"}
        session = await session_manager.create_session(context=initial_context)

        # Mock current session
        mock_redis.get.return_value = session.model_dump_json()

        update = {"theme": "dark"}
        updated = await session_manager.update_context(session.session_id, update)

        assert updated.context["user_id"] == "user123"
        assert updated.context["language"] == "en"
        assert updated.context["theme"] == "dark"

    @pytest.mark.asyncio
    async def test_get_context(self, session_manager, mock_redis):
        """Should retrieve session context."""
        context = {"user": "test", "data": "value"}
        session_data = {
            "session_id": "test",
            "created_at": datetime.now().isoformat(),
            "messages": [],
            "context": context
        }
        mock_redis.get.return_value = json.dumps(session_data)

        retrieved = await session_manager.get_context("test")

        assert retrieved == context


class TestSessionDeletion:
    """Test session deletion and cleanup."""

    @pytest.mark.asyncio
    async def test_delete_session(self, session_manager, mock_redis):
        """Should delete session from Redis."""
        session_id = "test-session"

        await session_manager.delete_session(session_id)

        mock_redis.delete.assert_called_once_with(f"agent_session:{session_id}")

    @pytest.mark.asyncio
    async def test_delete_nonexistent_session(self, session_manager, mock_redis):
        """Should handle deletion of non-existent session."""
        mock_redis.delete.return_value = 0

        # Should not raise error
        await session_manager.delete_session("nonexistent")

        mock_redis.delete.assert_called_once()


class TestTTLManagement:
    """Test session expiration (TTL) handling."""

    @pytest.mark.asyncio
    async def test_session_created_with_ttl(self, session_manager, mock_redis):
        """Should set TTL when creating session."""
        await session_manager.create_session()

        # Verify expire was set
        call_args = mock_redis.set.call_args[1]
        assert "ex" in call_args
        assert call_args["ex"] == 3600

    @pytest.mark.asyncio
    async def test_refresh_session_ttl(self, session_manager, mock_redis):
        """Should refresh TTL on session update."""
        session = await session_manager.create_session()
        message = Message(role=MessageRole.USER, content="Test")

        # Mock get
        mock_redis.get.return_value = session.model_dump_json()

        await session_manager.add_message(session.session_id, message)

        # Verify TTL was refreshed (set was called again)
        assert mock_redis.set.call_count >= 2


class TestErrorHandling:
    """Test error handling scenarios."""

    @pytest.mark.asyncio
    async def test_handles_redis_connection_error(self, session_manager, mock_redis):
        """Should handle Redis connection errors gracefully."""
        mock_redis.get.side_effect = ConnectionError("Redis unavailable")

        with pytest.raises(ConnectionError):
            await session_manager.get_session("test")

    @pytest.mark.asyncio
    async def test_handles_invalid_json_data(self, session_manager, mock_redis):
        """Should handle corrupted session data."""
        mock_redis.get.return_value = "invalid json{{"

        with pytest.raises(json.JSONDecodeError):
            await session_manager.get_session("test")

    @pytest.mark.asyncio
    async def test_add_message_to_nonexistent_session(self, session_manager, mock_redis):
        """Should handle adding message to non-existent session."""
        mock_redis.get.return_value = None
        message = Message(role=MessageRole.USER, content="Test")

        # Should raise error or create session
        with pytest.raises(ValueError):
            await session_manager.add_message("nonexistent", message)
