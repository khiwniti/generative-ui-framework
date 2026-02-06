"""Session management models."""
from datetime import datetime, timedelta
from typing import Any, Dict, List
from uuid import uuid4

from pydantic import BaseModel, Field


class Session(BaseModel):
    """Client session with state and metadata."""

    session_id: str = Field(default_factory=lambda: str(uuid4()))
    user_id: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.now)
    last_activity: datetime = Field(default_factory=datetime.now)
    state: Dict[str, Any] = Field(default_factory=dict)
    active_agents: List[str] = Field(default_factory=list)
    current_route: str = "/"
    metadata: Dict[str, Any] = Field(default_factory=dict)

    def update_activity(self) -> None:
        """Update last activity timestamp."""
        self.last_activity = datetime.now()

    def is_expired(self, timeout_seconds: int = 3600) -> bool:
        """Check if session has expired due to inactivity."""
        elapsed = (datetime.now() - self.last_activity).total_seconds()
        return elapsed > timeout_seconds


from typing import Optional  # Added for Optional[str]
