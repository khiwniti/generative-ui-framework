"""
Minimal agent and tool call models for the server.
These placeholders satisfy imports used by the adapters.
Replace with full implementations if needed.
"""

from pydantic import BaseModel, Field
from typing import Any, Dict, List, Optional

# Re-export the Message model for compatibility
from .message import Message as Message

class ToolCall(BaseModel):
    """Representation of a tool call requested by the agent.
    This mirrors the structure expected by adapters.
    """

    name: str = Field(..., description="Name of the tool/function to invoke")
    arguments: Dict[str, Any] = Field(default_factory=dict, description="Arguments for the tool")
    id: Optional[str] = Field(None, description="Optional identifier for the call")
    result: Optional[Any] = Field(None, description="Result after execution")

class AgentResponse(BaseModel):
    """Simple response model from an AI agent.
    Fields can be expanded as the project evolves.
    """

    message: str = Field(default="", description="The textual response from the agent")
    content: str = Field(default="", description="Alias for message (backward compatibility)")
    tool_calls: List[ToolCall] = Field(default_factory=list, description="Tool calls executed")
    session_id: Optional[str] = Field(None, description="Session this response belongs to")
    error: Optional[str] = Field(None, description="Error message if any")
    # Optional metadata (e.g., model used, token usage)
    metadata: Optional[Dict[str, Any]] = Field(default_factory=dict)

__all__ = ["Message", "AgentResponse", "ToolCall"]
