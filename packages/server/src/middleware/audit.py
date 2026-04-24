"""
Audit logging for the Generative UI Framework.

Structured JSON audit log for compliance and debugging.
Captures:
- Authentication events
- Control state changes (takeover/return)
- Component CRUD operations
- State mutations
"""

import json
import logging
import time
from typing import Any, Dict, Optional

logger = logging.getLogger("genui.audit")


class AuditLogger:
    """Structured audit logger.

    Writes to a dedicated audit logger (genui.audit) in JSON format.
    Can optionally persist to Redis for cross-instance access.
    """

    def __init__(self, redis_client=None, namespace: str = "genui"):
        self.redis_client = redis_client
        self.namespace = namespace

    def log(
        self,
        event: str,
        user_id: str,
        tenant_id: str,
        session_id: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
        severity: str = "INFO",
    ) -> Dict[str, Any]:
        """Log an audit event.

        Args:
            event: Event type (e.g., "control_takeover", "component_create")
            user_id: User who triggered the event
            tenant_id: Tenant context
            session_id: Optional session ID
            details: Event-specific details
            severity: Log severity (INFO, WARNING, ERROR, CRITICAL)

        Returns:
            The audit record dict
        """
        record = {
            "timestamp": time.time(),
            "event": event,
            "user_id": user_id,
            "tenant_id": tenant_id,
            "session_id": session_id,
            "severity": severity,
            "details": details or {},
        }

        # Log to stdout/file via structured logger
        log_method = getattr(logger, severity.lower(), logger.info)
        log_method(json.dumps(record))

        # Persist to Redis for queryability
        if self.redis_client:
            try:
                key = f"{self.namespace}:audit:{tenant_id}"
                self.redis_client.lpush(key, json.dumps(record))
                # Keep last 10000 events per tenant
                self.redis_client.ltrim(key, 0, 9999)
            except Exception as e:
                logger.warning(f"Failed to persist audit log to Redis: {e}")

        return record

    def get_audit_log(
        self,
        tenant_id: str,
        limit: int = 100,
        offset: int = 0,
        event_type: Optional[str] = None,
        user_id: Optional[str] = None,
    ) -> list[Dict[str, Any]]:
        """Retrieve audit log entries.

        Args:
            tenant_id: Tenant to query
            limit: Max entries to return
            offset: Skip first N entries
            event_type: Filter by event type
            user_id: Filter by user ID

        Returns:
            List of audit record dicts
        """
        if not self.redis_client:
            return []

        key = f"{self.namespace}:audit:{tenant_id}"
        entries = self.redis_client.lrange(key, offset, offset + limit - 1)

        results = []
        for entry in entries:
            try:
                record = json.loads(entry)
                if event_type and record.get("event") != event_type:
                    continue
                if user_id and record.get("user_id") != user_id:
                    continue
                results.append(record)
            except json.JSONDecodeError:
                continue

        return results


# Pre-configured event types
AUDIT_EVENTS = {
    "auth_login": "User authenticated",
    "auth_logout": "User logged out",
    "auth_failed": "Authentication failed",
    "control_takeover": "Human took UI control",
    "control_return": "Human returned control to AI",
    "component_create": "Component created",
    "component_update": "Component updated",
    "component_delete": "Component deleted",
    "state_set": "State value set",
    "state_delete": "State value deleted",
    "chat_message": "Chat message sent",
}

__all__ = ["AuditLogger", "AUDIT_EVENTS"]
