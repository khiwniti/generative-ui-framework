# Integrations

External services, APIs, databases, and third-party integrations.

## Databases

### Redis

- **Connection URL**: `redis://localhost:6379` (hardcoded default in `packages/server/src/core/state_manager.py` and `packages/server/src/core/component_registry.py`)
- **Usage**:
  - `StateManager` — application state persistence with session-scoped keys (`genui:{session_id}:{key}`)
  - `ComponentRegistry` — component definition storage (`genui:component:{id}`)
  - Transaction log stored in Redis list for audit trail
- **Fallback**: Both managers fall back to in-memory storage if Redis is unavailable
- **Docker**: `docker-compose.yml` runs Redis 7 Alpine with append-only file and periodic RDB snapshots
- **Namespace**: `genui` prefix for all Redis keys

## AI Framework Adapters

The server implements a plugin-style adapter pattern for AI frameworks:

### OpenAI Adapter (`packages/server/src/adapters/openai_adapter.py`)

- **Status**: Implemented (233 lines)
- **Protocol**: OpenAI-compatible API (works with OpenAI, Azure OpenAI, any compatible endpoint)
- **Features**:
  - Tool/function calling
  - Streaming responses
  - Conversation history management
  - Automatic tool call execution loop
- **Default model**: `gpt-4`
- **Configuration**: model, temperature (0.7), max_tokens (4096)
- **Registry**: Self-registers with `adapter_registry`

### LangChain Adapter (`packages/server/src/adapters/langchain_adapter.py`)

- **Status**: File exists, import guarded with try/except (optional dependency)
- **Dependency**: `langchain >=0.1.0`, `langchain-core >=0.1.0`

### CrewAI Adapter (`packages/server/src/adapters/crewai_adapter.py`)

- **Status**: File exists, import guarded with try/except (optional dependency)
- **Dependency**: `crewai >=0.1.0`

### AutoGen Adapter

- **Status**: Referenced in `adapters/__init__.py` but file not found in source tree
- **Dependency**: `pyautogen >=0.2.0`

### Adapter Registry (`packages/server/src/adapters/base.py`)

- Abstract base class `AgentAdapter` defines the contract:
  - `chat(messages)` — send conversation, get response
  - `chat_stream(messages)` — streaming variant
  - `execute_tool_calls(tool_calls, session_id)` — execute tools and return results
  - `get_tool_definitions()` — return function schemas for the LLM
- `AdapterRegistry` singleton for adapter discovery

## LLM Service

### LLMService (`packages/server/src/services/llm_service.py`)

- **Status**: STUB — only 33 lines
- **Behavior**: Echo stub — returns `[Stub response from {model}]: {prompt}`
- **No real API integration** — no OpenAI, Anthropic, or other LLM provider calls implemented
- **Expected interface**: `generate(prompt, **kwargs)` returns `{"model", "prompt", "completion"}`

## WebSocket Communication

- **Endpoint**: `/ws` (with optional `?session_id` query param)
- **Protocol**: Custom message protocol using `MessageType` enum
- **Message Types**:
  - Connection: `connect`, `disconnect`, `ping`, `pong`
  - State: `state_get`, `state_set`, `state_delete`, `state_update`
  - Components: `component_create`, `component_update`, `component_delete`, `component_get`
  - Navigation: `navigate`
  - Agent: `agent_action`, `agent_response`
  - Errors: `error`
- **Heartbeat**: 30s interval, 60s timeout
- **Reconnection**: Client-side exponential backoff (base 1s, max 32s, factor 2)
- **Offline Queue**: Client queues messages when disconnected, flushes on reconnect

## REST API

### State Routes (`packages/server/src/api/state_routes.py`)

- **Prefix**: `/api/state`
- **Endpoints**:
  - `POST /api/state/get` — get state value by key
  - `POST /api/state/set` — set state value
  - `POST /api/state/delete` — delete state key
  - `GET /api/state/keys?session_id=` — list all keys for session

### Component Routes (`packages/server/src/api/component_routes.py`)

- **Prefix**: `/api/components`
- **Endpoints**:
  - `GET /api/components` — list all components (with optional filters)
  - `GET /api/components/{component_id}` — get specific component
  - `POST /api/components` — register new component
  - `PUT /api/components/{component_id}` — update component
  - `DELETE /api/components/{component_id}` — delete component
  - `POST /api/components/validate` — validate component definition

### Chat Routes (`packages/server/src/api/chat_routes.py`)

- **Status**: EMPTY FILE — no implementation
- **Expected**: Would route chat messages to agent adapter

### Health Endpoints

- `GET /` — basic health check (name, version, status)
- `GET /health` — detailed health (API, WebSocket, Redis status, active connections)

## External Packages (Dependencies)

### Frontend
- `@ag-ui/client` / `@ag-ui/proto` — AG-UI protocol packages (stub implementations in `packages/ag-ui-*`)
- `zod` — runtime schema validation
- `fast-check` — property-based testing
- `@testing-library/react` — component testing

### Backend
- `redis.asyncio` — async Redis client
- `jsonschema` — JSON Schema validation for component props
- `pydantic` — data validation and serialization
- `hypothesis` — property-based testing on backend

## Monitoring

### Structured Logging (`packages/server/src/monitoring/logger.py`)

- JSON formatter for production log aggregation
- Log file output to `logs/app.log`
- Rotating file handler (configurable max size and backup count)
- Custom `StructuredLogger` wrapper with context metadata

### Metrics (`packages/server/src/monitoring/metrics.py`)

- In-memory metrics collection (no external push gateway)
- Tracks: WebSocket connections, message rates, state operations, component operations
- Statistical summaries (count, mean, min, max, stddev, percentiles)
- Sliding window analysis (1h, 24h windows)
- **Not integrated into main.py** — monitoring modules exist but are not wired into the application

## CORS

- Configured via `settings.cors_origins_list` in main.py
- Allows credentials, all methods, all headers
- **NOTE**: `packages/server/src/config.py` is EMPTY — settings object not implemented

## Default Components

Registered on startup via `get_default_components()` (`packages/server/src/components/defaults.py`):
- Button, Input, Card, Text, Container, Form, Select, Checkbox
- Each has JSON Schema for props validation and examples

## Component Validator

`packages/server/src/components/validator.py`:
- XSS pattern detection (script tags, javascript:, event handlers, data URIs)
- Accessibility checks (required ARIA attributes, semantic HTML)
- Schema completeness validation
- Returns `ValidationResult` with errors/warnings/severity
