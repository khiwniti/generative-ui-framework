"""
Session models for the Generative UI Framework
"""

from enum import Enum
from typing import Any, Dict, Optional
from pydantic import BaseModel, Field


class SessionStatus(str, Enum):
    """Agent session lifecycle status."""
    ACTIVE = "active"
    PAUSED = "paused"
    CLOSED = "closed"


class AgentConfig(BaseModel):
    """Configuration for an AI agent in a session."""

    model: str = Field(default="nvidia/nemotron-4-340b-instruct")
    temperature: float = Field(default=0.7)
    max_tokens: int = Field(default=4096)
    tools: Optional[list[str]] = Field(None, description="Enabled tool names")
    provider: str = Field(default="nim", description="LLM provider: nim, openai, stub")


class AgentSession(BaseModel):
    """Full session state for an AI agent.

    Used for API responses and inter-service communication.
    For internal lifecycle management, see AgentSessionManager.
    """

    session_id: str = Field(..., description="Unique session identifier")
    status: SessionStatus = Field(default=SessionStatus.ACTIVE)
    agent_config: AgentConfig = Field(default_factory=AgentConfig)
    message_count: int = Field(default=0, description="Number of messages in session")
    created_at: float = Field(..., description="Session creation timestamp")
    last_active: float = Field(..., description="Last activity timestamp")
    metadata: Dict[str, Any] = Field(default_factory=dict)


__all__ = ["SessionStatus", "AgentConfig", "AgentSession"]
