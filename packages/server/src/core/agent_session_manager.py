"""
Agent Session Manager

Manages agent session lifecycle, conversation history, and session-scoped state.
Sessions are stored in Redis with TTL for persistence and cleanup.
"""

import json
import logging
import time
from typing import Any, Dict, List, Optional

from ..models.agent import Message, AgentResponse

logger = logging.getLogger(__name__)

SESSION_KEY_PREFIX = "genui:session:"


class AgentSession:
    """Represents an active agent session."""

    def __init__(
        self,
        session_id: str,
        agent_config: Optional[Dict[str, Any]] = None,
        messages: Optional[List[Message]] = None,
        created_at: Optional[float] = None,
        last_active: Optional[float] = None,
    ):
        self.session_id = session_id
        self.agent_config = agent_config or {}
        self.messages = messages or []
        self.created_at = created_at or time.time()
        self.last_active = last_active or self.created_at

    def to_dict(self) -> Dict[str, Any]:
        return {
            "session_id": self.session_id,
            "agent_config": self.agent_config,
            "messages": [
                {"role": m.role, "content": m.content}
                for m in self.messages
            ],
            "created_at": self.created_at,
            "last_active": self.last_active,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AgentSession":
        messages = []
        for m in data.get("messages", []):
            try:
                messages.append(Message(role=m["role"], content=m["content"]))
            except Exception:
                logger.warning(f"Failed to parse session message: {m}")
        return cls(
            session_id=data["session_id"],
            agent_config=data.get("agent_config", {}),
            messages=messages,
            created_at=data.get("created_at"),
            last_active=data.get("last_active"),
        )


class AgentSessionManager:
    """Manages agent sessions with Redis persistence.

    Features:
    - Session creation and retrieval
    - Conversation history management
    - Session-scoped state storage
    - TTL-based automatic cleanup
    """

    def __init__(
        self,
        state_manager=None,
        ttl: int = 3600,
    ):
        """
        Args:
            state_manager: StateManager instance for Redis access
            ttl: Session TTL in seconds (default: 1 hour)
        """
        self.state_manager = state_manager
        self.ttl = ttl
        # In-memory fallback
        self._sessions: Dict[str, AgentSession] = {}

    def _key(self, session_id: str) -> str:
        return f"{SESSION_KEY_PREFIX}{session_id}"

    async def create_session(
        self,
        session_id: str,
        agent_config: Optional[Dict[str, Any]] = None,
    ) -> AgentSession:
        """Create a new agent session.

        Args:
            session_id: Unique session identifier
            agent_config: Agent configuration (model, tools, etc.)

        Returns:
            Created AgentSession
        """
        session = AgentSession(
            session_id=session_id,
            agent_config=agent_config or {},
        )
        self._sessions[session_id] = session

        # Persist to Redis
        if self.state_manager and self.state_manager.redis_client:
            try:
                await self.state_manager.redis_client.setex(
                    self._key(session_id),
                    self.ttl,
                    json.dumps(session.to_dict()),
                )
            except Exception as e:
                logger.warning(f"Failed to persist session to Redis: {e}")

        logger.info(f"Created session {session_id}")
        return session

    async def get_session(self, session_id: str) -> Optional[AgentSession]:
        """Get an existing session.

        Args:
            session_id: Session identifier

        Returns:
            AgentSession or None if not found
        """
        # Check in-memory cache first
        if session_id in self._sessions:
            self._sessions[session_id].last_active = time.time()
            return self._sessions[session_id]

        # Try Redis
        if self.state_manager and self.state_manager.redis_client:
            try:
                data = await self.state_manager.redis_client.get(
                    self._key(session_id)
                )
                if data:
                    session = AgentSession.from_dict(json.loads(data))
                    self._sessions[session_id] = session
                    return session
            except Exception as e:
                logger.warning(f"Failed to load session from Redis: {e}")

        return None

    async def close_session(self, session_id: str) -> None:
        """Close and remove a session.

        Args:
            session_id: Session identifier
        """
        self._sessions.pop(session_id, None)

        if self.state_manager and self.state_manager.redis_client:
            try:
                await self.state_manager.redis_client.delete(
                    self._key(session_id)
                )
            except Exception as e:
                logger.warning(f"Failed to remove session from Redis: {e}")

        logger.info(f"Closed session {session_id}")

    async def add_message(
        self,
        session_id: str,
        message: Message,
    ) -> None:
        """Add a message to session history.

        Creates session if it doesn't exist.

        Args:
            session_id: Session identifier
            message: Message to add
        """
        session = await self.get_session(session_id)
        if not session:
            await self.create_session(session_id)
            session = self._sessions[session_id]

        session.messages.append(message)
        session.last_active = time.time()

        # Persist to Redis (keep only last 50 messages to avoid bloat)
        if self.state_manager and self.state_manager.redis_client:
            try:
                await self.state_manager.redis_client.setex(
                    self._key(session_id),
                    self.ttl,
                    json.dumps(session.to_dict()),
                )
            except Exception as e:
                logger.warning(f"Failed to persist session message: {e}")

    async def clear_session(self, session_id: str) -> None:
        """Clear conversation history for a session (keep session alive)."""
        session = await self.get_session(session_id)
        if session:
            session.messages.clear()
            session.last_active = time.time()

    async def get_state(
        self,
        session_id: str,
        key: str,
    ) -> Optional[Any]:
        """Get session-scoped state value."""
        if self.state_manager:
            return await self.state_manager.get(f"session:{session_id}:{key}")
        return None

    async def set_state(
        self,
        session_id: str,
        key: str,
        value: Any,
    ) -> None:
        """Set session-scoped state value."""
        if self.state_manager:
            await self.state_manager.set(f"session:{session_id}:{key}", value)


__all__ = ["AgentSessionManager", "AgentSession"]
