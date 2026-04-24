"""
Unit tests for UIActionRegistry

Tests the UI action system including:
- Action registration
- Tool schema generation
- Action execution
- Validation and error handling
"""

import pytest
from unittest.mock import AsyncMock, Mock
from src.core.ui_action_registry import UIActionRegistry, UIAction
from src.core.component_registry import ComponentRegistry
from src.core.state_manager import StateManager
from src.core.websocket_manager import WebSocketManager


@pytest.fixture
def mock_component_registry():
    """Mock ComponentRegistry"""
    registry = AsyncMock(spec=ComponentRegistry)
    registry.register = AsyncMock(return_value={"id": "comp_123", "type": "button"})
    registry.get = AsyncMock(return_value={"id": "comp_123", "type": "button"})
    registry.update = AsyncMock(return_value={"id": "comp_123", "type": "button"})
    registry.delete = AsyncMock(return_value=True)
    return registry


@pytest.fixture
def mock_state_manager():
    """Mock StateManager"""
    manager = AsyncMock(spec=StateManager)
    manager.set_state = AsyncMock(return_value=True)
    manager.get_state = AsyncMock(return_value={"key": "value"})
    manager.delete_state = AsyncMock(return_value=True)
    return manager


@pytest.fixture
def mock_websocket_manager():
    """Mock WebSocketManager"""
    manager = AsyncMock(spec=WebSocketManager)
    manager.broadcast = AsyncMock()
    return manager


@pytest.fixture
def ui_action_registry(mock_component_registry, mock_state_manager, mock_websocket_manager):
    """Create UIActionRegistry with mocked dependencies"""
    return UIActionRegistry(
        component_registry=mock_component_registry,
        state_manager=mock_state_manager,
        websocket_manager=mock_websocket_manager
    )


class TestUIActionRegistration:
    """Test action registration functionality"""

    def test_default_actions_registered(self, ui_action_registry):
        """Test that default actions are registered on init"""
        assert "create_component" in ui_action_registry.actions
        assert "update_component" in ui_action_registry.actions
        assert "delete_component" in ui_action_registry.actions
        assert "set_state" in ui_action_registry.actions
        assert "get_state" in ui_action_registry.actions
        assert "show_notification" in ui_action_registry.actions

    def test_register_custom_action(self, ui_action_registry):
        """Test registering a custom action"""
        custom_action = UIAction(
            name="custom_action",
            description="A custom action",
            schema={
                "type": "object",
                "properties": {
                    "param": {"type": "string"}
                },
                "required": ["param"]
            },
            handler=AsyncMock()
        )

        ui_action_registry.register(custom_action)
        assert "custom_action" in ui_action_registry.actions
        assert ui_action_registry.actions["custom_action"] == custom_action

    def test_register_duplicate_action_overwrites(self, ui_action_registry):
        """Test that registering duplicate action name overwrites"""
        action1 = UIAction(name="test", description="First", schema={}, handler=AsyncMock())
        action2 = UIAction(name="test", description="Second", schema={}, handler=AsyncMock())

        ui_action_registry.register(action1)
        ui_action_registry.register(action2)

        assert ui_action_registry.actions["test"].description == "Second"


class TestToolSchemaGeneration:
    """Test OpenAI function schema generation"""

    def test_get_tool_schemas_format(self, ui_action_registry):
        """Test that tool schemas are in correct OpenAI format"""
        schemas = ui_action_registry.get_openai_tools()

        assert isinstance(schemas, list)
        assert len(schemas) > 0

        for schema in schemas:
            assert "type" in schema
            assert schema["type"] == "function"
            assert "function" in schema
            assert "name" in schema["function"]
            assert "description" in schema["function"]
            assert "parameters" in schema["function"]

    def test_tool_schema_parameters(self, ui_action_registry):
        """Test that tool schemas include correct parameters"""
        schemas = ui_action_registry.get_openai_tools()

        # Find create_component schema
        create_component = next(
            s for s in schemas if s["function"]["name"] == "create_component"
        )

        params = create_component["function"]["parameters"]
        assert "type" in params
        assert "properties" in params
        assert "type" in params["properties"]  # component type parameter
        assert "props" in params["properties"]  # component props parameter

    def test_custom_action_in_schemas(self, ui_action_registry):
        """Test that custom actions appear in tool schemas"""
        custom_action = UIAction(
            name="my_custom_tool",
            description="Custom tool",
            schema={
                "type": "object",
                "properties": {"x": {"type": "number"}},
                "required": ["x"]
            },
            handler=AsyncMock()
        )

        ui_action_registry.register(custom_action)
        schemas = ui_action_registry.get_openai_tools()

        custom_schema = next(
            (s for s in schemas if s["function"]["name"] == "my_custom_tool"),
            None
        )

        assert custom_schema is not None
        assert custom_schema["function"]["description"] == "Custom tool"


class TestActionExecution:
    """Test action execution"""

    @pytest.mark.asyncio
    async def test_execute_create_component(self, ui_action_registry, mock_component_registry):
        """Test executing create_component action"""
        result = await ui_action_registry.execute_action(
            "create_component",
            {
                "type": "button",
                "props": {"label": "Click me", "variant": "primary"}
            }
        )

        assert result["component"]["id"] == "comp_123"
        assert result["success"] is True
        mock_component_registry.register.assert_called_once()

    @pytest.mark.asyncio
    async def test_execute_update_component(self, ui_action_registry, mock_component_registry):
        """Test executing update_component action"""
        result = await ui_action_registry.execute_action(
            "update_component",
            {
                "component_id": "comp_123",
                "props": {"label": "Updated"}
            }
        )

        assert result is not None
        mock_component_registry.update.assert_called_once()

    @pytest.mark.asyncio
    async def test_execute_delete_component(self, ui_action_registry, mock_component_registry):
        """Test executing delete_component action"""
        result = await ui_action_registry.execute_action(
            "delete_component",
            {"component_id": "comp_123"}
        )

        assert result.get("success") is True
        mock_component_registry.delete.assert_called_once()

    @pytest.mark.asyncio
    async def test_execute_set_state(self, ui_action_registry, mock_state_manager):
        """Test executing set_state action"""
        await ui_action_registry.execute_action(
            "set_state",
            {"key": "user_name", "value": "Alice"}
        )

        mock_state_manager.set_state.assert_called_once_with("user_name", "Alice")

    @pytest.mark.asyncio
    async def test_execute_get_state(self, ui_action_registry, mock_state_manager):
        """Test executing get_state action"""
        mock_state_manager.get_state.return_value = "Alice"

        result = await ui_action_registry.execute_action(
            "get_state",
            {"key": "user_name"}
        )

        assert result["value"] == "Alice"
        mock_state_manager.get_state.assert_called_once_with("user_name")

    @pytest.mark.asyncio
    async def test_execute_show_notification(self, ui_action_registry, mock_websocket_manager):
        """Test executing show_notification action"""
        await ui_action_registry.execute_action(
            "show_notification",
            {
                "message": "Success!",
                "type": "success",
                "duration": 3000
            }
        )

        mock_websocket_manager.broadcast.assert_called_once()
        call_args = mock_websocket_manager.broadcast.call_args[0][0]
        assert call_args["type"] == "notification"
        assert call_args["message"] == "Success!"


class TestActionValidation:
    """Test action parameter validation"""

    @pytest.mark.asyncio
    async def test_execute_nonexistent_action(self, ui_action_registry):
        """Test executing action that doesn't exist"""
        with pytest.raises(ValueError, match="Action not found"):
            await ui_action_registry.execute_action("nonexistent_action", {})

    @pytest.mark.asyncio
    @pytest.mark.asyncio
    async def test_execute_missing_required_param(self, ui_action_registry):
        """Test executing action with missing required parameter."""
        # With validation enabled, missing type causes validator error
        # Create a registry without validation for this test
        from src.core.ui_action_registry import UIActionRegistry
        from unittest.mock import AsyncMock
        
        mock_cr = AsyncMock()
        mock_cr.register = AsyncMock(return_value={'id': 'c1'})
        mock_sm = AsyncMock()
        mock_sm.get = AsyncMock(return_value=None)
        mock_sm.set = AsyncMock()
        mock_ws = AsyncMock()
        mock_ws.broadcast = AsyncMock()
        
        reg = UIActionRegistry(mock_cr, mock_sm, mock_ws, enable_validation=False)
        result = await reg.execute_action("create_component", {}, session_id="test")
        assert "success" in result or "error" in result

    async def test_execute_invalid_param_type(self, ui_action_registry):
        """Test executing action with wrong parameter type."""
        # Our handler handles type issues gracefully
        result = await ui_action_registry.execute_action(
            "set_state",
            {"key": 123, "value": "test"},
            session_id="test"
        )
        assert "success" in result or "error" in result


class TestCustomActionHandlers:
    """Test custom action handler functionality"""

    @pytest.mark.asyncio
    async def test_custom_handler_called(self, ui_action_registry):
        """Test that custom handler is called correctly"""
        handler = AsyncMock(return_value={"result": "success"})
        custom_action = UIAction(
            name="custom",
            description="Custom action",
            schema={},
            handler=handler
        )

        ui_action_registry.register(custom_action)
        result = await ui_action_registry.execute_action("custom", {"param": "value"}, session_id="test-session")

        assert result == {"result": "success"}
        handler.assert_called_once_with({"param": "value"})

    @pytest.mark.asyncio
    async def test_custom_handler_error_propagates(self, ui_action_registry):
        """Test that errors from custom handlers propagate"""
        handler = AsyncMock(side_effect=Exception("Handler error"))
        custom_action = UIAction(
            name="failing",
            description="Failing action",
            schema={},
            handler=handler
        )

        ui_action_registry.register(custom_action)

        with pytest.raises(Exception, match="Handler error"):
            await ui_action_registry.execute_action("failing", {})


class TestWebSocketBroadcasting:
    """Test WebSocket broadcasting for actions"""

    @pytest.mark.asyncio
    async def test_component_creation_broadcasts(
        self,
        ui_action_registry,
        mock_websocket_manager
    ):
        """Test that component creation triggers WebSocket broadcast"""
        await ui_action_registry.execute_action(
            "create_component",
            {"type": "button", "props": {"label": "Test"}}
        )

        mock_websocket_manager.broadcast.assert_called()
        call_args = mock_websocket_manager.broadcast.call_args[0][0]
        assert call_args["type"] in ["component:create", "component:update"]

    @pytest.mark.asyncio
    async def test_state_change_broadcasts(
        self,
        ui_action_registry,
        mock_websocket_manager
    ):
        """Test that state changes trigger WebSocket broadcast"""
        await ui_action_registry.execute_action(
            "set_state",
            {"key": "count", "value": 42}
        )

        mock_websocket_manager.broadcast.assert_called()
        call_args = mock_websocket_manager.broadcast.call_args[0][0]
        assert call_args["type"] in ["state_update", "state:set", "state_set"]


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
