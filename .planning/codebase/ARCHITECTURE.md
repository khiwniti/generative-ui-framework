# Architecture

System design, patterns, data flow, and abstractions.

## Three-Layer Architecture

```
┌─────────────────────────────────────────────────┐
│              Frontend SDK (React)                │
│  packages/client/ — @generative-ui/client        │
│  - GenerativeUIProvider (context)                │
│  - DynamicComponent (renderer)                   │
│  - WebSocketClient (real-time)                   │
│  - StateManager (client-side state)              │
│  - ComponentRegistry (local cache)               │
│  - ThemeManager (design system)                  │
└──────────────────────┬──────────────────────────┘
                       │ WebSocket (ws://)
                       │ REST API (/api/*)
┌──────────────────────┴──────────────────────────┐
│           Backend Services (FastAPI)             │
│  packages/server/ — generative-ui-server         │
│  - WebSocketManager (connection mgmt)            │
│  - StateManager (Redis persistence)              │
│  - ComponentRegistry (component storage)         │
│  - UIActionRegistry (agent tools)                │
│  - AgentSessionManager (session mgmt)            │
│  - ComponentValidator (security/a11y)            │
└──────────────────────┬──────────────────────────┘
                       │
┌──────────────────────┴──────────────────────────┐
│          AI Agent Adapters                       │
│  packages/server/src/adapters/                   │
│  - OpenAIAdapter (implemented)                   │
│  - LangChainAdapter (optional)                   │
│  - CrewAIAdapter (optional)                      │
│  - LLMService (stub)                             │
└─────────────────────────────────────────────────┘
```

## Architectural Patterns

### Dependency Injection via Module-Level Globals

The server uses a setter pattern for dependency injection:
- Route modules (`component_routes.py`, `state_routes.py`, `chat_routes.py`) declare module-level `Optional` variables
- `main.py` calls setter functions (`set_state_manager()`, `set_component_registry()`, `set_agent_adapter()`) during startup
- This avoids circular imports while allowing routes to access shared services

**Example** (`packages/server/src/api/state_routes.py`):
```python
state_manager: Optional[StateManager] = None

def set_state_manager(manager: StateManager) -> None:
    global state_manager
    state_manager = manager
```

### Adapter Pattern for AI Frameworks

- Abstract base class `AgentAdapter` in `packages/server/src/adapters/base.py`
- Each concrete adapter (`OpenAIAdapter`, etc.) translates framework-specific APIs to a unified interface
- `AdapterRegistry` singleton enables adapter discovery and selection
- Adapters are optional dependencies — import errors are caught gracefully

### Registry Pattern

Three registries manage collections:
1. **ComponentRegistry** — stores and validates component definitions with JSON Schema
2. **UIActionRegistry** — maps action names to handler functions (agent tools)
3. **AdapterRegistry** — maps adapter names to adapter instances

### Context Provider Pattern (Frontend)

- `GenerativeUIProvider` wraps the app with React Context
- Provides `registry`, `wsClient`, `stateManager`, `componentMap`, `theme` via context
- `useGenerativeUI()` hook retrieves context values
- `useComponentRegistry()` convenience hook

### Lifespan Pattern (FastAPI)

- `asynccontextmanager` in `main.py` handles startup/shutdown
- Startup: connect Redis, register default components
- Shutdown: disconnect Redis
- Manager instances created at module level, initialized during lifespan

## Data Flow

### Component Creation Flow

1. **Agent** calls `create_component` tool via adapter
2. **UIActionRegistry** validates component via `ComponentValidator`
3. **ComponentRegistry** stores definition (Redis + in-memory cache)
4. **WebSocketManager** broadcasts `component_create` message to all clients
5. **Client** receives message, updates local `ComponentRegistry`
6. **DynamicComponent** renders new component using `ComponentMap`

### State Synchronization Flow

1. **Client** calls `stateManager.set(key, value)`
2. If `autoSync` enabled, message sent via `WebSocketClient`
3. **Server** `StateManager` receives message, updates Redis
4. **Server** broadcasts `state_update` to other connected clients
5. **Other clients** receive broadcast, update local state, notify listeners
6. Optimistic updates applied immediately before server confirmation

### Agent Chat Flow

1. **User** sends message via chat UI
2. **Client** sends to server (currently no `/api/chat` implementation)
3. **Server** routes to `agent_adapter.chat()`
4. **Adapter** calls LLM via `LLMService` (currently stub)
5. **LLM** may request tool calls (component/state operations)
6. **Adapter** executes tool calls via `UIActionRegistry`
7. **Response** sent back to client via WebSocket

## Core Services

### WebSocketManager (`packages/server/src/core/websocket_manager.py`, 281 lines)

- Connection lifecycle: `connect()`, `disconnect()`, `handle_connection()`
- Session management: tracks active connections by session ID
- Message routing: dispatches messages to registered handlers by `MessageType`
- Heartbeat: background task sends pings at configurable interval
- Broadcast: sends messages to all connections or specific session
- **Not integrated into main.py lifespan** — connections not cleaned up on shutdown

### StateManager (`packages/server/src/core/state_manager.py`, 328 lines)

- Redis-backed key-value store with session isolation
- Keys: `genui:{session_id}:{key}`
- In-memory fallback when Redis unavailable
- Transaction logging: records all state changes with timestamps
- Pub/sub: listens for state changes from other server instances
- Operations: `get`, `set`, `delete`, `get_all_keys`, `get_transaction_log`

### ComponentRegistry (`packages/server/src/core/component_registry.py`, 352 lines)

- Redis-backed component definition store
- In-memory cache (`components_cache` dict)
- JSON Schema validation via `jsonschema` library
- Version tracking per component
- Operations: `register`, `update`, `delete`, `get`, `list`, `validate`

### UIActionRegistry (`packages/server/src/core/ui_action_registry.py`, 436 lines)

- Exposes backend operations as agent-callable tools
- Default actions: `create_component`, `update_component`, `delete_component`, `get_component`, `set_state`, `get_state`, `delete_state`
- Component validation before action execution
- Action registration for custom operations
- Generates OpenAI function tool definitions for LLM

## Key Abstractions

### Message Protocol

Unified message type across client and server (`MessageType` enum):
- Connection management: `CONNECT`, `DISCONNECT`, `PING`, `PONG`
- State: `STATE_GET`, `STATE_SET`, `STATE_DELETE`, `STATE_UPDATE`
- Components: `COMPONENT_CREATE`, `COMPONENT_UPDATE`, `COMPONENT_DELETE`, `COMPONENT_GET`
- Navigation: `NAVIGATE`
- Agent: `AGENT_ACTION`, `AGENT_RESPONSE`
- Errors: `ERROR`

### Component Model

- `ComponentDefinition` — schema, metadata, version (server-side)
- `ComponentInstance` — runtime instance with props and children (both)
- `ComponentType` enum — BUTTON, INPUT, CARD, TEXT, CONTAINER, FORM, SELECT, CHECKBOX, RADIO, CUSTOM

### Theme System (Frontend)

- `ThemeManager` — manages CSS custom properties on `:root`
- Three-level token hierarchy: component > page > global
- `Theme` type with colors, spacing, typography, shadows, borders
- Default theme provided

### AG-UI Protocol (`packages/client/src/protocol/`)

- Event-based protocol for agent communication
- `AGUIEventEmitter` — event dispatch
- `AgentClient` — WebSocket connection management for agents
- Events: lifecycle (run start/finish/error), messages (text chunk/end), tools (call start/end), state (snapshot/delta)

## Entry Points

- **Server**: `packages/server/src/main.py` — FastAPI app, `uvicorn src.main:app --reload`
- **Client SDK**: `packages/client/src/index.ts` — barrel exports all public API
- **Example App**: `packages/example-agent-chat/` — demo agent chat with forms
- **Demo App**: `packages/demo/` — minimal chat demo with mock server
