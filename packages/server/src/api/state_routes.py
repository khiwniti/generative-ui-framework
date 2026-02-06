"""
REST API routes for state management
"""

from typing import Any, Dict, Optional

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from ..core.state_manager import StateManager

router = APIRouter(prefix="/api/state", tags=["state"])

# This will be injected by main.py
state_manager: Optional[StateManager] = None


def set_state_manager(manager: StateManager) -> None:
    """Set the state manager instance"""
    global state_manager
    state_manager = manager


class StateGetRequest(BaseModel):
    """Request to get state value"""

    key: str
    default: Optional[Any] = None


class StateSetRequest(BaseModel):
    """Request to set state value"""

    key: str
    value: Any
    notify: bool = True


class StateDeleteRequest(BaseModel):
    """Request to delete state value"""

    key: str
    notify: bool = True


@router.get("/{session_id}")
async def get_state(
    session_id: str, key: str = Query(...), default: Optional[str] = Query(None)
) -> Dict[str, Any]:
    """
    Get a state value

    Args:
        session_id: Session ID
        key: State key
        default: Optional default value

    Returns:
        State value response
    """
    if not state_manager:
        raise HTTPException(status_code=500, detail="State manager not initialized")

    value = await state_manager.get(session_id, key, default)

    return {"session_id": session_id, "key": key, "value": value}


@router.post("/{session_id}")
async def set_state(session_id: str, request: StateSetRequest) -> Dict[str, Any]:
    """
    Set a state value

    Args:
        session_id: Session ID
        request: State set request

    Returns:
        Success response
    """
    if not state_manager:
        raise HTTPException(status_code=500, detail="State manager not initialized")

    await state_manager.set(session_id, request.key, request.value, request.notify)

    return {
        "session_id": session_id,
        "key": request.key,
        "value": request.value,
        "status": "success",
    }


@router.delete("/{session_id}")
async def delete_state(session_id: str, request: StateDeleteRequest) -> Dict[str, Any]:
    """
    Delete a state value

    Args:
        session_id: Session ID
        request: State delete request

    Returns:
        Success response
    """
    if not state_manager:
        raise HTTPException(status_code=500, detail="State manager not initialized")

    await state_manager.delete(session_id, request.key, request.notify)

    return {"session_id": session_id, "key": request.key, "status": "deleted"}


@router.get("/{session_id}/all")
async def get_all_state(session_id: str) -> Dict[str, Any]:
    """
    Get all state for a session

    Args:
        session_id: Session ID

    Returns:
        All state values
    """
    if not state_manager:
        raise HTTPException(status_code=500, detail="State manager not initialized")

    state = await state_manager.get_all(session_id)

    return {"session_id": session_id, "state": state}


@router.delete("/{session_id}/all")
async def clear_session_state(session_id: str) -> Dict[str, Any]:
    """
    Clear all state for a session

    Args:
        session_id: Session ID

    Returns:
        Success response
    """
    if not state_manager:
        raise HTTPException(status_code=500, detail="State manager not initialized")

    await state_manager.clear_session(session_id)

    return {"session_id": session_id, "status": "cleared"}


@router.get("/{session_id}/snapshot")
async def get_snapshot(session_id: str) -> Dict[str, Any]:
    """
    Get a state snapshot

    Args:
        session_id: Session ID

    Returns:
        State snapshot
    """
    if not state_manager:
        raise HTTPException(status_code=500, detail="State manager not initialized")

    snapshot = await state_manager.snapshot(session_id)

    return snapshot
