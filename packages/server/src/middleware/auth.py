"""
Authentication middleware for the Generative UI Framework.

Provides:
- JWT token validation
- Tenant/user extraction
- Optional auth mode for development
"""

import logging
from typing import Optional

import jwt
from fastapi import HTTPException, Request, WebSocket
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel

logger = logging.getLogger(__name__)

security = HTTPBearer(auto_error=False)


class AuthenticatedUser(BaseModel):
    """Authenticated user context."""

    user_id: str
    tenant_id: str
    roles: list[str] = ["viewer"]
    session_id: Optional[str] = None
    raw_token: Optional[str] = None


class AuthMiddleware:
    """JWT authentication middleware.

    Validates Bearer tokens and extracts user/tenant context.
    Falls back to anonymous access when AUTH_REQUIRED is False.
    """

    def __init__(
        self,
        secret_key: str = "",
        algorithm: str = "HS256",
        required: bool = True,
        issuer: Optional[str] = None,
        audience: Optional[str] = None,
    ):
        self.secret_key = secret_key
        self.algorithm = algorithm
        self.required = required
        self.issuer = issuer
        self.audience = audience

    async def authenticate(self, request: Request) -> AuthenticatedUser:
        """Authenticate a REST request.

        Returns:
            AuthenticatedUser if valid token or auth not required.

        Raises:
            HTTPException: If auth required and token invalid.
        """
        credentials: Optional[HTTPAuthorizationCredentials] = await security(request)

        if credentials is None:
            if self.required:
                raise HTTPException(status_code=401, detail="Authentication required")
            return AuthenticatedUser(
                user_id="anonymous",
                tenant_id="default",
                roles=["viewer"],
            )

        return self._decode_token(credentials.credentials)

    async def authenticate_ws(self, websocket: WebSocket) -> AuthenticatedUser:
        """Authenticate a WebSocket connection.

        Accepts token via:
        1. Query parameter: ?token=<jwt>
        2. Cookie: token=<jwt>
        """
        token = websocket.query_params.get("token") or websocket.cookies.get("token")

        if token is None:
            if self.required:
                await websocket.close(code=4001, reason="Authentication required")
                raise HTTPException(status_code=401, detail="Authentication required")
            return AuthenticatedUser(
                user_id="anonymous",
                tenant_id="default",
                roles=["viewer"],
            )

        try:
            return self._decode_token(token)
        except Exception:
            await websocket.close(code=4003, reason="Invalid token")
            raise HTTPException(status_code=401, detail="Invalid token")

    def _decode_token(self, token: str) -> AuthenticatedUser:
        """Decode and validate a JWT token."""
        options = {}
        if not self.required:
            options["verify_signature"] = False

        try:
            payload = jwt.decode(
                token,
                self.secret_key if self.secret_key else "",
                algorithms=[self.algorithm],
                issuer=self.issuer,
                audience=self.audience,
                options=options,
            )
        except jwt.ExpiredSignatureError:
            raise HTTPException(status_code=401, detail="Token expired")
        except jwt.InvalidTokenError as e:
            raise HTTPException(status_code=401, detail=f"Invalid token: {e}")

        return AuthenticatedUser(
            user_id=payload.get("sub", "anonymous"),
            tenant_id=payload.get("tenant_id", "default"),
            roles=payload.get("roles", ["viewer"]),
            raw_token=token,
        )


__all__ = ["AuthMiddleware", "AuthenticatedUser"]
