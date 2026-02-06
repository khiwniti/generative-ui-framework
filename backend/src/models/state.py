"""State management models."""
from datetime import datetime
from typing import Any, Dict

from pydantic import BaseModel, Field


class StateEntry(BaseModel):
    """Single state entry with metadata."""

    key: str = Field(..., min_length=1)
    value: Any
    metadata: Dict[str, Any] = Field(default_factory=lambda: {
        'last_modified': 0,
        'modified_by': '',
        'version': 0
    })


class StateSnapshot(BaseModel):
    """Complete state snapshot at a point in time."""

    entries: Dict[str, StateEntry]
    timestamp: int
    version: int


class StateChange(BaseModel):
    """Record of a state change for transaction log."""

    key: str
    value: Any
    timestamp: datetime = Field(default_factory=datetime.now)
    session_id: str
    previous_value: Any = None
