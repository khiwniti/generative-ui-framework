"""
State manager for handling application state with Redis persistence

Features:
- Session-scoped state isolation
- Multi-agent concurrent state with agent-scoped keys
- Version tracking for conflict resolution (last-write-wins)
- Pub/sub for cross-agent notification
- Transaction logging for replay/debugging
- In-memory fallback when Redis unavailable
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
        agent_id: Optional[str] = None,
        timestamp: Optional[float] = None,
        version: int = 1,
    ):
        self.session_id = session_id
        self.operation = operation  # "set", "delete", "get"
        self.key = key
        self.value = value
        self.old_value = old_value
        self.agent_id = agent_id
        self.timestamp = timestamp or time.time()
        self.version = version

    def to_dict(self) -> dict:
        """Convert transaction to dictionary"""
        return {
            "session_id": self.session_id,
            "operation": self.operation,
            "key": self.key,
            "value": self.value,
            "old_value": self.old_value,
            "agent_id": self.agent_id,
            "timestamp": self.timestamp,
            "version": self.version,
        }


class StateManager:
    """Manages application state with Redis backend

    Supports three state scopes:
    1. Session state: {namespace}:{session_id}:{key}
    2. Agent state: {namespace}:{session_id}:agent:{agent_id}:{key}
    3. Component state: {namespace}:{session_id}:comp:{component_id}:{key}
    """

    def __init__(
        self,
        redis_url: str = "redis://localhost:6379",
        namespace: str = "genui",
    ):
        """
        Initialize state manager

        Args:
            redis_url: Redis connection URL
            namespace: Namespace prefix for Redis keys
        """
        self.redis_url = redis_url
        self.namespace = namespace
        self.redis_client: Optional[redis.Redis] = None
        self.pubsub: Optional[redis.client.PubSub] = None
        self.subscribers: Dict[str, Set[Callable]] = {}  # key -> set of callbacks
        self.transaction_log: List[StateTransaction] = []
        self.max_transaction_log_size = 1000
        # In-memory fallback storage
        self._memory: Dict[str, Any] = {}

    async def connect(self) -> None:
        """Connect to Redis"""
        try:
            self.redis_client = await redis.from_url(
                self.redis_url, encoding="utf-8", decode_responses=True
            )
            await self.redis_client.ping()
            logger.info(f"Connected to Redis at {self.redis_url}")

            # Set up pub/sub for cross-agent notifications
            self.pubsub = self.redis_client.pubsub()
            await self.pubsub.subscribe(f"{self.namespace}:state_changes")
        except Exception as e:
            logger.error(f"Failed to connect to Redis: {e}")
            logger.warning("Running in in-memory mode without Redis persistence")
            self.redis_client = None
            self.pubsub = None

    async def disconnect(self) -> None:
        """Disconnect from Redis"""
        if self.pubsub:
            try:
                await self.pubsub.unsubscribe()
                await self.pubsub.close()
            except Exception:
                pass
        if self.redis_client:
            await self.redis_client.aclose()
            logger.info("Disconnected from Redis")

    # -- Key scoping methods ------------------------------------------------

    def _make_key(
        self,
        session_id: str,
        key: str,
        agent_id: Optional[str] = None,
        component_id: Optional[str] = None,
    ) -> str:
        """Build a scoped Redis key.

        Precedence: agent_id > component_id > plain session key
        """
        parts = [self.namespace, session_id]
        if agent_id:
            parts.extend(["agent", agent_id])
        elif component_id:
            parts.extend(["comp", component_id])
        parts.append(key)
        return ":".join(parts)

    # -- Basic CRUD ---------------------------------------------------------

    async def get(
        self,
        session_id: str,
        key: str,
        default: Any = None,
        agent_id: Optional[str] = None,
        component_id: Optional[str] = None,
    ) -> Any:
        """Get a value from state.

        Args:
            session_id: Session ID
            key: State key
            default: Default value if key not found
            agent_id: Optional agent ID for agent-scoped state
            component_id: Optional component ID for component-scoped state
        """
        redis_key = self._make_key(session_id, key, agent_id, component_id)

        try:
            if self.redis_client:
                value = await self.redis_client.get(redis_key)
                if value is not None:
                    return json.loads(value)
            else:
                # In-memory fallback
                if redis_key in self._memory:
                    return self._memory[redis_key]
            return default
        except Exception as e:
            logger.error(f"Error getting state {redis_key}: {e}")
            return default
        finally:
            self._log_transaction(
                StateTransaction(
                    session_id=session_id,
                    operation="get",
                    key=key,
                    agent_id=agent_id,
                )
            )

    async def set(
        self,
        session_id: str,
        key: str,
        value: Any,
        notify: bool = True,
        agent_id: Optional[str] = None,
        component_id: Optional[str] = None,
    ) -> None:
        """Set a value in state.

        Args:
            session_id: Session ID
            key: State key
            value: Value to set
            notify: Whether to notify subscribers
            agent_id: Optional agent ID for agent-scoped state
            component_id: Optional component ID for component-scoped state
        """
        redis_key = self._make_key(session_id, key, agent_id, component_id)

        # Get old value for transaction log
        old_value = await self.get(session_id, key, agent_id=agent_id, component_id=component_id)

        # Increment version for conflict resolution
        version = 1
        if self.redis_client:
            try:
                meta = await self.redis_client.get(f"{redis_key}:_meta")
                if meta:
                    version = json.loads(meta).get("version", 0) + 1
            except Exception:
                pass

        try:
            if self.redis_client:
                await self.redis_client.set(redis_key, json.dumps(value))
                await self.redis_client.set(
                    f"{redis_key}:_meta",
                    json.dumps({"version": version, "timestamp": time.time()}),
                )
                logger.debug(f"Set state {redis_key} (v{version}) = {value}")
            else:
                self._memory[redis_key] = value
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
                agent_id=agent_id,
                version=version,
            )
        )

        # Notify subscribers
        if notify:
            await self._notify_subscribers(session_id, key, value, old_value)

        # Pub/sub broadcast for cross-agent notification
        if self.redis_client and self.pubsub:
            try:
                await self.redis_client.publish(
                    f"{self.namespace}:state_changes",
                    json.dumps({
                        "type": "state_set",
                        "session_id": session_id,
                        "key": key,
                        "agent_id": agent_id,
                        "component_id": component_id,
                        "version": version,
                    }),
                )
            except Exception as e:
                logger.warning(f"Failed to publish state change: {e}")

    async def delete(
        self,
        session_id: str,
        key: str,
        notify: bool = True,
        agent_id: Optional[str] = None,
        component_id: Optional[str] = None,
    ) -> None:
        """Delete a value from state."""
        redis_key = self._make_key(session_id, key, agent_id, component_id)
        old_value = await self.get(session_id, key, agent_id=agent_id, component_id=component_id)

        try:
            if self.redis_client:
                await self.redis_client.delete(redis_key)
                await self.redis_client.delete(f"{redis_key}:_meta")
                logger.debug(f"Deleted state {redis_key}")
            else:
                self._memory.pop(redis_key, None)
        except Exception as e:
            logger.error(f"Error deleting state {redis_key}: {e}")
            raise

        self._log_transaction(
            StateTransaction(
                session_id=session_id,
                operation="delete",
                key=key,
                old_value=old_value,
                agent_id=agent_id,
            )
        )

        if notify:
            await self._notify_subscribers(session_id, key, None, old_value)

    # -- Bulk operations ----------------------------------------------------

    async def get_all(
        self,
        session_id: str,
        agent_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Get all state for a session (optionally scoped to one agent)."""
        if agent_id:
            pattern = self._make_key(session_id, "*", agent_id=agent_id)
            prefix_len = len(self._make_key(session_id, "", agent_id=agent_id))
        else:
            pattern = self._make_key(session_id, "*")
            prefix_len = len(self._make_key(session_id, ""))

        result = {}
        try:
            if self.redis_client:
                keys = await self.redis_client.keys(pattern)
                for redis_key in keys:
                    if redis_key.endswith(":_meta"):
                        continue
                    key = redis_key[prefix_len:]
                    value = await self.redis_client.get(redis_key)
                    if value:
                        result[key] = json.loads(value)
            else:
                # In-memory fallback
                prefix = f"{self.namespace}:{session_id}:"
                for mem_key, mem_val in self._memory.items():
                    if mem_key.startswith(prefix) and not mem_key.endswith(":_meta"):
                        key = mem_key[len(prefix):]
                        result[key] = mem_val
        except Exception as e:
            logger.error(f"Error getting all state for session {session_id}: {e}")

        return result

    async def clear_session(self, session_id: str) -> None:
        """Clear all state for a session."""
        pattern = self._make_key(session_id, "*")

        try:
            if self.redis_client:
                keys = await self.redis_client.keys(pattern)
                if keys:
                    await self.redis_client.delete(*keys)
                    logger.info(f"Cleared {len(keys)} state keys for session {session_id}")
            else:
                # Clear in-memory keys for this session
                prefix = f"{self.namespace}:{session_id}:"
                to_delete = [k for k in self._memory if k.startswith(prefix)]
                for k in to_delete:
                    del self._memory[k]
        except Exception as e:
            logger.error(f"Error clearing session {session_id}: {e}")

    # -- Session isolation --------------------------------------------------

    def is_session_isolated(self, session_a: str, session_b: str) -> bool:
        """Verify that two sessions have no overlapping keys in memory."""
        prefix_a = f"{self.namespace}:{session_a}:"
        prefix_b = f"{self.namespace}:{session_b}:"
        for key in self._memory:
            if key.startswith(prefix_a) and key.startswith(prefix_b):
                return False
        return True

    # -- Subscriber management ----------------------------------------------

    def subscribe(self, session_id: str, key: str, callback: Callable) -> None:
        """Subscribe to state changes."""
        sub_key = f"{session_id}:{key}"
        if sub_key not in self.subscribers:
            self.subscribers[sub_key] = set()
        self.subscribers[sub_key].add(callback)
        logger.debug(f"Added subscriber for {sub_key}")

    def unsubscribe(self, session_id: str, key: str, callback: Callable) -> None:
        """Unsubscribe from state changes."""
        sub_key = f"{session_id}:{key}"
        if sub_key in self.subscribers:
            self.subscribers[sub_key].discard(callback)
            if not self.subscribers[sub_key]:
                del self.subscribers[sub_key]
            logger.debug(f"Removed subscriber for {sub_key}")

    async def _notify_subscribers(
        self, session_id: str, key: str, new_value: Any, old_value: Any
    ) -> None:
        """Notify all subscribers of a state change."""
        sub_key = f"{session_id}:{key}"
        if sub_key in self.subscribers:
            for callback in self.subscribers[sub_key]:
                try:
                    await callback(session_id, key, new_value, old_value)
                except Exception as e:
                    logger.error(f"Error in subscriber callback for {sub_key}: {e}")

    # -- Transaction log ----------------------------------------------------

    def _log_transaction(self, transaction: StateTransaction) -> None:
        """Log a state transaction."""
        self.transaction_log.append(transaction)
        if len(self.transaction_log) > self.max_transaction_log_size:
            self.transaction_log = self.transaction_log[-self.max_transaction_log_size:]

    def get_transaction_log(
        self, session_id: Optional[str] = None, limit: int = 100
    ) -> List[dict]:
        """Get transaction log."""
        transactions = self.transaction_log
        if session_id:
            transactions = [t for t in transactions if t.session_id == session_id]
        return [t.to_dict() for t in transactions[-limit:]]

    # -- Snapshot -----------------------------------------------------------

    async def snapshot(self, session_id: str) -> Dict[str, Any]:
        """Create a snapshot of current state."""
        state = await self.get_all(session_id)
        return {
            "session_id": session_id,
            "timestamp": time.time(),
            "state": state,
            "transaction_count": len(
                [t for t in self.transaction_log if t.session_id == session_id]
            ),
        }
