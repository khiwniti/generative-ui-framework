"""Message protocol definitions for WebSocket communication."""
from datetime import datetime
from enum import Enum
from typing import Any, Dict, Literal, Optional
from uuid import UUID, uuid4

from pydantic import BaseModel, Field


class MessageType(str, Enum):
    """Valid message types for WebSocket communication."""

    COMPONENT_CREATE = "component.create"
    COMPONENT_UPDATE = "component.update"
    COMPONENT_DELETE = "component.delete"
    STATE_SET = "state.set"
    STATE_GET = "state.get"
    STATE_CHANGED = "state.changed"
    NAVIGATE = "navigate"
    AGENT_MESSAGE = "agent.message"
    ERROR = "error"
    PING = "ping"
    PONG = "pong"


class MessageMetadata(BaseModel):
    """Metadata for message tracking and correlation."""

    message_id: str = Field(default_factory=lambda: str(uuid4()))
    timestamp: int = Field(default_factory=lambda: int(datetime.now().timestamp() * 1000))
    session_id: str
    agent_id: Optional[str] = None
    correlation_id: Optional[str] = None


class Message(BaseModel):
    """Standard message envelope for all WebSocket communication."""

    type: MessageType
    payload: Dict[str, Any]
    metadata: MessageMetadata

    class Config:
        use_enum_values = True
