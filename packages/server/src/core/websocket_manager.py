"""
WebSocket connection manager for handling real-time communication
"""

import asyncio
import json
import logging
import time
import uuid
from typing import Callable, Dict, Optional

from fastapi import WebSocket, WebSocketDisconnect
from ..models.message import Message, MessageType

logger = logging.getLogger(__name__)


class WebSocketManager:
    """Manages WebSocket connections and message routing"""

    def __init__(self, heartbeat_interval: float = 30.0, heartbeat_timeout: float = 60.0):
        """
        Initialize WebSocket manager

        Args:
            heartbeat_interval: Seconds between ping messages
            heartbeat_timeout: Seconds before considering connection dead
        """
        self.active_connections: Dict[str, WebSocket] = {}
        self.session_data: Dict[str, dict] = {}
        self.last_heartbeat: Dict[str, float] = {}
        self.message_handlers: Dict[MessageType, Callable] = {}
        self.heartbeat_interval = heartbeat_interval
        self.heartbeat_timeout = heartbeat_timeout
        self._heartbeat_task: Optional[asyncio.Task] = None

    def register_handler(self, message_type: MessageType, handler: Callable) -> None:
        """
        Register a message handler for a specific message type

        Args:
            message_type: Type of message to handle
            handler: Async callable that takes (session_id, message) and returns response
        """
        self.message_handlers[message_type] = handler
        logger.info(f"Registered handler for message type: {message_type}")

    async def start(self) -> None:
        """Start the heartbeat background task."""
        if self._heartbeat_task is None or self._heartbeat_task.done():
            self._heartbeat_task = asyncio.create_task(self._heartbeat_loop())
            logger.info("WebSocket heartbeat started")

    async def shutdown(self) -> None:
        """Shut down all connections and the heartbeat task."""
        # Cancel heartbeat task
        if self._heartbeat_task and not self._heartbeat_task.done():
            self._heartbeat_task.cancel()
            try:
                await self._heartbeat_task
            except asyncio.CancelledError:
                pass

        # Disconnect all clients
        for session_id in list(self.active_connections.keys()):
            await self.disconnect(session_id)
        logger.info("WebSocket manager shutdown complete")

    async def connect(self, websocket: WebSocket, session_id: Optional[str] = None) -> str:
        """
        Accept a new WebSocket connection

        Args:
            websocket: WebSocket connection to accept
            session_id: Optional session ID, will generate if not provided

        Returns:
            Session ID for the connection
        """
        await websocket.accept()

        # Generate session ID if not provided
        if session_id is None:
            session_id = str(uuid.uuid4())

        self.active_connections[session_id] = websocket
        self.session_data[session_id] = {}
        self.last_heartbeat[session_id] = time.time()

        logger.info(f"Client connected: {session_id}")

        # Send connection confirmation
        await self.send_message(
            session_id,
            Message(
                type=MessageType.CONNECT,
                session_id=session_id,
                data={"message": "Connected successfully"},
                timestamp=time.time(),
            ),
        )

        # Start heartbeat task if not already running
        if self._heartbeat_task is None or self._heartbeat_task.done():
            self._heartbeat_task = asyncio.create_task(self._heartbeat_loop())

        return session_id

    async def disconnect(self, session_id: str) -> None:
        """
        Disconnect a WebSocket connection

        Args:
            session_id: Session ID to disconnect
        """
        if session_id in self.active_connections:
            websocket = self.active_connections[session_id]
            try:
                await websocket.close()
            except Exception as e:
                logger.warning(f"Error closing websocket for {session_id}: {e}")

            del self.active_connections[session_id]
            del self.session_data[session_id]
            del self.last_heartbeat[session_id]

            logger.info(f"Client disconnected: {session_id}")

    async def send_message(self, session_id: str, message: Message) -> None:
        """
        Send a message to a specific session

        Args:
            session_id: Target session ID
            message: Message to send
        """
        if session_id not in self.active_connections:
            logger.warning(f"Attempted to send message to non-existent session: {session_id}")
            return

        websocket = self.active_connections[session_id]
        try:
            await websocket.send_text(message.model_dump_json())
        except Exception as e:
            logger.error(f"Error sending message to {session_id}: {e}")
            await self.disconnect(session_id)

    async def broadcast(self, message: Message, exclude: Optional[list[str]] = None) -> None:
        """
        Broadcast a message to all connected clients

        Args:
            message: Message to broadcast
            exclude: Optional list of session IDs to exclude
        """
        exclude = exclude or []
        tasks = []

        for session_id in self.active_connections:
            if session_id not in exclude:
                tasks.append(self.send_message(session_id, message))

        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)

    async def handle_message(self, session_id: str, raw_message: str) -> None:
        """
        Handle an incoming message from a client

        Args:
            session_id: Session ID that sent the message
            raw_message: Raw message string
        """
        try:
            # Parse message
            message_data = json.loads(raw_message)
            message = Message(**message_data)

            logger.debug(f"Received message from {session_id}: {message.type}")

            # Update heartbeat timestamp
            self.last_heartbeat[session_id] = time.time()

            # Handle PING specially
            if message.type == MessageType.PING:
                await self.send_message(
                    session_id,
                    Message(
                        type=MessageType.PONG,
                        session_id=session_id,
                        request_id=message.request_id,
                        timestamp=time.time(),
                    ),
                )
                return

            # Route to registered handler
            handler = self.message_handlers.get(message.type)
            if handler:
                response = await handler(session_id, message)
                if response:
                    await self.send_message(session_id, response)
            else:
                logger.warning(f"No handler registered for message type: {message.type}")
                await self.send_message(
                    session_id,
                    Message(
                        type=MessageType.ERROR,
                        session_id=session_id,
                        request_id=message.request_id,
                        data={"error": f"No handler for message type: {message.type}"},
                        timestamp=time.time(),
                    ),
                )

        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON from {session_id}: {e}")
            await self.send_message(
                session_id,
                Message(
                    type=MessageType.ERROR,
                    session_id=session_id,
                    data={"error": "Invalid JSON format"},
                    timestamp=time.time(),
                ),
            )
        except Exception as e:
            logger.error(f"Error handling message from {session_id}: {e}", exc_info=True)
            await self.send_message(
                session_id,
                Message(
                    type=MessageType.ERROR,
                    session_id=session_id,
                    data={"error": str(e)},
                    timestamp=time.time(),
                ),
            )

    async def _heartbeat_loop(self) -> None:
        """Background task to send heartbeat pings and check for dead connections"""
        while self.active_connections:
            try:
                current_time = time.time()
                disconnected_sessions = []

                for session_id in list(self.active_connections.keys()):
                    last_beat = self.last_heartbeat.get(session_id, 0)

                    # Check if connection is dead
                    if current_time - last_beat > self.heartbeat_timeout:
                        logger.warning(f"Connection timeout for {session_id}")
                        disconnected_sessions.append(session_id)
                        continue

                    # Send ping if interval elapsed
                    if current_time - last_beat > self.heartbeat_interval:
                        try:
                            await self.send_message(
                                session_id,
                                Message(
                                    type=MessageType.PING,
                                    session_id=session_id,
                                    timestamp=current_time,
                                ),
                            )
                        except Exception as e:
                            logger.error(f"Error sending ping to {session_id}: {e}")
                            disconnected_sessions.append(session_id)

                # Clean up dead connections
                for session_id in disconnected_sessions:
                    await self.disconnect(session_id)

                # Sleep before next check
                await asyncio.sleep(self.heartbeat_interval / 2)

            except Exception as e:
                logger.error(f"Error in heartbeat loop: {e}", exc_info=True)
                await asyncio.sleep(1)

    async def handle_connection(self, websocket: WebSocket, session_id: Optional[str] = None):
        """
        Handle a WebSocket connection lifecycle

        Args:
            websocket: WebSocket connection
            session_id: Optional session ID
        """
        session_id = await self.connect(websocket, session_id)

        try:
            while True:
                # Receive message
                raw_message = await websocket.receive_text()
                await self.handle_message(session_id, raw_message)

        except WebSocketDisconnect:
            logger.info(f"Client disconnected: {session_id}")
        except Exception as e:
            logger.error(f"Error in connection handler for {session_id}: {e}", exc_info=True)
        finally:
            await self.disconnect(session_id)
