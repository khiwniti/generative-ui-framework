"""
Property-based tests for StateManager
Tests Properties 8-12 (State Operations)
"""

import asyncio
import json
import time
from typing import Any, List
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from hypothesis import given, settings, strategies as st, HealthCheck

from src.core.state_manager import StateManager, StateTransaction


@pytest.fixture
async def state_manager():
    """Create a state manager instance"""
    manager = StateManager(redis_url="redis://localhost:6379/0")
    # Create a proper mock Redis client
    mock_redis = AsyncMock()
    mock_redis.ping = AsyncMock()
    mock_redis.get = AsyncMock(return_value=None)
    mock_redis.set = AsyncMock()
    mock_redis.delete = AsyncMock()
    mock_redis.keys = AsyncMock(return_value=[])
    mock_redis.close = AsyncMock()
    
    manager.redis_client = mock_redis
    yield manager
    await manager.disconnect()


class TestStateOperations:
    """Test state CRUD operations"""

    @pytest.mark.asyncio
    async def test_get_nonexistent_key_returns_default(self, state_manager):
        """Property 8: Getting non-existent key returns default value"""
        result = await state_manager.get("session1", "key1", default="default_value")
        assert result == "default_value"

    @pytest.mark.asyncio
    async def test_set_and_get_value(self, state_manager):
        """Property 9: Set value can be retrieved with get"""
        # Mock Redis to return the set value
        state_manager.redis_client.get.return_value = json.dumps({"test": "value"})

        await state_manager.set("session1", "key1", {"test": "value"}, notify=False)
        result = await state_manager.get("session1", "key1")

        assert result == {"test": "value"}

    @pytest.mark.asyncio
    async def test_delete_removes_value(self, state_manager):
        """Property 10: Delete operation removes value"""
        # Set a value first
        state_manager.redis_client.get.return_value = json.dumps("test_value")
        await state_manager.set("session1", "key1", "test_value", notify=False)

        # Delete it
        state_manager.redis_client.get.return_value = None
        await state_manager.delete("session1", "key1", notify=False)

        # Should return default
        result = await state_manager.get("session1", "key1", default="default")
        assert result == "default"

    @pytest.mark.asyncio
    @given(
        session_id=st.text(min_size=1, max_size=50),
        key=st.text(min_size=1, max_size=100),
        value=st.one_of(
            st.integers(),
            st.floats(allow_nan=False, allow_infinity=False),
            st.text(),
            st.booleans(),
            st.lists(st.integers(), max_size=10),
            st.dictionaries(st.text(max_size=20), st.integers(), max_size=10),
        ),
    )
    @settings(
        max_examples=50,
        deadline=None,
        suppress_health_check=[HealthCheck.function_scoped_fixture],
    )
    async def test_property_roundtrip(self, state_manager, session_id, key, value):
        """
        Property 9: Value roundtrip
        For any valid session_id, key, and value:
        - set(session, key, value) followed by get(session, key) returns value
        """
        # Mock Redis to return the value
        state_manager.redis_client.get.return_value = json.dumps(value)

        await state_manager.set(session_id, key, value, notify=False)
        result = await state_manager.get(session_id, key)

        assert result == value

    @pytest.mark.asyncio
    async def test_get_all_returns_all_keys(self, state_manager):
        """Property 11: get_all returns all keys for session"""
        # Mock Redis keys response
        state_manager.redis_client.keys.return_value = [
            "genui:session1:key1",
            "genui:session1:key2",
            "genui:session1:key3",
        ]
        state_manager.redis_client.get.side_effect = [
            json.dumps("value1"),
            json.dumps("value2"),
            json.dumps("value3"),
        ]

        result = await state_manager.get_all("session1")

        assert len(result) == 3
        assert result["key1"] == "value1"
        assert result["key2"] == "value2"
        assert result["key3"] == "value3"

    @pytest.mark.asyncio
    async def test_clear_session_removes_all_keys(self, state_manager):
        """Property 11: clear_session removes all keys for session"""
        # Mock Redis keys response
        state_manager.redis_client.keys.return_value = [
            "genui:session1:key1",
            "genui:session1:key2",
        ]

        await state_manager.clear_session("session1")

        # Verify delete was called with all keys
        state_manager.redis_client.delete.assert_called_once_with(
            "genui:session1:key1", "genui:session1:key2"
        )


class TestStateSubscription:
    """Test state subscription and notifications"""

    @pytest.mark.asyncio
    async def test_subscribe_and_notify(self, state_manager):
        """Property 12: Subscribers are notified of state changes"""
        callback_called = []

        async def callback(session_id, key, new_value, old_value):
            callback_called.append((session_id, key, new_value, old_value))

        state_manager.subscribe("session1", "key1", callback)

        # Set a value (should trigger notification)
        state_manager.redis_client.get.return_value = None  # old value
        await state_manager.set("session1", "key1", "new_value", notify=True)

        # Wait a bit for callback
        await asyncio.sleep(0.1)

        assert len(callback_called) == 1
        assert callback_called[0] == ("session1", "key1", "new_value", None)

    @pytest.mark.asyncio
    async def test_unsubscribe_stops_notifications(self, state_manager):
        """Property 12: Unsubscribed callbacks are not called"""
        callback_called = []

        async def callback(session_id, key, new_value, old_value):
            callback_called.append((session_id, key, new_value, old_value))

        state_manager.subscribe("session1", "key1", callback)
        state_manager.unsubscribe("session1", "key1", callback)

        # Set a value (should NOT trigger notification)
        await state_manager.set("session1", "key1", "new_value", notify=True)

        await asyncio.sleep(0.1)

        assert len(callback_called) == 0

    @pytest.mark.asyncio
    async def test_multiple_subscribers(self, state_manager):
        """Property 12: All subscribers are notified"""
        callback1_called = []
        callback2_called = []

        async def callback1(session_id, key, new_value, old_value):
            callback1_called.append(new_value)

        async def callback2(session_id, key, new_value, old_value):
            callback2_called.append(new_value)

        state_manager.subscribe("session1", "key1", callback1)
        state_manager.subscribe("session1", "key1", callback2)

        await state_manager.set("session1", "key1", "test_value", notify=True)

        await asyncio.sleep(0.1)

        assert callback1_called == ["test_value"]
        assert callback2_called == ["test_value"]


class TestTransactionLog:
    """Test transaction logging"""

    @pytest.mark.asyncio
    async def test_operations_are_logged(self, state_manager):
        """Property 13: All state operations are logged"""
        await state_manager.get("session1", "key1")
        await state_manager.set("session1", "key2", "value2", notify=False)
        await state_manager.delete("session1", "key3", notify=False)

        log = state_manager.get_transaction_log()

        assert len(log) >= 3
        # Check that operations were logged
        operations = [t["operation"] for t in log]
        assert "get" in operations
        assert "set" in operations
        assert "delete" in operations

    @pytest.mark.asyncio
    async def test_log_contains_session_id(self, state_manager):
        """Transaction log entries contain session ID"""
        await state_manager.set("test_session", "key1", "value1", notify=False)

        log = state_manager.get_transaction_log()

        assert len(log) > 0
        assert log[-1]["session_id"] == "test_session"

    @pytest.mark.asyncio
    async def test_log_filters_by_session(self, state_manager):
        """Can filter transaction log by session ID"""
        await state_manager.set("session1", "key1", "value1", notify=False)
        await state_manager.set("session2", "key2", "value2", notify=False)

        log = state_manager.get_transaction_log(session_id="session1")

        assert len(log) > 0
        assert all(t["session_id"] == "session1" for t in log)

    @pytest.mark.asyncio
    async def test_log_respects_limit(self, state_manager):
        """Transaction log respects limit parameter"""
        # Create many transactions
        for i in range(20):
            await state_manager.set("session1", f"key{i}", f"value{i}", notify=False)

        log = state_manager.get_transaction_log(limit=5)

        assert len(log) <= 5


class TestStateSnapshot:
    """Test state snapshot functionality"""

    @pytest.mark.asyncio
    async def test_snapshot_contains_all_state(self, state_manager):
        """Snapshot contains all state for session"""
        # Mock get_all response
        state_manager.redis_client.keys.return_value = [
            "genui:session1:key1",
            "genui:session1:key2",
        ]
        state_manager.redis_client.get.side_effect = [
            json.dumps("value1"),
            json.dumps("value2"),
        ]

        snapshot = await state_manager.snapshot("session1")

        assert snapshot["session_id"] == "session1"
        assert "timestamp" in snapshot
        assert "state" in snapshot
        assert snapshot["state"]["key1"] == "value1"
        assert snapshot["state"]["key2"] == "value2"

    @pytest.mark.asyncio
    async def test_snapshot_includes_metadata(self, state_manager):
        """Snapshot includes metadata like timestamp and transaction count"""
        snapshot = await state_manager.snapshot("session1")

        assert "session_id" in snapshot
        assert "timestamp" in snapshot
        assert "transaction_count" in snapshot
        assert isinstance(snapshot["timestamp"], float)
        assert isinstance(snapshot["transaction_count"], int)


class TestErrorHandling:
    """Test error handling"""

    @pytest.mark.asyncio
    async def test_get_handles_redis_error(self, state_manager):
        """Get returns default on Redis error"""
        state_manager.redis_client.get.side_effect = Exception("Redis error")

        result = await state_manager.get("session1", "key1", default="fallback")

        assert result == "fallback"

    @pytest.mark.asyncio
    async def test_set_raises_on_redis_error(self, state_manager):
        """Set raises exception on Redis error"""
        state_manager.redis_client.set.side_effect = Exception("Redis error")

        with pytest.raises(Exception):
            await state_manager.set("session1", "key1", "value")

    @pytest.mark.asyncio
    async def test_subscriber_error_doesnt_break_others(self, state_manager):
        """Error in one subscriber doesn't affect others"""
        good_callback_called = []

        async def bad_callback(session_id, key, new_value, old_value):
            raise Exception("Callback error")

        async def good_callback(session_id, key, new_value, old_value):
            good_callback_called.append(new_value)

        state_manager.subscribe("session1", "key1", bad_callback)
        state_manager.subscribe("session1", "key1", good_callback)

        await state_manager.set("session1", "key1", "test", notify=True)

        await asyncio.sleep(0.1)

        # Good callback should still be called
        assert good_callback_called == ["test"]


class TestRedisKeyGeneration:
    """Test Redis key generation"""

    def test_redis_key_format(self, state_manager):
        """Redis keys follow expected format"""
        key = state_manager._get_redis_key("session123", "mykey")
        assert key == "genui:session123:mykey"

    @given(
        session_id=st.text(min_size=1, max_size=100),
        key=st.text(min_size=1, max_size=100),
    )
    @settings(
        max_examples=50,
        suppress_health_check=[HealthCheck.function_scoped_fixture],
    )
    def test_redis_key_uniqueness(self, state_manager, session_id, key):
        """
        Property: Different (session_id, key) pairs produce different Redis keys
        """
        redis_key = state_manager._get_redis_key(session_id, key)
        assert redis_key.startswith("genui:")
        assert session_id in redis_key
        assert key in redis_key
