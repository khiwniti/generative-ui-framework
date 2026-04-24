"""
Property-based tests for the StateManager.

Tests:
- Session isolation: two sessions never share state
- Multi-agent writes: last-write-wins with correct ordering
- Component state binding: scoped keys work correctly
- Transaction logging: all mutations are recorded
"""

import pytest
from hypothesis import given, settings, strategies as st
from hypothesis import HealthCheck

from src.core.state_manager import StateManager, StateTransaction


@pytest.fixture
def state_mgr():
    """StateManager in in-memory mode (no Redis)."""
    return StateManager(redis_url="", namespace="genui")


# -- Session isolation -------------------------------------------------------

@given(
    session_a=st.text(min_size=1, max_size=20),
    session_b=st.text(min_size=1, max_size=20),
    key=st.text(min_size=1, max_size=20),
    value_a=st.text(min_size=1, max_size=50),
    value_b=st.text(min_size=1, max_size=50),
)
@settings(max_examples=100, suppress_health_check=[HealthCheck.function_scoped_fixture])
@pytest.mark.asyncio
async def test_session_isolation_no_cross_contamination(
    state_mgr, session_a, session_b, key, value_a, value_b
):
    """Writing to session A never affects session B."""
    if session_a == session_b:
        return  # Same session -- test is vacuously true

    await state_mgr.set(session_a, key, value_a)
    await state_mgr.set(session_b, key, value_b)

    result_a = await state_mgr.get(session_a, key)
    result_b = await state_mgr.get(session_b, key)

    assert result_a == value_a, f"Session A got wrong value: {result_a}"
    assert result_b == value_b, f"Session B got wrong value: {result_b}"


# -- Multi-agent state -------------------------------------------------------

@given(
    session_id=st.text(min_size=1, max_size=20),
    agent_a=st.text(min_size=1, max_size=10),
    agent_b=st.text(min_size=1, max_size=10),
    key=st.text(min_size=1, max_size=20),
    value_a=st.integers(min_value=0, max_value=1000),
    value_b=st.integers(min_value=0, max_value=1000),
)
@settings(max_examples=100, suppress_health_check=[HealthCheck.function_scoped_fixture])
@pytest.mark.asyncio
async def test_agent_scoped_state_isolation(
    state_mgr, session_id, agent_a, agent_b, key, value_a, value_b
):
    """Two agents writing the same key in the same session get isolated state."""
    if agent_a == agent_b:
        return

    await state_mgr.set(session_id, key, value_a, agent_id=agent_a)
    await state_mgr.set(session_id, key, value_b, agent_id=agent_b)

    result_a = await state_mgr.get(session_id, key, agent_id=agent_a)
    result_b = await state_mgr.get(session_id, key, agent_id=agent_b)

    assert result_a == value_a
    assert result_b == value_b


@given(
    session_id=st.text(min_size=1, max_size=20),
    agent_id=st.text(min_size=1, max_size=10),
    key=st.text(min_size=1, max_size=20),
    values=st.lists(st.integers(min_value=0, max_value=999), min_size=1, max_size=10),
)
@settings(max_examples=50, suppress_health_check=[HealthCheck.function_scoped_fixture])
@pytest.mark.asyncio
async def test_last_write_wins_for_same_agent(
    state_mgr, session_id, agent_id, key, values
):
    """Multiple writes by the same agent: last value wins."""
    for v in values:
        await state_mgr.set(session_id, key, v, agent_id=agent_id)

    result = await state_mgr.get(session_id, key, agent_id=agent_id)
    assert result == values[-1]


# -- Component state binding -------------------------------------------------

@given(
    session_id=st.text(min_size=1, max_size=20),
    comp_id=st.text(min_size=1, max_size=20),
    key=st.text(min_size=1, max_size=20),
    value=st.text(min_size=1, max_size=50),
)
@settings(max_examples=50, suppress_health_check=[HealthCheck.function_scoped_fixture])
@pytest.mark.asyncio
async def test_component_scoped_state(
    state_mgr, session_id, comp_id, key, value
):
    """Component-scoped state is accessible by component ID."""
    await state_mgr.set(session_id, key, value, component_id=comp_id)
    result = await state_mgr.get(session_id, key, component_id=comp_id)
    assert result == value


# -- Transaction logging -----------------------------------------------------

@given(
    session_id=st.text(min_size=1, max_size=20),
    operations=st.lists(
        st.tuples(
            st.sampled_from(["set", "delete"]),
            st.text(min_size=1, max_size=20),
        ),
        min_size=1,
        max_size=20,
    ),
)
@settings(max_examples=50, suppress_health_check=[HealthCheck.function_scoped_fixture])
@pytest.mark.asyncio
async def test_all_mutations_logged(state_mgr, session_id, operations):
    """Every set/delete operation appears in the transaction log."""
    log_before = len(state_mgr.transaction_log)

    for op, key in operations:
        if op == "set":
            await state_mgr.set(session_id, key, f"val_{key}")
        elif op == "delete":
            await state_mgr.delete(session_id, key)

    log_after = len(state_mgr.transaction_log)
    mutations = [o for o in operations if o[0] in ("set", "delete")]

    assert log_after - log_before >= len(mutations)


# -- Snapshot consistency ----------------------------------------------------

@given(
    session_id=st.text(min_size=1, max_size=20),
    state_items=st.dictionaries(
        keys=st.text(min_size=1, max_size=20),
        values=st.text(min_size=1, max_size=50),
        min_size=0,
        max_size=10,
    ),
)
@settings(max_examples=50, suppress_health_check=[HealthCheck.function_scoped_fixture])
@pytest.mark.asyncio
async def test_snapshot_contains_all_state(state_mgr, session_id, state_items):
    """Snapshot includes all key-value pairs set for the session."""
    for key, value in state_items.items():
        await state_mgr.set(session_id, key, value)

    snap = await state_mgr.snapshot(session_id)
    assert snap["session_id"] == session_id
    assert "state" in snap
    assert "timestamp" in snap

    for key, expected in state_items.items():
        assert snap["state"].get(key) == expected


# -- Delete clears value -----------------------------------------------------

@given(
    session_id=st.text(min_size=1, max_size=20),
    key=st.text(min_size=1, max_size=20),
    value=st.text(min_size=1, max_size=50),
)
@settings(max_examples=50, suppress_health_check=[HealthCheck.function_scoped_fixture])
@pytest.mark.asyncio
async def test_delete_returns_default(state_mgr, session_id, key, value):
    """After delete, get returns the default value."""
    await state_mgr.set(session_id, key, value)
    assert await state_mgr.get(session_id, key) == value

    await state_mgr.delete(session_id, key)
    result = await state_mgr.get(session_id, key, default="MISSING")
    assert result == "MISSING"
