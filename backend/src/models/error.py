"""Error response models and error codes."""
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class ErrorCode(str, Enum):
    """Standard error codes across the framework."""

    # Validation
    INVALID_SCHEMA = "INVALID_SCHEMA"
    INVALID_PROPS = "INVALID_PROPS"
    MISSING_REQUIRED_FIELD = "MISSING_REQUIRED_FIELD"

    # Runtime
    COMPONENT_NOT_FOUND = "COMPONENT_NOT_FOUND"
    RENDER_FAILED = "RENDER_FAILED"
    STATE_SYNC_FAILED = "STATE_SYNC_FAILED"
    CONNECTION_FAILED = "CONNECTION_FAILED"

    # Security
    XSS_DETECTED = "XSS_DETECTED"
    RATE_LIMIT_EXCEEDED = "RATE_LIMIT_EXCEEDED"
    UNAUTHORIZED = "UNAUTHORIZED"
    FORBIDDEN = "FORBIDDEN"

    # Integration
    ADAPTER_ERROR = "ADAPTER_ERROR"
    AGENT_UNAVAILABLE = "AGENT_UNAVAILABLE"


class ErrorDetail(BaseModel):
    """Detailed error information."""

    code: ErrorCode
    message: str
    details: Optional[Dict[str, Any]] = None
    suggestions: Optional[List[str]] = None
    timestamp: int
    request_id: Optional[str] = None


class ErrorResponse(BaseModel):
    """Standard error response format."""

    error: ErrorDetail

    class Config:
        use_enum_values = True
