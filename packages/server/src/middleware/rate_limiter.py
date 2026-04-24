"""
Rate limiting middleware for the Generative UI Framework.

Per-session and per-tenant rate limiting using Redis-backed sliding window.
"""

import time
import logging
from typing import Optional

from fastapi import HTTPException, Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

logger = logging.getLogger(__name__)


class RateLimiter:
    """Redis-backed sliding window rate limiter.

    Tracks request counts per key (session_id or tenant_id)
    within a configurable time window.
    """

    def __init__(self, redis_client=None):
        self.redis_client = redis_client
        # In-memory fallback
        self._windows: dict[str, list[float]] = {}

    async def check(
        self,
        key: str,
        max_requests: int = 60,
        window_seconds: int = 60,
    ) -> bool:
        """Check if a request is allowed.

        Args:
            key: Rate limit key (session_id, tenant_id, IP)
            max_requests: Max requests allowed in window
            window_seconds: Sliding window duration in seconds

        Returns:
            True if allowed, False if rate limited.
        """
        now = time.time()
        cutoff = now - window_seconds

        if self.redis_client:
            # Use Redis sorted set for accurate sliding window
            redis_key = f"genui:ratelimit:{key}"
            pipe = self.redis_client.pipeline()
            # Remove expired entries
            pipe.zremrangebyscore(redis_key, 0, cutoff)
            # Count current entries
            pipe.zcard(redis_key)
            # Add new entry
            pipe.zadd(redis_key, {str(now): now})
            # Set expiry on the key
            pipe.expire(redis_key, window_seconds * 2)
            _, count, _, _ = await pipe.execute()

            if count >= max_requests:
                return False
            return True
        else:
            # In-memory fallback
            if key not in self._windows:
                self._windows[key] = []

            # Prune old entries
            self._windows[key] = [
                t for t in self._windows[key] if t > cutoff
            ]

            if len(self._windows[key]) >= max_requests:
                return False

            self._windows[key].append(now)
            return True

    def get_remaining(
        self,
        key: str,
        max_requests: int = 60,
        window_seconds: int = 60,
    ) -> int:
        """Get remaining requests in current window."""
        now = time.time()
        cutoff = now - window_seconds

        if self.redis_client:
            redis_key = f"genui:ratelimit:{key}"
            count = self.redis_client.zcount(redis_key, cutoff, now)
            return max(0, max_requests - count)
        else:
            if key not in self._windows:
                return max_requests
            count = len([t for t in self._windows[key] if t > cutoff])
            return max(0, max_requests - count)


# Default rate limit configurations
RATE_LIMITS = {
    "chat": {"max_requests": 30, "window_seconds": 60},
    "component": {"max_requests": 100, "window_seconds": 60},
    "state": {"max_requests": 200, "window_seconds": 60},
    "control": {"max_requests": 10, "window_seconds": 60},
}

__all__ = ["RateLimiter", "RATE_LIMITS"]
