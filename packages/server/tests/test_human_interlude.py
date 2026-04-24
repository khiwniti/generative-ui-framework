"""
Integration tests for Human Interlude (takeover/handoff) flow.

Tests:
- ControlManager state transitions
- AI gating: actions blocked when human has control
- Idempotent takeover/return
- WebSocket message handling
- State snapshot on handoff
"""

import pytest
from unittest.mock import AsyncMock, MagicMock

from src.core.control_manager import (
    ControlManager,
    ControlState,
    Controller,
    ControlGatedError,
)
from src.core.state_manager import StateManager


# -- ControlManager basic tests ----------------------------------------------

@pytest.fixture
def state_mgr():
    """StateManager in in-memory mode."""
    return StateManager(redis_url="", namespace="genui")


@pytest.fixture
def control_mgr(state_mgr):
    """ControlManager with in-memory StateManager, no WS."""
    return ControlManager(state_manager=state_mgr)


@pytest.mark.asyncio
async def test_default_control_is_agent(control_mgr):
    """By default, agent has control."""
    assert await control_mgr.has_control("sess-1", "agent") is True
    assert await control_mgr.has_control("sess-1", "human") is False


@pytest.mark.asyncio
async def test_takeover_switches_to_human(control_mgr):
    """Human takeover switches control to human."""
    state = await control_mgr.request_takeover("sess-1", "testing")
    assert state.controller == Controller.HUMAN
    assert state.reason == "testing"
    assert state.taken_at is not None
    assert await control_mgr.has_control("sess-1", "human") is True


@pytest.mark.asyncio
async def test_return_switches_back_to_agent(control_mgr):
    """Human return switches control back to agent."""
    await control_mgr.request_takeover("sess-1")
    result = await control_mgr.return_control("sess-1")
    assert result["control"]["controller"] == "agent"
    assert result["control"]["returned_at"] is not None
    assert await control_mgr.has_control("sess-1", "agent") is True


@pytest.mark.asyncio
async def test_takeover_idempotent(control_mgr):
    """Second takeover returns same state without error."""
    await control_mgr.request_takeover("sess-1", "first")
    state2 = await control_mgr.request_takeover("sess-1", "second")
    assert state2.controller == Controller.HUMAN
    # Reason should remain from first takeover
    assert state2.reason == "first"


@pytest.mark.asyncio
async def test_return_idempotent(control_mgr):
    """Second return returns same state without error."""
    await control_mgr.request_takeover("sess-1")
    await control_mgr.return_control("sess-1")
    result = await control_mgr.return_control("sess-1")
    assert result["control"]["controller"] == "agent"


# -- Gating tests ------------------------------------------------------------

@pytest.mark.asyncio
async def test_check_and_gate_passes_when_agent_has_control(control_mgr):
    """No error when agent has control."""
    # Should not raise
    await control_mgr.check_and_gate("sess-1")


@pytest.mark.asyncio
async def test_check_and_gate_raises_when_human_has_control(control_mgr):
    """ControlGatedError raised when human has control."""
    await control_mgr.request_takeover("sess-1", "editing form")
    with pytest.raises(ControlGatedError) as exc_info:
        await control_mgr.check_and_gate("sess-1")
    assert exc_info.value.session_id == "sess-1"
    assert "editing form" in str(exc_info.value)


# -- State snapshot on handoff -----------------------------------------------

@pytest.mark.asyncio
async def test_return_includes_snapshot(control_mgr, state_mgr):
    """Return control includes full state snapshot."""
    # Set some state
    await state_mgr.set("sess-2", "counter", 42)
    await state_mgr.set("sess-2", "theme", "dark")

    await control_mgr.request_takeover("sess-2")
    result = await control_mgr.return_control("sess-2")

    assert "snapshot" in result
    assert result["snapshot"]["state"].get("counter") == 42
    assert result["snapshot"]["state"].get("theme") == "dark"


# -- WebSocket broadcast (mocked) --------------------------------------------

@pytest.mark.asyncio
async def test_takeover_broadcasts_event():
    """Takeover broadcasts HUMAN_INTERLUDE_START."""
    mock_ws = AsyncMock()
    mgr = ControlManager(state_manager=None, ws_manager=mock_ws)

    await mgr.request_takeover("sess-3", "testing")

    # Verify broadcast was called
    mock_ws.broadcast.assert_called_once()
    call_args = mock_ws.broadcast.call_args[0][0]
    assert call_args.data["event"] == "takeover"
    assert call_args.data["session_id"] == "sess-3"


@pytest.mark.asyncio
async def test_return_broadcasts_event_with_snapshot():
    """Return broadcasts HUMAN_INTERLUDE_END with snapshot."""
    mock_ws = AsyncMock()
    mgr = ControlManager(state_manager=None, ws_manager=mock_ws)

    await mgr.request_takeover("sess-3")
    await mgr.return_control("sess-3")

    # Last broadcast should be return event
    call_args = mock_ws.broadcast.call_args_list[-1][0][0]
    assert call_args.data["event"] == "return"
    assert "snapshot" in call_args.data


# -- UIActionRegistry gating integration -------------------------------------

@pytest.mark.asyncio
async def test_ui_action_blocked_during_takeover():
    """UI action execute_action raises ControlGatedError during takeover."""
    from src.core.ui_action_registry import UIActionRegistry

    mock_component_registry = AsyncMock()
    mock_state_manager = AsyncMock()
    mock_ws = AsyncMock()

    registry = UIActionRegistry(
        component_registry=mock_component_registry,
        state_manager=mock_state_manager,
        websocket_manager=mock_ws,
        enable_validation=False,
    )

    # Set up control manager with human control
    mock_control = AsyncMock()
    mock_control.has_control.return_value = True
    mock_control.check_and_gate.side_effect = ControlGatedError(
        session_id="sess-1"
    )
    registry.set_control_manager(mock_control)

    # Register a dummy action
    async def dummy_handler(params):
        return {"ok": True}

    registry.actions["dummy_action"] = MagicMock(
        name="dummy_action",
        handler=dummy_handler,
    )

    # Should raise ControlGatedError
    with pytest.raises(ControlGatedError):
        await registry.execute_action("dummy_action", {}, session_id="sess-1")
