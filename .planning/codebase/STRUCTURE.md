# Structure

Directory layout, key file locations, and naming conventions.

## Top-Level Structure

```
generative-ui-framework/
├── package.json              # npm workspace root
├── package-lock.json         # npm lock file
├── .prettierrc               # Prettier config (all TS packages)
├── .gitignore                # Git ignore patterns
├── Makefile                  # Python server dev tasks
├── docker-compose.yml        # Redis service
├── CLAUDE.md                 # Claude Code instructions
│
├── packages/                 # npm workspaces
│   ├── client/               # @generative-ui/client (core SDK)
│   ├── server/               # generative-ui-server (FastAPI backend)
│   ├── demo/                 # @generative-ui/demo (example app)
│   ├── example-agent-chat/   # @generative-ui/example-agent-chat
│   ├── ag-ui-client/         # @ag-ui/client (stub)
│   └── ag-ui-proto/          # @ag-ui/proto (stub)
│
├── frontend/                 # Legacy/stale frontend (superseded)
├── backend/                  # Legacy/stale backend (superseded)
├── specs/                    # Feature specifications (Speckit format)
└── .planning/                # GSD planning documents
    └── codebase/             # Codebase mapping documents
```

## Client Package (`packages/client/`)

```
packages/client/
├── package.json              # @generative-ui/client, version 0.1.0
├── tsconfig.json             # TypeScript config (strict, ES2020)
├── tsconfig.build.json       # Build config (declaration output)
├── tsconfig.node.json        # Node-specific TS config
├── vite.config.ts            # Vite + Vitest + library build config
│
├── src/
│   ├── index.ts              # Barrel exports (public API)
│   ├── index.test.ts         # Basic SDK tests
│   │
│   ├── components/           # React components
│   │   ├── GenerativeUIProvider.tsx   # Context provider
│   │   ├── DynamicComponent.tsx       # Dynamic renderer
│   │   ├── ErrorBoundary.tsx          # Error boundary wrapper
│   │   ├── ComponentRegistry.ts       # Client-side component cache
│   │   ├── ComponentMap.ts            # Component ID → renderer mapping
│   │   ├── useComponentState.ts       # Hook for component state
│   │   └── defaults/                  # Default component implementations
│   │       ├── index.ts
│   │       ├── Button.tsx
│   │       ├── Card.tsx
│   │       ├── Checkbox.tsx
│   │       ├── Container.tsx
│   │       ├── Form.tsx
│   │       ├── Input.tsx
│   │       ├── Select.tsx
│   │       └── Text.tsx
│   │
│   ├── websocket/            # WebSocket client
│   │   └── WebSocketClient.ts         # Auto-reconnect, offline queue
│   │
│   ├── state/                # Client state management
│   │   └── StateManager.ts            # Sync with server via WS
│   │
│   ├── theme/                # Theme system
│   │   ├── ThemeManager.ts            # CSS custom properties
│   │   └── types.ts                   # Theme type definitions
│   │
│   ├── types/                # TypeScript types
│   │   ├── index.ts                   # MessageType enum, WebSocketConfig
│   │   └── components.ts              # ComponentType, ComponentDefinition, ComponentInstance
│   │
│   ├── protocol/             # AG-UI protocol
│   │   ├── index.ts                   # Protocol exports
│   │   ├── ag-ui-events.ts            # Event type definitions
│   │   └── agent-client.ts            # Agent WebSocket client
│   │
│   └── test/                 # Test utilities
│       └── setup.ts                   # Vitest setup
│
└── tests/                    # Test files
    ├── setup.ts                      # Vitest setup (duplicate)
    ├── GenerativeUIProvider.test.tsx
    ├── WebSocketClient.test.ts
    ├── StateManager.test.ts
    ├── ComponentRegistry.test.ts
    ├── DynamicComponent.test.tsx
    ├── ErrorBoundary.test.tsx
    ├── ThemeManager.test.ts
    └── useComponentState.test.tsx
```

## Server Package (`packages/server/`)

```
packages/server/
├── pyproject.toml            # Python project config, deps, tool config
├── Makefile                  # Dev task shortcuts
│
├── src/
│   ├── __init__.py           # Package docstring, version
│   ├── main.py               # FastAPI app entry point
│   ├── config.py             # ⚠️ EMPTY — settings not implemented
│   │
│   ├── core/                 # Core services
│   │   ├── __init__.py       # Exports ComponentRegistry, StateManager, WebSocketManager
│   │   ├── websocket_manager.py    # Connection management (281 lines)
│   │   ├── state_manager.py        # Redis state management (328 lines)
│   │   ├── component_registry.py   # Component storage (352 lines)
│   │   ├── ui_action_registry.py   # Agent tool definitions (436 lines)
│   │   └── agent_session_manager.py # ⚠️ EMPTY
│   │
│   ├── api/                  # REST API routes
│   │   ├── __init__.py       # Exports routers
│   │   ├── component_routes.py     # /api/components CRUD (178 lines)
│   │   ├── state_routes.py         # /api/state CRUD (168 lines)
│   │   └── chat_routes.py          # ⚠️ EMPTY
│   │
│   ├── adapters/             # AI framework adapters
│   │   ├── __init__.py       # Exports with optional imports
│   │   ├── base.py                 # AgentAdapter ABC (196 lines)
│   │   ├── openai_adapter.py       # OpenAI adapter (233 lines)
│   │   ├── langchain_adapter.py    # LangChain adapter (optional dep)
│   │   └── crewai_adapter.py       # CrewAI adapter (optional dep)
│   │
│   ├── models/               # Pydantic data models
│   │   ├── __init__.py       # Re-exports
│   │   ├── component.py            # ComponentDefinition, ComponentType, etc. (94 lines)
│   │   ├── message.py              # Message, MessageType enum (52 lines)
│   │   ├── agent.py                # AgentResponse, ToolCall (31 lines)
│   │   ├── state.py                # ⚠️ EMPTY
│   │   └── session.py              # ⚠️ EMPTY
│   │
│   ├── services/             # Business logic services
│   │   ├── __init__.py       # ⚠️ EMPTY
│   │   ├── llm_service.py          # ⚠️ STUB (33 lines, echo response)
│   │   └── ui_action_registry.py   # ⚠️ STUB (32 lines)
│   │
│   ├── components/           # Default component definitions
│   │   ├── __init__.py       # Exports get_default_components
│   │   ├── defaults.py             # Default component definitions (300 lines)
│   │   └── validator.py            # Security/a11y validator (300 lines)
│   │
│   └── monitoring/           # Observability
│       ├── logger.py               # Structured JSON logging (171 lines)
│       └── metrics.py              # In-memory metrics (288 lines)
│
└── tests/                    # Test files
    ├── __init__.py
    ├── test_main.py                # Root/health endpoint tests (31 lines)
    ├── test_state_manager.py       # Property-based state tests (282 lines)
    ├── test_component_registry.py  # Property-based component tests (279 lines)
    └── test_websocket_lifecycle.py # WS connection tests (153 lines)
```

## Example Agent Chat (`packages/example-agent-chat/`)

```
packages/example-agent-chat/
├── package.json              # @generative-ui/example-agent-chat
├── tsconfig.json
├── tsconfig.build.json
├── vite.config.ts            # Port 3001, proxy to :8000
│
├── src/
│   ├── index.ts              # Barrel exports
│   ├── components/           # Chat UI components
│   ├── hooks/                # React hooks
│   │   └── useAgentChat.ts   # Agent chat hook
│   └── types/                # Type definitions
│
└── tests/
    ├── setup.ts
    ├── useAgentChat.test.ts  # Hook tests (182 lines)
    ├── properties.test.ts    # Property-based tests (200 lines)
    ├── DynamicForm.test.tsx  # Form component tests (200 lines)
    └── Message.test.tsx      # Message component tests
```

## Demo App (`packages/demo/`)

```
packages/demo/
├── package.json              # @generative-ui/demo
├── vite.config.ts            # Alias to ../client/src
├── server.py                 # Mock WebSocket server (123 lines)
└── src/
    ├── main.tsx              # React entry point
    ├── ChatApp.tsx           # Chat application component
    └── index.css             # Styles
```

## Specs (`specs/`)

```
specs/
├── 001-generative-ui-framework/   # Speckit feature spec
│   ├── spec.md                    # Feature specification (121 lines)
│   ├── plan.md                    # Implementation plan (200 lines)
│   ├── tasks.md                   # Task breakdown (200 lines)
│   ├── research.md                # Research findings
│   ├── data-model.md              # Data model specification
│   ├── quickstart.md              # Quick start guide
│   └── .speckit.json              # Speckit config
└── generative-ui-framework/       # Duplicate/older spec
    ├── requirements.md
    ├── tasks.md
    ├── design.md
    └── .speckit.json
```

## Legacy Directories

### `frontend/`
- Contains only type stubs (`src/types/`) and utilities (`src/utils/`)
- Superseded by `packages/client/`
- Has its own `vite.config.ts` and `package.json`

### `backend/`
- Contains models, adapters, api, registry, utils subdirectories
- Only `__init__.py` files (mostly empty) and a few model/utility files
- 411 total lines across all files
- Superseded by `packages/server/`

## Naming Conventions

### Python
- Files: `snake_case.py`
- Classes: `PascalCase` (e.g., `StateManager`, `ComponentRegistry`)
- Functions: `snake_case`
- Constants: `UPPER_SNAKE_CASE`
- Test files: `test_*.py`
- Modules with setters: module-level `Optional` + `set_*()` function

### TypeScript
- Files: `PascalCase.tsx` for components, `camelCase.ts` for utilities
- Components: `PascalCase` (e.g., `GenerativeUIProvider`, `DynamicComponent`)
- Hooks: `usePascalCase` (e.g., `useAgentChat`, `useComponentState`)
- Types: `PascalCase` interfaces/enums
- Test files: `*.test.ts` / `*.test.tsx`
