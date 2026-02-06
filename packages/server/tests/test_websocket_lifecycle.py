"""
Property-based tests for WebSocket connection lifecycle
Tests Property 26: Real-Time Channel Establishment
"""

import asyncio
import pytest
from hypothesis import given, strategies as st, settings
from fastapi.testclient import TestClient

from src.main import app, ws_manager
from src.models.message import Message, MessageType


@pytest.fixture(autouse=True)
def reset_ws_manager():
    """Reset WebSocket manager before each test"""
    ws_manager.active_connections.clear()
    ws_manager.session_data.clear()
    ws_manager.last_heartbeat.clear()
    yield
    ws_manager.active_connections.clear()
    ws_manager.session_data.clear()
    ws_manager.last_heartbeat.clear()


class TestWebSocketConnectionLifecycle:
    """Property 26: Real-Time Channel Establishment"""

    def test_connection_establishment(self):
        """Test that WebSocket connection can be established"""
        with TestClient(app) as client:
            with client.websocket_connect("/ws") as websocket:
                # Should receive connection confirmation
                data = websocket.receive_json()
                assert data["type"] == MessageType.CONNECT
                assert "session_id" in data
                assert data["data"]["message"] == "Connected successfully"

    def test_connection_with_provided_session_id(self):
        """Test connection with explicitly provided session_id"""
        test_session_id = "test-session-123"

        with TestClient(app) as client:
            with client.websocket_connect(f"/ws?session_id={test_session_id}") as websocket:
                # Should receive connection confirmation with provided session_id
                data = websocket.receive_json()
                assert data["type"] == MessageType.CONNECT
                assert data["session_id"] == test_session_id

    def test_ping_pong_mechanism(self):
        """Test heartbeat ping-pong mechanism"""
        with TestClient(app) as client:
            with client.websocket_connect("/ws") as websocket:
                # Receive connection confirmation
                connect_msg = websocket.receive_json()
                session_id = connect_msg["session_id"]

                # Send ping
                ping_msg = Message(
                    type=MessageType.PING, session_id=session_id, request_id="test-ping-1"
                )
                websocket.send_json(ping_msg.model_dump(mode="json"))

                # Should receive pong
                pong_data = websocket.receive_json()
                assert pong_data["type"] == MessageType.PONG
                assert pong_data["request_id"] == "test-ping-1"
                assert pong_data["session_id"] == session_id

    def test_message_with_invalid_json(self):
        """Test handling of invalid JSON messages"""
        with TestClient(app) as client:
            with client.websocket_connect("/ws") as websocket:
                # Receive connection confirmation
                websocket.receive_json()

                # Send invalid JSON
                websocket.send_text("{ invalid json }")

                # Should receive error message
                error_data = websocket.receive_json()
                assert error_data["type"] == MessageType.ERROR
                assert "Invalid JSON" in error_data["data"]["error"]

    def test_message_without_handler(self):
        """Test handling of message types without registered handlers"""
        with TestClient(app) as client:
            with client.websocket_connect("/ws") as websocket:
                # Receive connection confirmation
                connect_msg = websocket.receive_json()
                session_id = connect_msg["session_id"]

                # Send message with type that has no handler
                msg = Message(
                    type=MessageType.STATE_GET, session_id=session_id, request_id="test-req-1"
                )
                websocket.send_json(msg.model_dump(mode="json"))

                # Should receive error about missing handler
                error_data = websocket.receive_json()
                assert error_data["type"] == MessageType.ERROR
                assert "No handler" in error_data["data"]["error"]

    @given(st.text(min_size=1, max_size=100))
    @settings(max_examples=20, deadline=5000)
    def test_session_id_generation_property(self, arbitrary_text: str):
        """
        Property: Session IDs are always generated if not provided
        """
        with TestClient(app) as client:
            with client.websocket_connect("/ws") as websocket:
                data = websocket.receive_json()
                assert data["type"] == MessageType.CONNECT
                assert data["session_id"] is not None
                assert isinstance(data["session_id"], str)
                assert len(data["session_id"]) > 0

    def test_multiple_simultaneous_connections(self):
        """Test that multiple connections can be handled simultaneously"""
        with TestClient(app) as client:
            with client.websocket_connect("/ws") as ws1:
                with client.websocket_connect("/ws") as ws2:
                    # Both should receive connection confirmation
                    conn1 = ws1.receive_json()
                    conn2 = ws2.receive_json()

                    assert conn1["type"] == MessageType.CONNECT
                    assert conn2["type"] == MessageType.CONNECT

                    # Session IDs should be different
                    assert conn1["session_id"] != conn2["session_id"]

                    # Both connections should be active
                    assert len(ws_manager.active_connections) == 2

    def test_connection_cleanup_on_disconnect(self):
        """Test that connections are properly cleaned up on disconnect"""
        with TestClient(app) as client:
            session_id = None
            with client.websocket_connect("/ws") as websocket:
                data = websocket.receive_json()
                session_id = data["session_id"]

                # Connection should be active
                assert session_id in ws_manager.active_connections

            # After context exit, connection should be cleaned up
            # Give it a moment to process disconnect
            import time

            time.sleep(0.1)
            assert session_id not in ws_manager.active_connections
