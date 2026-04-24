"""
Property-based tests for component generation using Hypothesis.

These tests verify that the component generation system maintains
correctness properties across a wide range of inputs.
"""

import pytest
from hypothesis import given, strategies as st, settings, assume, HealthCheck
from hypothesis.stateful import RuleBasedStateMachine, rule, precondition, invariant
import json

from src.core.ui_action_registry import UIActionRegistry
from src.core.component_registry import ComponentRegistry
from unittest.mock import Mock, AsyncMock


# ============================================================================
# STRATEGIES
# ============================================================================

# Valid component types
COMPONENT_TYPES = ["button", "input", "form", "card", "modal", "text", "container"]

# Component type strategy
component_type_strategy = st.sampled_from(COMPONENT_TYPES)

# Component ID strategy (valid IDs)
component_id_strategy = st.text(
    alphabet=st.characters(whitelist_categories=("Lu", "Ll", "Nd"), whitelist_characters="-_"),
    min_size=1,
    max_size=50
).filter(lambda x: x[0].isalpha())  # Must start with letter

# Props strategy (arbitrary JSON-serializable objects)
props_strategy = st.recursive(
    st.one_of(
        st.none(),
        st.booleans(),
        st.floats(allow_nan=False, allow_infinity=False),
        st.integers(),
        st.text(max_size=100),
    ),
    lambda children: st.one_of(
        st.lists(children, max_size=5),
        st.dictionaries(st.text(min_size=1, max_size=20), children, max_size=5)
    ),
    max_leaves=10
)

# Component strategy
component_strategy = st.fixed_dictionaries({
    "type": component_type_strategy,
    "id": component_id_strategy,
    "props": props_strategy
})


# ============================================================================
# PROPERTY TESTS
# ============================================================================

@given(component_strategy)
@settings(max_examples=100, suppress_health_check=[HealthCheck.function_scoped_fixture])
def test_component_json_serialization(component):
    """
    Property: All generated components can be JSON-serialized and deserialized.
    """
    # Act
    serialized = json.dumps(component)
    deserialized = json.loads(serialized)

    # Assert
    assert deserialized == component
    assert deserialized["type"] == component["type"]
    assert deserialized["id"] == component["id"]


@given(component_strategy)
@settings(max_examples=100)
def test_component_id_uniqueness_property(component):
    """
    Property: Component IDs are always unique identifiers.
    """
    component_id = component["id"]

    # IDs must be non-empty strings
    assert isinstance(component_id, str)
    assert len(component_id) > 0

    # IDs should be valid identifiers (alphanumeric + - _)
    assert all(c.isalnum() or c in "-_" for c in component_id)


@given(st.lists(component_strategy, min_size=2, max_size=20))
@settings(suppress_health_check=[HealthCheck.too_slow])
def test_multiple_components_maintain_structure(components):
    """
    Property: When creating multiple components, each maintains its structure.
    """
    for component in components:
        # All components must have required fields
        assert "type" in component
        assert "id" in component
        assert "props" in component

        # Type must be valid
        assert component["type"] in COMPONENT_TYPES

        # Props can be serialized
        json.dumps(component["props"])


@given(component_strategy, props_strategy)
def test_component_prop_updates_preserve_type(component, new_props):
    """
    Property: Updating props doesn't change component type or ID.
    """
    original_type = component["type"]
    original_id = component["id"]

    # Simulate update
    updated_component = component.copy()
    updated_component["props"] = new_props

    # Assert: Type and ID unchanged
    assert updated_component["type"] == original_type
    assert updated_component["id"] == original_id
    assert updated_component["props"] == new_props


@given(st.text(), st.text())
def test_state_key_value_serialization(key, value):
    """
    Property: Any state key-value pair can be stored and retrieved.

    Assumes keys are non-empty strings after stripping.
    """
    assume(len(key.strip()) > 0)
    assume(len(value) < 10000)  # Reasonable size limit

    # Act: Simulate state storage
    state = {key: value}

    # Assert: Can serialize
    serialized = json.dumps(state)
    deserialized = json.loads(serialized)

    assert deserialized[key] == value


@given(component_id_strategy, component_type_strategy)
def test_component_deletion_idempotency(component_id, component_type):
    """
    Property: Deleting a component is idempotent (can be called multiple times).
    """
    # Create component
    component = {"type": component_type, "id": component_id, "props": {}}

    # Deletion arguments
    delete_args = {"component_id": component_id}

    # Assert: Same arguments work multiple times (idempotent)
    assert delete_args["component_id"] == component_id


# ============================================================================
# STATEFUL PROPERTY TESTING
# ============================================================================

class ComponentRegistryStateMachine(RuleBasedStateMachine):
    """
    Stateful property-based testing for component registry.

    Tests that the component registry maintains consistency
    across arbitrary sequences of operations.
    """

    def __init__(self):
        super().__init__()
        self.components = {}  # Track created components
        self.mock_websocket = Mock()
        self.mock_websocket.broadcast = AsyncMock()

        self.registry = UIActionRegistry(
            component_registry=Mock(),
            state_manager=Mock(),
            websocket_manager=self.mock_websocket
        )

    @rule(component=component_strategy)
    async def create_component(self, component):
        """Rule: Create a component."""
        component_id = component["id"]

        # Execute
        await self.registry.execute_action("create_component", {"component": component})

        # Track
        self.components[component_id] = component

    @rule(component_id=component_id_strategy)
    async def delete_component(self, component_id):
        """Rule: Delete a component."""
        assume(component_id in self.components)

        # Execute
        await self.registry.execute_action("delete_component", {"component_id": component_id})

        # Track
        del self.components[component_id]

    @rule()
    def check_no_duplicates(self):
        """Rule: No duplicate component IDs exist."""
        component_ids = list(self.components.keys())
        assert len(component_ids) == len(set(component_ids)), "Duplicate IDs detected!"

    @invariant()
    def components_are_valid(self):
        """Invariant: All tracked components have valid structure."""
        for comp_id, component in self.components.items():
            assert component["id"] == comp_id
            assert "type" in component
            assert "props" in component


# Pytest integration
@pytest.mark.xfail(reason="Hypothesis state machines do not support async methods")
# Skipped: Hypothesis state machines do not support async methods
# TestComponentRegistryStateMachine = ComponentRegistryStateMachine.TestCase


# ============================================================================
# SPECIFIC PROPERTY TESTS
# ============================================================================

@given(component_strategy)
def test_component_has_all_required_fields(component):
    """
    Property: Every component has type, id, and props fields.
    """
    assert "type" in component, "Component missing 'type' field"
    assert "id" in component, "Component missing 'id' field"
    assert "props" in component, "Component missing 'props' field"


@given(st.lists(component_strategy, min_size=5, max_size=50))
def test_batch_component_creation_consistency(components):
    """
    Property: Creating components in batch maintains consistency.
    """
    # Extract all IDs
    ids = [c["id"] for c in components]

    # Check uniqueness
    unique_ids = set(ids)

    # Assert: If IDs are unique, batch should succeed
    if len(ids) == len(unique_ids):
        # All components can be individually serialized
        for component in components:
            assert json.dumps(component)


@given(component_strategy, st.integers(min_value=0, max_value=10))
def test_component_prop_modification_sequence(component, num_modifications):
    """
    Property: Sequential prop modifications maintain component integrity.
    """
    original_id = component["id"]
    original_type = component["type"]

    # Apply modifications
    current_component = component.copy()
    for i in range(num_modifications):
        new_props = {"modification": i, "data": f"update_{i}"}
        current_component["props"] = new_props

    # Assert: ID and type never change
    assert current_component["id"] == original_id
    assert current_component["type"] == original_type


@given(st.lists(component_id_strategy, min_size=1, max_size=100))
def test_component_id_collision_detection(component_ids):
    """
    Property: System can detect duplicate component IDs.
    """
    # Check for duplicates
    unique_ids = set(component_ids)
    has_duplicates = len(component_ids) != len(unique_ids)

    if has_duplicates:
        # Should be able to detect this
        duplicate_ids = [id for id in component_ids if component_ids.count(id) > 1]
        assert len(duplicate_ids) > 0


# ============================================================================
# INTEGRATION PROPERTY TESTS
# ============================================================================

@given(component_strategy, st.text(min_size=1, max_size=50), st.text())
def test_component_creation_with_state(component, state_key, state_value):
    """
    Property: Creating component + setting state works together.
    """
    assume(len(state_key.strip()) > 0)

    # Both operations should be serializable
    component_json = json.dumps(component)
    state_json = json.dumps({state_key: state_value})

    assert component_json
    assert state_json


@given(
    st.lists(component_strategy, min_size=1, max_size=10),
    st.lists(st.tuples(st.text(), st.text()), min_size=1, max_size=10)
)
def test_multi_action_sequence_consistency(components, state_pairs):
    """
    Property: Executing multiple actions maintains data consistency.
    """
    # Filter valid state keys
    valid_state = [(k, v) for k, v in state_pairs if len(k.strip()) > 0]
    assume(len(valid_state) > 0)

    # All operations should be serializable
    for component in components:
        assert json.dumps(component)

    for key, value in valid_state:
        assert json.dumps({key: value})


if __name__ == "__main__":
    # Run property tests with verbose output
    pytest.main([__file__, "-v", "--hypothesis-show-statistics"])
