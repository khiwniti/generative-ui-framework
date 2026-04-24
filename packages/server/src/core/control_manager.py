"""
Control Manager -- Human Interlude (Takeover / Handoff)

Manages per-session control state. When a human takes control, AI agent
tool calls (create/update/delete components) are blocked until control
is returned.

Features:
- Per-session control state stored in Redis
- WebSocket broadcast on state change
- State snapshot on handoff for client resync
- Idempotent takeover/return operations
- Transaction logging for audit
"""

import json
import logging
import time
from enum import Enum
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)

CONTROL_KEY_PREFIX = "genui:control:"


class Controller(str, Enum):
    """Who currently controls the UI."""
    AGENT = "agent"
    HUMAN = "human"


class ControlState:
    """Represents the current control state for a session."""

    def __init__(
        self,
        session_id: str,
        controller: Controller = Controller.AGENT,
        taken_at: Optional[float] = None,
        returned_at: Optional[float] = None,
        reason: str = "",
    ):
        self.session_id = session_id
        self.controller = controller
        self.taken_at = taken_at
        self.returned_at = returned_at
        self.reason = reason

    def to_dict(self) -> Dict[str, Any]:
        return {
            "session_id": self.session_id,
            "controller": self.controller.value,
            "taken_at": self.taken_at,
            "returned_at": self.returned_at,
            "reason": self.reason,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ControlState":
        return cls(
            session_id=data["session_id"],
            controller=Controller(data.get("controller", "agent")),
            taken_at=data.get("taken_at"),
            returned_at=data.get("returned_at"),
            reason=data.get("reason", ""),
        )


class ControlGatedError(Exception):
    """Raised when an AI action is blocked because human has control."""

    def __init__(self, session_id: str, reason: str = ""):
        self.session_id = session_id
        self.reason = reason
        super().__init__(
            f"Agent actions gated for session {session_id}: human has control"
            + (f" (reason: {reason})" if reason else "")
        )


class ControlManager:
    """Manages human interlude control state per session."""

    def __init__(self, state_manager=None, ws_manager=None):
        """
        Args:
            state_manager: StateManager for Redis access
            ws_manager: WebSocketManager for broadcast
        """
        self.state_manager = state_manager
        self.ws_manager = ws_manager
        # In-memory cache
        self._cache: Dict[str, ControlState] = {}

    def _redis_key(self, session_id: str) -> str:
        return f"{CONTROL_KEY_PREFIX}{session_id}"

    async def _persist(self, state: ControlState) -> None:
        """Persist control state to Redis."""
        if self.state_manager and self.state_manager.redis_client:
            try:
                await self.state_manager.redis_client.setex(
                    self._redis_key(state.session_id),
                    7200,  # 2-hour TTL
                    json.dumps(state.to_dict()),
                )
            except Exception as e:
                logger.warning(f"Failed to persist control state: {e}")

    async def _load(self, session_id: str) -> Optional[ControlState]:
        """Load control state from Redis."""
        if self.state_manager and self.state_manager.redis_client:
            try:
                data = await self.state_manager.redis_client.get(
                    self._redis_key(session_id)
                )
                if data:
                    return ControlState.from_dict(json.loads(data))
            except Exception as e:
                logger.warning(f"Failed to load control state: {e}")
        return None

    async def _broadcast(self, event_type: str, session_id: str, extra: Optional[Dict] = None):
        """Broadcast control event to all clients."""
        if not self.ws_manager:
            return

        from src.models.message import Message, MessageType

        data = {
            "session_id": session_id,
            "event": event_type,
            "timestamp": time.time(),
        }
        if extra:
            data.update(extra)

        message_type = MessageType.HUMAN_INTERLUDE_START if event_type == "takeover" else MessageType.HUMAN_INTERLUDE_END
        await self.ws_manager.broadcast(
            Message(
                type=message_type,
                session_id=session_id,
                data=data,
                timestamp=time.time(),
            )
        )

    async def request_takeover(
        self,
        session_id: str,
        reason: str = "",
    ) -> ControlState:
        """Human requests control of the UI.

        Idempotent: if human already has control, returns current state.

        Args:
            session_id: Session identifier
            reason: Optional reason for takeover

        Returns:
            Updated ControlState
        """
        state = await self.get_state(session_id)
        if state is None:
            state = ControlState(session_id=session_id)

        # Idempotent -- if already human, return as-is
        if state.controller == Controller.HUMAN:
            logger.debug(f"Session {session_id} already under human control")
            return state

        state.controller = Controller.HUMAN
        state.taken_at = time.time()
        state.returned_at = None
        state.reason = reason

        self._cache[session_id] = state
        await self._persist(state)
        await self._broadcast("takeover", session_id)

        logger.info(f"Human took control of session {session_id}" + (f": {reason}" if reason else ""))
        return state

    async def return_control(
        self,
        session_id: str,
    ) -> Dict[str, Any]:
        """Human returns control to the AI agent.

        Returns:
            Dict with control state and full session snapshot for resync.
        """
        state = await self.get_state(session_id)
        if state is None:
            state = ControlState(session_id=session_id)

        # Idempotent -- if already agent, return as-is
        if state.controller == Controller.AGENT:
            logger.debug(f"Session {session_id} already under agent control")
            return {"control": state.to_dict(), "snapshot": {}}

        state.controller = Controller.AGENT
        state.returned_at = time.time()

        self._cache[session_id] = state
        await self._persist(state)

        # Get full state snapshot for client resync
        snapshot = {}
        if self.state_manager:
            snapshot = await self.state_manager.snapshot(session_id)

        await self._broadcast("return", session_id, {"snapshot": snapshot})

        logger.info(f"Human returned control to AI for session {session_id}")
        return {"control": state.to_dict(), "snapshot": snapshot}

    async def get_state(self, session_id: str) -> Optional[ControlState]:
        """Get current control state for a session."""
        # Check cache first
        if session_id in self._cache:
            return self._cache[session_id]

        # Try Redis
        state = await self._load(session_id)
        if state:
            self._cache[session_id] = state
        return state

    async def has_control(self, session_id: str, actor: str) -> bool:
        """Check if a specific actor has control.

        Args:
            session_id: Session identifier
            actor: "agent" or "human"

        Returns:
            True if the specified actor currently has control.
        """
        state = await self.get_state(session_id)
        if state is None:
            # Default: agent has control
            return actor == "agent"
        return state.controller.value == actor

    async def check_and_gate(self, session_id: str, reason: str = "") -> None:
        """Gate check: raise ControlGatedError if human has control.

        Call this before executing any AI action.

        Args:
            session_id: Session identifier
            reason: Optional reason for the attempted action

        Raises:
            ControlGatedError: If human has control
        """
        if await self.has_control(session_id, "human"):
            state = await self.get_state(session_id)
            raise ControlGatedError(
                session_id=session_id,
                reason=state.reason if state else "",
            )


__all__ = ["ControlManager", "ControlState", "Controller", "ControlGatedError"]
