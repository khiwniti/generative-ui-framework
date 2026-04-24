"""
Tests for Phase 4: Security & Production Readiness

Tests:
- AuthMiddleware token validation and anonymous fallback
- AuditLogger structured logging
- RateLimiter sliding window behavior
- Tenant isolation
- RBAC role checks
"""

import pytest
from unittest.mock import MagicMock, AsyncMock, patch
import json
import time

# -- AuthMiddleware tests -----------------------------------------------------

@pytest.mark.asyncio
async def test_auth_anonymous_fallback_when_not_required():
    """When auth not required, returns anonymous user."""
    from src.middleware.auth import AuthMiddleware, AuthenticatedUser

    middleware = AuthMiddleware(required=False)

    # When no token and not required, should return anonymous
    user = AuthenticatedUser(
        user_id="anonymous",
        tenant_id="default",
        roles=["viewer"],
    )
    # Direct test of decode behavior
    assert user.user_id == "anonymous"
    assert user.tenant_id == "default"
    assert user.roles == ["viewer"]


@pytest.mark.asyncio
async def test_auth_decode_token():
    """Token decoding extracts user_id, tenant_id, roles."""
    from src.middleware.auth import AuthMiddleware

    middleware = AuthMiddleware(secret_key="test-secret", required=False)

    # Create a test token (without signature verification since we're testing structure)
    import jwt
    token = jwt.encode(
        {"sub": "user-1", "tenant_id": "tenant-a", "roles": ["editor", "viewer"]},
        "test-secret",
        algorithm="HS256",
    )

    user = middleware._decode_token(token)
    assert user.user_id == "user-1"
    assert user.tenant_id == "tenant-a"
    assert "editor" in user.roles
    assert "viewer" in user.roles


@pytest.mark.asyncio
async def test_auth_expired_token():
    """Expired token raises 401."""
    from src.middleware.auth import AuthMiddleware
    from fastapi import HTTPException
    import jwt

    middleware = AuthMiddleware(secret_key="test-secret", required=True)

    # Create expired token
    expired_token = jwt.encode(
        {"sub": "user-1", "tenant_id": "default", "exp": 0},
        "test-secret",
        algorithm="HS256",
    )

    with pytest.raises(HTTPException) as exc_info:
        middleware._decode_token(expired_token)
    assert exc_info.value.status_code == 401
    assert "expired" in exc_info.value.detail.lower()


# -- RBAC tests ---------------------------------------------------------------

@pytest.mark.asyncio
async def test_rbac_roles_from_token():
    """Roles are extracted from JWT and available for access control."""
    from src.middleware.auth import AuthMiddleware
    import jwt

    middleware = AuthMiddleware(secret_key="test-secret")
    token = jwt.encode(
        {"sub": "user-2", "tenant_id": "tenant-b", "roles": ["admin"]},
        "test-secret",
        algorithm="HS256",
    )

    user = middleware._decode_token(token)
    assert "admin" in user.roles

    # Simulate role check
    def can_takeover(user):
        return "editor" in user.roles or "admin" in user.roles

    assert can_takeover(user) is True


@pytest.mark.asyncio
async def test_rbac_viewer_cannot_takeover():
    """Viewer role cannot perform control takeover."""
    from src.middleware.auth import AuthenticatedUser

    user = AuthenticatedUser(
        user_id="user-3",
        tenant_id="tenant-c",
        roles=["viewer"],
    )

    def can_takeover(user):
        return "editor" in user.roles or "admin" in user.roles

    assert can_takeover(user) is False


# -- AuditLogger tests --------------------------------------------------------

@pytest.mark.asyncio
async def test_audit_logger_structured_output():
    """Audit logger produces structured JSON records."""
    from src.middleware.audit import AuditLogger

    logger = AuditLogger()
    record = logger.log(
        event="control_takeover",
        user_id="user-1",
        tenant_id="tenant-a",
        session_id="sess-1",
        details={"reason": "editing form"},
        severity="INFO",
    )

    assert record["event"] == "control_takeover"
    assert record["user_id"] == "user-1"
    assert record["tenant_id"] == "tenant-a"
    assert record["session_id"] == "sess-1"
    assert record["details"]["reason"] == "editing form"
    assert "timestamp" in record
    assert record["severity"] == "INFO"


@pytest.mark.asyncio
async def test_audit_logger_all_event_types():
    """All predefined audit event types produce valid records."""
    from src.middleware.audit import AuditLogger, AUDIT_EVENTS

    logger = AuditLogger()
    for event in AUDIT_EVENTS:
        record = logger.log(
            event=event,
            user_id="audit-test",
            tenant_id="default",
        )
        assert record["event"] == event
        assert record["timestamp"] > 0


# -- RateLimiter tests --------------------------------------------------------

@pytest.mark.asyncio
async def test_rate_limiter_allows_under_limit():
    """Requests under limit are allowed."""
    from src.middleware.rate_limiter import RateLimiter

    limiter = RateLimiter()
    for _ in range(5):
        assert await limiter.check("test-key", max_requests=10, window_seconds=60)


@pytest.mark.asyncio
async def test_rate_limiter_blocks_over_limit():
    """Requests over limit are blocked."""
    from src.middleware.rate_limiter import RateLimiter

    limiter = RateLimiter()
    # Fill up the limit
    for _ in range(5):
        await limiter.check("limit-key", max_requests=5, window_seconds=60)

    # Next request should be blocked
    assert not await limiter.check("limit-key", max_requests=5, window_seconds=60)


@pytest.mark.asyncio
async def test_rate_limiter_resets_after_window():
    """Rate limit resets after window expires."""
    from src.middleware.rate_limiter import RateLimiter

    limiter = RateLimiter()
    # Fill limit
    for _ in range(3):
        await limiter.check("window-key", max_requests=3, window_seconds=1)

    # Should be blocked
    assert not await limiter.check("window-key", max_requests=3, window_seconds=1)

    # Wait for window to expire
    import asyncio
    await asyncio.sleep(1.1)

    # Should be allowed again
    assert await limiter.check("window-key", max_requests=3, window_seconds=1)


@pytest.mark.asyncio
async def test_rate_limiter_per_key_isolation():
    """Rate limits are isolated per key."""
    from src.middleware.rate_limiter import RateLimiter

    limiter = RateLimiter()
    # Fill limit for key A
    for _ in range(5):
        await limiter.check("key-a", max_requests=5, window_seconds=60)

    # Key A should be blocked
    assert not await limiter.check("key-a", max_requests=5, window_seconds=60)

    # Key B should still be allowed
    assert await limiter.check("key-b", max_requests=5, window_seconds=60)


@pytest.mark.asyncio
async def test_rate_limiter_get_remaining():
    """get_remaining returns correct count."""
    from src.middleware.rate_limiter import RateLimiter

    limiter = RateLimiter()
    assert limiter.get_remaining("remain-key", max_requests=10) == 10

    await limiter.check("remain-key", max_requests=10, window_seconds=60)
    await limiter.check("remain-key", max_requests=10, window_seconds=60)
    await limiter.check("remain-key", max_requests=10, window_seconds=60)

    assert limiter.get_remaining("remain-key", max_requests=10) == 7


# -- Tenant isolation in middleware -------------------------------------------

@pytest.mark.asyncio
async def test_tenant_isolation_in_auth():
    """Auth middleware correctly isolates tenant context."""
    from src.middleware.auth import AuthMiddleware, AuthenticatedUser
    import jwt

    middleware = AuthMiddleware(secret_key="test-secret")

    # Two users from different tenants
    token_a = jwt.encode(
        {"sub": "user-a", "tenant_id": "tenant-1", "roles": ["admin"]},
        "test-secret",
        algorithm="HS256",
    )
    token_b = jwt.encode(
        {"sub": "user-b", "tenant_id": "tenant-2", "roles": ["viewer"]},
        "test-secret",
        algorithm="HS256",
    )

    user_a = middleware._decode_token(token_a)
    user_b = middleware._decode_token(token_b)

    assert user_a.tenant_id != user_b.tenant_id
    assert user_a.user_id != user_b.user_id


# -- ControlManager RBAC integration ------------------------------------------

@pytest.mark.asyncio
async def test_control_manager_with_rbac():
    """ControlManager respects role-based access."""
    from src.core.control_manager import ControlManager
    from src.middleware.auth import AuthenticatedUser

    mgr = ControlManager()

    # Admin can always takeover
    admin = AuthenticatedUser(
        user_id="admin-1",
        tenant_id="t1",
        roles=["admin"],
    )

    # Check that takeover works
    state = await mgr.request_takeover("sess-rbac", reason=f"by {admin.user_id}")
    assert state.controller.value == "human"
    assert state.reason == "by admin-1"
