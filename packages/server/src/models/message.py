"""
Message models for WebSocket communication
"""

from enum import Enum
from typing import Any, Optional
from pydantic import BaseModel, Field


class MessageType(str, Enum):
    """Types of messages that can be sent over WebSocket"""

    # Connection management
    CONNECT = "connect"
    DISCONNECT = "disconnect"
    PING = "ping"
    PONG = "pong"

    # State management
    STATE_GET = "state_get"
    STATE_SET = "state_set"
    STATE_DELETE = "state_delete"
    STATE_UPDATE = "state_update"

    # Component operations
    COMPONENT_CREATE = "component_create"
    COMPONENT_UPDATE = "component_update"
    COMPONENT_DELETE = "component_delete"
    COMPONENT_GET = "component_get"

    # Navigation
    NAVIGATE = "navigate"

    # Errors
    ERROR = "error"

    # Agent operations
    AGENT_ACTION = "agent_action"
    AGENT_RESPONSE = "agent_response"

    # Human interlude (Phase 3)
    CONTROL_TAKEOVER = "control_takeover"
    CONTROL_RETURN = "control_return"
    HUMAN_INTERLUDE_START = "human_interlude_start"
    HUMAN_INTERLUDE_END = "human_interlude_end"


class MessageRole(str, Enum):
    """Roles for chat messages"""
    SYSTEM = "system"
    USER = "user"
    ASSISTANT = "assistant"
    TOOL = "tool"


class Message(BaseModel):
    """Base message model for WebSocket communication"""

    model_config = {"use_enum_values": True}

    type: MessageType = Field(..., description="Type of the message")
    session_id: Optional[str] = Field(None, description="Session ID for the connection")
    data: Optional[dict[str, Any]] = Field(default_factory=dict, description="Message payload")
    request_id: Optional[str] = Field(None, description="Request ID for correlation")
    timestamp: Optional[float] = Field(None, description="Message timestamp")
    # Chat message fields (used by adapters)
    role: Optional[MessageRole] = Field(None, description="Role in conversation")
    content: Optional[str] = Field(None, description="Message text content")


__all__ = ["MessageType", "Message", "MessageRole"]

