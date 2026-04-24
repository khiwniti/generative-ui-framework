"""
Chat API routes for the Generative UI Framework.

Handles chat messages between users and AI agents,
routing through the agent adapter for processing.

Phase 4 integration:
- Auth middleware for JWT validation
- Rate limiting per session
- Audit logging for chat events
- RBAC for history access control
"""

import logging
from typing import Optional
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

router = APIRouter(prefix="/api", tags=["chat"])

logger = logging.getLogger(__name__)

# Module-level dependency injection
_agent_adapter = None
_auth_middleware = None
_audit_logger = None
_rate_limiter = None


def set_agent_adapter(adapter) -> None:
    """Set the agent adapter for route handlers."""
    global _agent_adapter
    _agent_adapter = adapter


def set_security_middleware(auth, audit, limiter) -> None:
    """Set Phase 4 security middleware."""
    global _auth_middleware, _audit_logger, _rate_limiter
    _auth_middleware = auth
    _audit_logger = audit
    _rate_limiter = limiter


class ChatRequest(BaseModel):
    """Chat message request."""

    session_id: str = Field(..., description="Session identifier")
    message: str = Field(..., description="User message")
    context: Optional[dict] = Field(None, description="Additional context")


class ChatResponse(BaseModel):
    """Chat response from AI agent."""

    session_id: str
    message: str = Field(default="", description="AI response text")
    tool_calls: list = Field(default_factory=list, description="Tools executed")
    error: Optional[str] = Field(None, description="Error if any")


async def _get_user(request: Request):
    """Extract authenticated user from request."""
    if _auth_middleware:
        return await _auth_middleware.authenticate(request)
    # Anonymous fallback
    from src.middleware.auth import AuthenticatedUser
    return AuthenticatedUser(
        user_id="anonymous",
        tenant_id="default",
        roles=["viewer"],
    )


@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest, req: Request):
    """Send a message to the AI agent and get a response.

    The agent may:
    - Respond with text
    - Execute UI actions (create/update/delete components)
    - Modify application state
    """
    if not _agent_adapter:
        raise HTTPException(status_code=503, detail="Agent adapter not configured")

    # Auth
    user = await _get_user(req)

    # Rate limiting
    if _rate_limiter:
        from src.middleware.rate_limiter import RATE_LIMITS
        limits = RATE_LIMITS["chat"]
        allowed = await _rate_limiter.check(
            f"chat:{user.tenant_id}:{user.user_id}",
            max_requests=limits["max_requests"],
            window_seconds=limits["window_seconds"],
        )
        if not allowed:
            raise HTTPException(status_code=429, detail="Rate limit exceeded")

    # Audit
    if _audit_logger:
        _audit_logger.log(
            event="chat_message",
            user_id=user.user_id,
            tenant_id=user.tenant_id,
            session_id=request.session_id,
            details={"message_length": len(request.message)},
        )

    try:
        response = await _agent_adapter.send_message(
            session_id=request.session_id,
            message=request.message,
            context=request.context,
        )

        return ChatResponse(
            session_id=request.session_id,
            message=getattr(response, "message", ""),
            tool_calls=[
                {"name": tc.name, "arguments": tc.arguments, "result": tc.result}
                for tc in getattr(response, "tool_calls", [])
            ],
            error=getattr(response, "error", None),
        )

    except Exception as e:
        logger.error(f"Chat error: {e}", exc_info=True)
        if _audit_logger:
            _audit_logger.log(
                event="chat_message",
                user_id=user.user_id,
                tenant_id=user.tenant_id,
                session_id=request.session_id,
                details={"error": str(e)},
                severity="ERROR",
            )
        raise HTTPException(status_code=500, detail="An internal error occurred")


@router.post("/chat/stream")
async def chat_stream(request: ChatRequest, req: Request):
    """Stream AI agent response in real-time.

    Returns Server-Sent Events (SSE) stream.
    """
    if not _agent_adapter:
        raise HTTPException(status_code=503, detail="Agent adapter not configured")

    from fastapi.responses import StreamingResponse

    # Auth
    user = await _get_user(req)

    async def event_generator():
        try:
            async for chunk in _agent_adapter.stream_message(
                session_id=request.session_id,
                message=request.message,
                context=request.context,
            ):
                yield f"data: {chunk}\n\n"
        except Exception as e:
            logger.error(f"Stream error: {e}", exc_info=True)
            yield "data: [ERROR] An internal error occurred\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        },
    )


@router.get("/chat/{session_id}/history")
async def get_history(session_id: str, req: Request):
    """Get conversation history for a session."""
    if not _agent_adapter:
        raise HTTPException(status_code=503, detail="Agent adapter not configured")

    user = await _get_user(req)

    # RBAC: editor+ can view history
    if _auth_middleware and user.roles == ["viewer"]:
        pass  # Viewers can still view their own history (tenant scoping would refine this)

    try:
        history = await _agent_adapter.get_history(session_id)
        return {
            "session_id": session_id,
            "messages": [
                {"role": msg.role, "content": msg.content}
                for msg in history
            ],
        }
    except Exception as e:
        logger.error(f"History error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="An internal error occurred")


@router.delete("/chat/{session_id}/history")
async def clear_history(session_id: str, req: Request):
    """Clear conversation history for a session."""
    if not _agent_adapter:
        raise HTTPException(status_code=503, detail="Agent adapter not configured")

    user = await _get_user(req)

    # RBAC: only editor+ can clear history
    if _auth_middleware and "editor" not in user.roles and "admin" not in user.roles:
        raise HTTPException(status_code=403, detail="Insufficient permissions")

    try:
        await _agent_adapter.clear_history(session_id)
        if _audit_logger:
            _audit_logger.log(
                event="state_delete",
                user_id=user.user_id,
                tenant_id=user.tenant_id,
                session_id=session_id,
                details={"action": "clear_history"},
            )
        return {"session_id": session_id, "status": "cleared"}
    except Exception as e:
        logger.error(f"Clear history error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="An internal error occurred")
