"""
State manager for handling application state with Redis persistence
"""

import json
import logging
import time
from typing import Any, Callable, Dict, List, Optional, Set

import redis.asyncio as redis

logger = logging.getLogger(__name__)


class StateTransaction:
    """Represents a state change transaction"""

    def __init__(
        self,
        session_id: str,
        operation: str,
        key: str,
        value: Optional[Any] = None,
        old_value: Optional[Any] = None,
        timestamp: Optional[float] = None,
    ):
        self.session_id = session_id
        self.operation = operation  # "set", "delete", "get"
        self.key = key
        self.value = value
        self.old_value = old_value
        self.timestamp = timestamp or time.time()

    def to_dict(self) -> dict:
        """Convert transaction to dictionary"""
        return {
            "session_id": self.session_id,
            "operation": self.operation,
            "key": self.key,
            "value": self.value,
            "old_value": self.old_value,
            "timestamp": self.timestamp,
        }


class StateManager:
    """Manages application state with Redis backend"""

    def __init__(self, redis_url: str = "redis://localhost:6379", namespace: str = "genui"):
        """
        Initialize state manager

        Args:
            redis_url: Redis connection URL
            namespace: Namespace prefix for Redis keys
        """
        self.redis_url = redis_url
        self.namespace = namespace
        self.redis_client: Optional[redis.Redis] = None
        self.subscribers: Dict[str, Set[Callable]] = {}  # key -> set of callbacks
        self.transaction_log: List[StateTransaction] = []
        self.max_transaction_log_size = 1000

    async def connect(self) -> None:
        """Connect to Redis"""
        try:
            self.redis_client = await redis.from_url(
                self.redis_url, encoding="utf-8", decode_responses=True
            )
            await self.redis_client.ping()
            logger.info(f"Connected to Redis at {self.redis_url}")
        except Exception as e:
            logger.error(f"Failed to connect to Redis: {e}")
            # Fall back to in-memory mode
            logger.warning("Running in in-memory mode without Redis persistence")
            self.redis_client = None

    async def disconnect(self) -> None:
        """Disconnect from Redis"""
        if self.redis_client:
            await self.redis_client.aclose()
            logger.info("Disconnected from Redis")

    def _get_redis_key(self, session_id: str, key: str) -> str:
        """Get Redis key with namespace"""
        return f"{self.namespace}:{session_id}:{key}"

    async def get(self, session_id: str, key: str, default: Any = None) -> Any:
        """
        Get a value from state

        Args:
            session_id: Session ID
            key: State key
            default: Default value if key not found

        Returns:
            State value or default
        """
        redis_key = self._get_redis_key(session_id, key)

        try:
            if self.redis_client:
                value = await self.redis_client.get(redis_key)
                if value is not None:
                    return json.loads(value)
            return default
        except Exception as e:
            logger.error(f"Error getting state {redis_key}: {e}")
            return default
        finally:
            # Log transaction
            self._log_transaction(
                StateTransaction(session_id=session_id, operation="get", key=key)
            )

    async def set(
        self, session_id: str, key: str, value: Any, notify: bool = True
    ) -> None:
        """
        Set a value in state

        Args:
            session_id: Session ID
            key: State key
            value: Value to set
            notify: Whether to notify subscribers
        """
        redis_key = self._get_redis_key(session_id, key)

        # Get old value for transaction log
        old_value = await self.get(session_id, key)

        try:
            if self.redis_client:
                await self.redis_client.set(redis_key, json.dumps(value))
                logger.debug(f"Set state {redis_key} = {value}")
        except Exception as e:
            logger.error(f"Error setting state {redis_key}: {e}")
            raise

        # Log transaction
        self._log_transaction(
            StateTransaction(
                session_id=session_id,
                operation="set",
                key=key,
                value=value,
                old_value=old_value,
            )
        )

        # Notify subscribers
        if notify:
            await self._notify_subscribers(session_id, key, value, old_value)

    async def delete(self, session_id: str, key: str, notify: bool = True) -> None:
        """
        Delete a value from state

        Args:
            session_id: Session ID
            key: State key
            notify: Whether to notify subscribers
        """
        redis_key = self._get_redis_key(session_id, key)

        # Get old value for transaction log
        old_value = await self.get(session_id, key)

        try:
            if self.redis_client:
                await self.redis_client.delete(redis_key)
                logger.debug(f"Deleted state {redis_key}")
        except Exception as e:
            logger.error(f"Error deleting state {redis_key}: {e}")
            raise

        # Log transaction
        self._log_transaction(
            StateTransaction(
                session_id=session_id, operation="delete", key=key, old_value=old_value
            )
        )

        # Notify subscribers
        if notify:
            await self._notify_subscribers(session_id, key, None, old_value)

    async def get_all(self, session_id: str) -> Dict[str, Any]:
        """
        Get all state for a session

        Args:
            session_id: Session ID

        Returns:
            Dictionary of all state key-value pairs
        """
        pattern = self._get_redis_key(session_id, "*")
        prefix_len = len(f"{self.namespace}:{session_id}:")

        result = {}

        try:
            if self.redis_client:
                keys = await self.redis_client.keys(pattern)
                for redis_key in keys:
                    # Extract actual key by removing prefix
                    key = redis_key[prefix_len:]
                    value = await self.redis_client.get(redis_key)
                    if value:
                        result[key] = json.loads(value)
        except Exception as e:
            logger.error(f"Error getting all state for session {session_id}: {e}")

        return result

    async def clear_session(self, session_id: str) -> None:
        """
        Clear all state for a session

        Args:
            session_id: Session ID
        """
        pattern = self._get_redis_key(session_id, "*")

        try:
            if self.redis_client:
                keys = await self.redis_client.keys(pattern)
                if keys:
                    await self.redis_client.delete(*keys)
                    logger.info(f"Cleared {len(keys)} state keys for session {session_id}")
        except Exception as e:
            logger.error(f"Error clearing session {session_id}: {e}")

    def subscribe(self, session_id: str, key: str, callback: Callable) -> None:
        """
        Subscribe to state changes

        Args:
            session_id: Session ID
            key: State key to watch
            callback: Async callback function(session_id, key, new_value, old_value)
        """
        sub_key = f"{session_id}:{key}"
        if sub_key not in self.subscribers:
            self.subscribers[sub_key] = set()
        self.subscribers[sub_key].add(callback)
        logger.debug(f"Added subscriber for {sub_key}")

    def unsubscribe(self, session_id: str, key: str, callback: Callable) -> None:
        """
        Unsubscribe from state changes

        Args:
            session_id: Session ID
            key: State key
            callback: Callback to remove
        """
        sub_key = f"{session_id}:{key}"
        if sub_key in self.subscribers:
            self.subscribers[sub_key].discard(callback)
            if not self.subscribers[sub_key]:
                del self.subscribers[sub_key]
            logger.debug(f"Removed subscriber for {sub_key}")

    async def _notify_subscribers(
        self, session_id: str, key: str, new_value: Any, old_value: Any
    ) -> None:
        """Notify all subscribers of a state change"""
        sub_key = f"{session_id}:{key}"
        if sub_key in self.subscribers:
            for callback in self.subscribers[sub_key]:
                try:
                    await callback(session_id, key, new_value, old_value)
                except Exception as e:
                    logger.error(f"Error in subscriber callback for {sub_key}: {e}")

    def _log_transaction(self, transaction: StateTransaction) -> None:
        """Log a state transaction"""
        self.transaction_log.append(transaction)

        # Trim log if too large
        if len(self.transaction_log) > self.max_transaction_log_size:
            self.transaction_log = self.transaction_log[-self.max_transaction_log_size :]

    def get_transaction_log(
        self, session_id: Optional[str] = None, limit: int = 100
    ) -> List[dict]:
        """
        Get transaction log

        Args:
            session_id: Optional session ID to filter by
            limit: Maximum number of transactions to return

        Returns:
            List of transaction dictionaries
        """
        transactions = self.transaction_log

        if session_id:
            transactions = [t for t in transactions if t.session_id == session_id]

        # Return most recent transactions
        return [t.to_dict() for t in transactions[-limit:]]

    async def snapshot(self, session_id: str) -> Dict[str, Any]:
        """
        Create a snapshot of current state

        Args:
            session_id: Session ID

        Returns:
            Dictionary containing state snapshot and metadata
        """
        state = await self.get_all(session_id)

        return {
            "session_id": session_id,
            "timestamp": time.time(),
            "state": state,
            "transaction_count": len(
                [t for t in self.transaction_log if t.session_id == session_id]
            ),
        }
