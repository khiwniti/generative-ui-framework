"""
State models for the Generative UI Framework
"""

from typing import Any, Dict, Optional
from pydantic import BaseModel, Field


class StateKey(BaseModel):
    """Scoped state key for multi-agent, session-based state."""

    session_id: str = Field(..., description="Session this state belongs to")
    agent_id: Optional[str] = Field(None, description="Agent that owns this key (for multi-agent)")
    key: str = Field(..., description="State key name")

    def to_redis_key(self, prefix: str = "genui") -> str:
        """Convert to Redis key with proper scoping."""
        parts = [prefix, self.session_id]
        if self.agent_id:
            parts.extend(["agent", self.agent_id])
        parts.append(self.key)
        return ":".join(parts)


class StateValue(BaseModel):
    """Value stored in state with metadata."""

    value: Any = Field(..., description="The actual state value")
    version: int = Field(default=1, description="Version number for conflict resolution")
    timestamp: float = Field(..., description="When this value was set")
    agent_id: Optional[str] = Field(None, description="Agent that set this value")


class StateTransaction(BaseModel):
    """Transaction log entry for state changes."""

    session_id: str
    key: str
    operation: str = Field(..., description="set, delete, or update")
    old_value: Optional[Any] = None
    new_value: Optional[Any] = None
    timestamp: float
    agent_id: Optional[str] = None


__all__ = ["StateKey", "StateValue", "StateTransaction"]
