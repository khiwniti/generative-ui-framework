"""
Main FastAPI application entry point
"""

import logging
from contextlib import asynccontextmanager
from typing import Optional

from fastapi import FastAPI, WebSocket, Query
from fastapi.middleware.cors import CORSMiddleware

from .adapters import OpenAIAdapter
from .api import component_routes, state_routes
from .api import chat_routes
from .components import get_default_components
from .config import settings
from .core import ComponentRegistry, StateManager, WebSocketManager
from .core.agent_session_manager import AgentSessionManager
from .core.ui_action_registry import UIActionRegistry
from .services import LLMService

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.log_level),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# Initialize managers (module-level for access in lifespan and routes)
ws_manager = WebSocketManager(heartbeat_interval=30.0, heartbeat_timeout=60.0)
state_manager = StateManager()
component_registry = ComponentRegistry(redis_url=settings.redis_url)

# Initialize agent system
llm_service = LLMService(
    base_url=settings.llm_base_url,
    api_key=settings.llm_api_key,
    model=settings.llm_model,
    temperature=settings.llm_temperature,
    timeout=settings.llm_timeout,
)
ui_actions = UIActionRegistry(component_registry, state_manager, ws_manager)
session_manager = AgentSessionManager(state_manager, ttl=settings.session_ttl)
agent_adapter = OpenAIAdapter(llm_service, ui_actions, session_manager)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Lifespan context manager for startup and shutdown events

    Handles:
    - Connection to Redis and other services
    - Registration of default components
    - Cleanup on shutdown
    """
    # Startup
    logger.info("Starting application...")
    await state_manager.connect()
    await component_registry.connect()

    # Register default components
    logger.info("Registering default components...")
    default_components = get_default_components()
    for component in default_components:
        try:
            await component_registry.register(component)
            logger.info(f"Registered {component.name} ({component.id})")
        except Exception as e:
            logger.error(f"Failed to register {component.id}: {e}")

    logger.info("Application started")

    yield

    # Shutdown
    logger.info("Shutting down application...")
    await state_manager.disconnect()
    await component_registry.disconnect()
    logger.info("Application shutdown complete")


# Initialize FastAPI app with lifespan
app = FastAPI(
    title="Generative UI Framework API",
    description="Backend services for AI-powered generative UI",
    version="0.1.0",
    lifespan=lifespan,
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Set managers for routes
state_routes.set_state_manager(state_manager)
component_routes.set_component_registry(component_registry)
chat_routes.set_agent_adapter(agent_adapter)

# Include routers
app.include_router(state_routes.router)
app.include_router(component_routes.router)
app.include_router(chat_routes.router)


@app.get("/")
async def root():
    """Health check endpoint"""
    return {
        "name": "Generative UI Framework API",
        "version": "0.1.0",
        "status": "running",
    }


@app.get("/health")
async def health():
    """Detailed health check"""
    component_redis_status = (
        "up" if component_registry.redis_client else "down"
    )

    return {
        "status": "healthy",
        "services": {
            "api": "up",
            "websocket": "up",
            "redis": "up" if state_manager.redis_client else "down",
            "component_redis": component_redis_status,
        },
        "active_connections": len(ws_manager.active_connections),
    }


@app.websocket("/ws")
async def websocket_endpoint(
    websocket: WebSocket, session_id: Optional[str] = Query(default=None)
):
    """
    WebSocket endpoint for real-time communication

    Args:
        websocket: WebSocket connection
        session_id: Optional session ID for reconnection
    """
    await ws_manager.handle_connection(websocket, session_id)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
