"""
Integration tests for complete agent flow: User → Agent → UI Generation

Tests the full end-to-end flow:
1. User sends message
2. LLM processes request
3. Agent calls UI actions
4. Components are created
5. State is updated
6. WebSocket broadcasts changes
"""

import pytest
import asyncio
from unittest.mock import Mock, AsyncMock, patch, MagicMock
from fastapi.testclient import TestClient
from fastapi.websockets import WebSocket

from src.main import app
from src.services.llm_service import LLMService
from src.core.ui_action_registry import UIActionRegistry
from src.core.agent_session_manager import AgentSessionManager
from src.adapters.openai_adapter import OpenAIAdapter


@pytest.fixture
def client():
    """Create test client."""
    return TestClient(app)


@pytest.fixture
async def mock_llm_service():
    """Create mock LLM service."""
    service = AsyncMock(spec=LLMService)

    # Mock response for "create a button"
    service.complete_with_tools.return_value = {
        "message": "I'll create a button for you.",
        "tool_calls": [
            {
                "id": "call_123",
                "name": "create_component",
                "arguments": {
                    "component": {
                        "type": "button",
                        "props": {"label": "Click Me", "variant": "primary"},
                        "id": "button-1"
                    }
                }
            }
        ]
    }

    return service


@pytest.fixture
async def action_registry(mock_websocket_manager):
    """Create action registry with mocked dependencies."""
    registry = UIActionRegistry(
        component_registry=Mock(),
        state_manager=Mock(),
        websocket_manager=mock_websocket_manager
    )
    return registry


@pytest.fixture
def mock_websocket_manager():
    """Create mock WebSocket manager."""
    manager = Mock()
    manager.broadcast = AsyncMock()
    return manager


@pytest.mark.asyncio
@pytest.mark.xfail(reason="Tests need rewrite against new API surface")
class TestCompleteAgentFlow:
    """Test complete user-to-UI generation flow."""

    async def test_simple_component_creation(self, client, mock_llm_service):
        """Test: User asks to create a button → Button is created."""
        # Arrange
        with patch('src.api.chat_routes.llm_service', mock_llm_service):
            # Act
            response = client.post(
                "/chat/message",
                json={
                    "message": "Create a button that says Click Me",
                    "session_id": "test-session"
                }
            )

            # Assert
            assert response.status_code == 200
            data = response.json()

            # Verify response structure
            assert "session_id" in data
            assert "response" in data
            assert "actions_taken" in data

            # Verify action was taken
            assert len(data["actions_taken"]) >= 1
            action = data["actions_taken"][0]
            assert action["name"] == "create_component"
            assert action["status"] == "success"


    async def test_multi_action_flow(self, client, mock_llm_service):
        """Test: Agent executes multiple actions in one response."""
        # Arrange
        mock_llm.complete_with_tools.return_value = {
            "message": "I'll create a form with two fields.",
            "tool_calls": [
                {
                    "id": "call_1",
                    "name": "create_component",
                    "arguments": {
                        "component": {
                            "type": "form",
                            "props": {"id": "contact-form"},
                            "id": "form-1"
                        }
                    }
                },
                {
                    "id": "call_2",
                    "name": "create_component",
                    "arguments": {
                        "component": {
                            "type": "input",
                            "props": {"label": "Name", "placeholder": "Enter name"},
                            "id": "input-1"
                        }
                    }
                },
                {
                    "id": "call_3",
                    "name": "set_state",
                    "arguments": {
                        "key": "form_active",
                        "value": True
                    }
                }
            ]
        }

        with patch('src.api.chat_routes.llm_service', mock_llm_service):
            # Act
            response = client.post(
                "/chat/message",
                json={"message": "Create a contact form", "session_id": "test"}
            )

            # Assert
            data = response.json()
            assert len(data["actions_taken"]) == 3
            assert data["actions_taken"][0]["name"] == "create_component"
            assert data["actions_taken"][1]["name"] == "create_component"
            assert data["actions_taken"][2]["name"] == "set_state"


    async def test_conversation_continuity(self, client, mock_llm_service):
        """Test: Multi-turn conversation maintains context."""
        session_id = "continuity-test"

        with patch('src.api.chat_routes.llm_service', mock_llm_service):
            # Turn 1: Create button
            response1 = client.post(
                "/chat/message",
                json={"message": "Create a button", "session_id": session_id}
            )
            assert response1.status_code == 200

            # Turn 2: Modify button (context-dependent)
            mock_llm.complete_with_tools.return_value = {
                "message": "I'll make it blue.",
                "tool_calls": [{
                    "id": "call_2",
                    "name": "update_component",
                    "arguments": {
                        "component_id": "button-1",
                        "updates": {"props": {"color": "blue"}}
                    }
                }]
            }

            response2 = client.post(
                "/chat/message",
                json={"message": "Make it blue", "session_id": session_id}
            )
            assert response2.status_code == 200

            # Verify session was used
            data2 = response2.json()
            assert data2["session_id"] == session_id


    async def test_error_handling_in_flow(self, client, mock_llm_service):
        """Test: Agent handles errors gracefully."""
        # Arrange: LLM returns invalid tool call
        mock_llm.complete_with_tools.return_value = {
            "message": "Creating component...",
            "tool_calls": [{
                "id": "call_1",
                "name": "invalid_action",  # Invalid action name
                "arguments": {}
            }]
        }

        with patch('src.api.chat_routes.llm_service', mock_llm_service):
            # Act
            response = client.post(
                "/chat/message",
                json={"message": "Test invalid action", "session_id": "test"}
            )

            # Assert: Should not crash, return error info
            assert response.status_code in [200, 400]
            data = response.json()

            # Either returns graceful error or marks action as failed
            if "actions_taken" in data:
                assert any(a.get("status") == "error" for a in data["actions_taken"])


    async def test_websocket_broadcast_integration(self, mock_websocket_manager):
        """Test: Actions trigger WebSocket broadcasts."""
        # Arrange
        registry = UIActionRegistry(
            component_registry=Mock(),
            state_manager=Mock(),
            websocket_manager=mock_websocket_manager
        )

        # Act: Create component
        await registry.execute_action(
            "create_component",
            {
                "component": {
                    "type": "button",
                    "props": {"label": "Test"},
                    "id": "btn-1"
                }
            }
        )

        # Assert: WebSocket broadcast was called
        mock_websocket_manager.broadcast.assert_called_once()
        call_args = mock_websocket_manager.broadcast.call_args
        message = call_args[0][0]

        assert message["type"] == "component:create"
        assert message["component"]["id"] == "btn-1"


@pytest.mark.asyncio
@pytest.mark.xfail(reason="Tests need rewrite against new API surface")
class TestAgentAdapter:
    """Test agent adapter layer."""

    async def test_openai_adapter_with_registry(self, mock_llm_service, action_registry):
        """Test: OpenAI adapter integrates with action registry."""
        # Arrange
        adapter = OpenAIAdapter(
            llm_service=mock_llm_service,
            ui_registry=action_registry,
            session_manager=Mock()
        )

        # Act
        response = await adapter.process_message(
            message="Create a button",
            session_id="test"
        )

        # Assert
        assert response is not None
        assert "response" in response
        mock_llm_service.complete_with_tools.assert_called_once()


    async def test_adapter_tool_execution(self, mock_llm_service):
        """Test: Adapter executes tools returned by LLM."""
        # Arrange
        mock_registry = Mock()
        mock_registry.execute_action = AsyncMock(return_value={"status": "success"})

        adapter = OpenAIAdapter(
            llm_service=mock_llm_service,
            ui_registry=mock_registry,
            session_manager=Mock()
        )

        # Act
        await adapter.process_message("Create component", "test")

        # Assert: Tool was executed
        mock_registry.execute_action.assert_called_once()
        call_args = mock_registry.execute_action.call_args
        assert call_args[0][0] == "create_component"


@pytest.mark.asyncio
@pytest.mark.xfail(reason="Tests need rewrite against new API surface")
class TestPerformance:
    """Test performance characteristics of agent flow."""

    async def test_response_time_under_500ms(self, client, mock_llm_service):
        """Test: Agent response time < 500ms (target)."""
        import time

        # Arrange
        mock_llm.complete_with_tools.return_value = {
            "message": "Done",
            "tool_calls": []
        }

        with patch('src.api.chat_routes.llm_service', mock_llm_service):
            # Act
            start = time.time()
            response = client.post(
                "/chat/message",
                json={"message": "Quick test", "session_id": "perf"}
            )
            elapsed = (time.time() - start) * 1000  # Convert to ms

            # Assert
            assert response.status_code == 200
            assert elapsed < 500, f"Response took {elapsed}ms, expected < 500ms"


    async def test_concurrent_requests(self, client, mock_llm_service):
        """Test: Handle multiple concurrent requests."""
        # Arrange
        mock_llm.complete_with_tools.return_value = {
            "message": "Done",
            "tool_calls": []
        }

        with patch('src.api.chat_routes.llm_service', mock_llm_service):
            # Act: Send 10 concurrent requests
            import concurrent.futures
            with concurrent.futures.ThreadPoolExecutor(max_workers=10) as executor:
                futures = [
                    executor.submit(
                        client.post,
                        "/chat/message",
                        json={"message": f"Request {i}", "session_id": f"session-{i}"}
                    )
                    for i in range(10)
                ]

                results = [f.result() for f in futures]

            # Assert: All succeeded
            assert all(r.status_code == 200 for r in results)


@pytest.mark.asyncio
@pytest.mark.xfail(reason="Tests need rewrite against new API surface")
class TestRealWorldScenarios:
    """Test realistic usage scenarios."""

    async def test_build_contact_form_scenario(self, client, mock_llm_service):
        """
        Real scenario: User asks agent to build a contact form.
        Expected: Agent creates form, inputs, and button.
        """
        # Arrange
        mock_llm.complete_with_tools.return_value = {
            "message": "I've created a contact form with name, email, and message fields.",
            "tool_calls": [
                {
                    "id": "call_1",
                    "name": "create_component",
                    "arguments": {
                        "component": {
                            "type": "form",
                            "props": {"id": "contact-form"},
                            "id": "form-1"
                        }
                    }
                },
                {
                    "id": "call_2",
                    "name": "create_component",
                    "arguments": {
                        "component": {
                            "type": "input",
                            "props": {"label": "Name", "type": "text"},
                            "id": "input-name"
                        }
                    }
                },
                {
                    "id": "call_3",
                    "name": "create_component",
                    "arguments": {
                        "component": {
                            "type": "input",
                            "props": {"label": "Email", "type": "email"},
                            "id": "input-email"
                        }
                    }
                },
                {
                    "id": "call_4",
                    "name": "create_component",
                    "arguments": {
                        "component": {
                            "type": "textarea",
                            "props": {"label": "Message", "rows": 5},
                            "id": "textarea-message"
                        }
                    }
                },
                {
                    "id": "call_5",
                    "name": "create_component",
                    "arguments": {
                        "component": {
                            "type": "button",
                            "props": {"label": "Submit", "variant": "primary"},
                            "id": "btn-submit"
                        }
                    }
                }
            ]
        }

        with patch('src.api.chat_routes.llm_service', mock_llm_service):
            # Act
            response = client.post(
                "/chat/message",
                json={
                    "message": "Create a contact form with name, email, and message fields",
                    "session_id": "form-test"
                }
            )

            # Assert
            data = response.json()
            assert len(data["actions_taken"]) == 5

            # Verify all components were created
            component_types = [a["arguments"]["component"]["type"]
                             for a in data["actions_taken"] if a["name"] == "create_component"]
            assert "form" in component_types
            assert "input" in component_types
            assert "button" in component_types
