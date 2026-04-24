"""
UI Action Registry - Exposes backend operations as agent tools

This module provides a registry system for UI actions that can be executed
by AI agents. Actions are exposed as tools/functions to LLMs.
"""

from typing import Any, Callable, Dict, List, Optional
from pydantic import BaseModel
from src.components.validator import component_validator, ValidationResult


class UIAction(BaseModel):
    """Represents a UI action that can be executed"""

    name: str
    description: str
    schema: Dict[str, Any]  # JSON Schema for parameters
    handler: Optional[Callable] = None  # Handler function (not serialized)

    class Config:
        arbitrary_types_allowed = True


class UIActionRegistry:
    """
    Registry for UI actions that can be executed by agents

    Provides default actions for component and state management,
    and allows registration of custom actions.
    """

    def __init__(
        self,
        component_registry=None,
        state_manager=None,
        websocket_manager=None,
        enable_validation: bool = True,
    ):
        """
        Initialize UI Action Registry

        Args:
            component_registry: Component registry for managing components
            state_manager: State manager for application state
            websocket_manager: WebSocket manager for real-time updates
            enable_validation: Enable component validation for security/accessibility
        """
        self.component_registry = component_registry
        self.state_manager = state_manager
        self.websocket_manager = websocket_manager
        self.enable_validation = enable_validation
        self.actions: Dict[str, UIAction] = {}
        self.control_manager = None  # Set via set_control_manager()

        # Register default actions
        self._register_default_actions()

    def _register_default_actions(self):
        """Register default UI actions"""

        # Create Component
        self.register(
            UIAction(
                name="create_component",
                description="Create a new UI component dynamically",
                schema={
                    "type": "object",
                    "properties": {
                        "type": {
                            "type": "string",
                            "description": "Component type (button, input, form, etc.)",
                        },
                        "props": {
                            "type": "object",
                            "description": "Component properties and attributes",
                        },
                        "parent_id": {
                            "type": "string",
                            "description": "Optional parent component ID",
                        },
                    },
                    "required": ["type", "props"],
                },
                handler=self._handle_create_component,
            )
        )

        # Update Component
        self.register(
            UIAction(
                name="update_component",
                description="Update an existing UI component",
                schema={
                    "type": "object",
                    "properties": {
                        "component_id": {
                            "type": "string",
                            "description": "ID of component to update",
                        },
                        "props": {
                            "type": "object",
                            "description": "Updated component properties",
                        },
                    },
                    "required": ["component_id", "props"],
                },
                handler=self._handle_update_component,
            )
        )

        # Delete Component
        self.register(
            UIAction(
                name="delete_component",
                description="Delete a UI component",
                schema={
                    "type": "object",
                    "properties": {
                        "component_id": {
                            "type": "string",
                            "description": "ID of component to delete",
                        }
                    },
                    "required": ["component_id"],
                },
                handler=self._handle_delete_component,
            )
        )

        # Set State
        self.register(
            UIAction(
                name="set_state",
                description="Set application state value",
                schema={
                    "type": "object",
                    "properties": {
                        "key": {
                            "type": "string",
                            "description": "State key",
                        },
                        "value": {
                            "description": "State value (any JSON-serializable type)",
                        },
                    },
                    "required": ["key", "value"],
                },
                handler=self._handle_set_state,
            )
        )

        # Get State
        self.register(
            UIAction(
                name="get_state",
                description="Get application state value",
                schema={
                    "type": "object",
                    "properties": {
                        "key": {
                            "type": "string",
                            "description": "State key to retrieve",
                        }
                    },
                    "required": ["key"],
                },
                handler=self._handle_get_state,
            )
        )

        # Show Notification
        self.register(
            UIAction(
                name="show_notification",
                description="Display a notification to the user",
                schema={
                    "type": "object",
                    "properties": {
                        "message": {
                            "type": "string",
                            "description": "Notification message",
                        },
                        "type": {
                            "type": "string",
                            "enum": ["info", "success", "warning", "error"],
                            "description": "Notification type",
                        },
                        "duration": {
                            "type": "integer",
                            "description": "Duration in milliseconds (0 = persistent)",
                        },
                    },
                    "required": ["message"],
                },
                handler=self._handle_show_notification,
            )
        )

    def register(self, action: UIAction):
        """Register a UI action"""
        self.actions[action.name] = action

    def get_action(self, name: str) -> Optional[UIAction]:
        """Get an action by name"""
        return self.actions.get(name)

    def get_openai_tools(self) -> List[Dict[str, Any]]:
        """
        Get actions formatted as OpenAI function calling tools

        Returns:
            List of tool definitions for OpenAI API
        """
        tools = []
        for action in self.actions.values():
            tools.append(
                {
                    "type": "function",
                    "function": {
                        "name": action.name,
                        "description": action.description,
                        "parameters": action.schema,
                    },
                }
            )
        return tools

    async def execute_action(
        self, name: str, parameters: Dict[str, Any], session_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Execute a UI action

        Args:
            name: Action name
            parameters: Action parameters
            session_id: Session ID for control gating check

        Returns:
            Action result

        Raises:
            ValueError: If action not found or execution fails
        """
        # Control gating: block AI actions when human has control
        if session_id and self.control_manager:
            await self.control_manager.check_and_gate(session_id)

        action = self.get_action(name)
        if not action:
            raise ValueError(f"Action not found: {name}")

        if not action.handler:
            raise ValueError(f"Action handler not registered: {name}")

        # Execute handler
        result = await action.handler(parameters)
        return result

    def set_control_manager(self, control_manager) -> None:
        """Set the control manager for human interlude gating."""
        self.control_manager = control_manager

    # Default Action Handlers

    async def _handle_create_component(
        self, params: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Handler for create_component action"""
        component_type = params.get("type")
        props = params.get("props", {})
        parent_id = params.get("parent_id")

        # Validate component if validation is enabled
        if self.enable_validation:
            validation_result = component_validator.validate_component(
                component_type, props, strict=False
            )

            if not validation_result.is_valid:
                return {
                    "success": False,
                    "error": "Component validation failed",
                    "details": {
                        "errors": validation_result.errors,
                        "warnings": validation_result.warnings,
                        "severity": validation_result.severity,
                    },
                }

            # Sanitize props if there were warnings
            if validation_result.warnings:
                props = component_validator.sanitize_component(component_type, props)

        # Create component
        if self.component_registry:
            component = await self.component_registry.register(
                component_type=component_type,
                props=props,
                parent_id=parent_id,
            )

            # Broadcast to WebSocket clients
            if self.websocket_manager:
                await self.websocket_manager.broadcast(
                    {
                        "type": "component:create",
                        "component": component,
                    }
                )

            return {
                "success": True,
                "component": component,
                "validation": {
                    "warnings": validation_result.warnings if self.enable_validation else []
                },
            }

        return {"success": False, "error": "Component registry not available"}

    async def _handle_update_component(
        self, params: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Handler for update_component action"""
        component_id = params.get("component_id")
        props = params.get("props", {})

        if self.component_registry:
            # Get existing component
            existing = await self.component_registry.get(component_id)
            if not existing:
                return {"success": False, "error": f"Component not found: {component_id}"}

            # Validate if enabled
            if self.enable_validation:
                validation_result = component_validator.validate_component(
                    existing.get("type", "unknown"), props, strict=False
                )

                if not validation_result.is_valid:
                    return {
                        "success": False,
                        "error": "Component validation failed",
                        "details": validation_result.errors,
                    }

                if validation_result.warnings:
                    props = component_validator.sanitize_component(
                        existing.get("type", "unknown"), props
                    )

            # Update component
            updated = await self.component_registry.update(component_id, props)

            # Broadcast update
            if self.websocket_manager:
                await self.websocket_manager.broadcast(
                    {
                        "type": "component:update",
                        "component": updated,
                    }
                )

            return {"success": True, "component": updated}

        return {"success": False, "error": "Component registry not available"}

    async def _handle_delete_component(
        self, params: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Handler for delete_component action"""
        component_id = params.get("component_id")

        if self.component_registry:
            success = await self.component_registry.delete(component_id)

            if success and self.websocket_manager:
                await self.websocket_manager.broadcast(
                    {
                        "type": "component:delete",
                        "component_id": component_id,
                    }
                )

            return {"success": success}

        return {"success": False, "error": "Component registry not available"}

    async def _handle_set_state(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Handler for set_state action"""
        key = params.get("key")
        value = params.get("value")

        if self.state_manager:
            await self.state_manager.set_state(key, value)

            # Broadcast state change
            if self.websocket_manager:
                await self.websocket_manager.broadcast(
                    {
                        "type": "state:set",
                        "key": key,
                        "value": value,
                    }
                )

            return {"success": True, "key": key, "value": value}

        return {"success": False, "error": "State manager not available"}

    async def _handle_get_state(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Handler for get_state action"""
        key = params.get("key")

        if self.state_manager:
            value = await self.state_manager.get_state(key)
            return {"success": True, "key": key, "value": value}

        return {"success": False, "error": "State manager not available"}

    async def _handle_show_notification(
        self, params: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Handler for show_notification action"""
        message = params.get("message")
        notification_type = params.get("type", "info")
        duration = params.get("duration", 5000)

        # Broadcast notification
        if self.websocket_manager:
            await self.websocket_manager.broadcast(
                {
                    "type": "notification",
                    "message": message,
                    "notification_type": notification_type,
                    "duration": duration,
                }
            )

        return {
            "success": True,
            "message": message,
            "type": notification_type,
        }
