# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

The Generative UI Framework is an AI-powered framework enabling AI agents to dynamically generate, edit, and control UI components in real-time. It uses a three-layer architecture:

1. **Frontend SDK** (TypeScript/React in `packages/client`)
2. **Backend Services** (Python/FastAPI in `packages/server`)
3. **AI Integration Layer** (adapters for LangChain, CrewAI, AutoGen)

## Monorepo Structure

This is an npm workspaces monorepo with TypeScript and Python packages:

```
packages/
├── client/          # React SDK (@generative-ui/client)
│   ├── src/
│   │   ├── components/       # React components (GenerativeUIProvider, DynamicComponent, etc.)
│   │   ├── state/            # Client-side state management
│   │   ├── websocket/        # WebSocket client with auto-reconnect
│   │   ├── theme/            # Theme system with design tokens
│   │   └── types/            # TypeScript type definitions
│   └── tests/                # Vitest tests with fast-check property tests
│
├── server/          # FastAPI backend (generative-ui-server)
│   ├── src/
│   │   ├── api/              # FastAPI routes (component_routes, state_routes)
│   │   ├── core/             # Core services (StateManager, WebSocketManager, ComponentRegistry)
│   │   ├── components/       # Component generation and validation
│   │   └── models/           # Pydantic models
│   └── tests/                # pytest tests with Hypothesis property tests
│
└── demo/            # Example applications
```

## Development Commands

### Workspace Commands (from root)

```bash
# Start all development servers
npm run dev                  # Starts both client and server

# Individual services
npm run client:dev          # Start React dev server (http://localhost:5173)
npm run server:dev          # Start FastAPI server (http://localhost:8000)

# Testing
npm test                    # Run all tests (both packages)
npm run client:test         # Run client tests only
npm run server:test         # Run server tests only

# Build and quality
npm run build               # Build all packages
npm run lint                # Lint all code
npm run format              # Format all code
npm run typecheck           # TypeScript type checking
npm run clean               # Clean all build artifacts
```

### Client Development (packages/client)

```bash
# Development
npm run dev                 # Vite dev server with HMR

# Testing
npm run test                # Vitest in watch mode
npm run test:ui             # Vitest with UI
npm run test:coverage       # Run tests with coverage report

# Code quality
npm run lint                # ESLint check
npm run lint:fix            # ESLint with auto-fix
npm run format              # Prettier formatting
npm run typecheck           # TypeScript check without emit

# Build
npm run build               # Production build with type generation
```

### Server Development (packages/server)

First, activate the Python virtual environment:
```bash
cd packages/server
source venv/bin/activate    # On Windows: venv\Scripts\activate
```

Then use these commands:

```bash
# Development
python -m uvicorn src.main:app --reload    # Start server with hot reload

# Testing
pytest                                      # Run all tests
pytest -v                                   # Verbose output
pytest --cov=src                           # With coverage
pytest --cov=src --cov-report=html         # HTML coverage report
pytest tests/test_main.py                  # Run specific test file
pytest -k "test_name"                      # Run tests matching pattern

# Code quality
ruff check src tests                       # Lint with ruff
ruff check --fix src tests                 # Auto-fix linting issues
black src tests                            # Format with black
black --check src tests                    # Check formatting without changes
mypy src                                   # Type checking with mypy
```

## Architecture Notes

### WebSocket Communication

- **WebSocketManager** (`packages/server/src/core/websocket_manager.py`): Manages connections, broadcasts, and message routing
- **WebSocket Client** (`packages/client/src/websocket/`): Auto-reconnection with exponential backoff, offline message queuing
- All real-time communication flows through WebSocket (fallback to SSE planned but not implemented)

### State Management

- **StateManager** (`packages/server/src/core/state_manager.py`): Server-side state with Redis support (in-memory fallback), transaction logging, pub/sub for broadcasts
- **Client State** (`packages/client/src/state/`): React Context-based state with WebSocket sync, optimistic updates
- Target: <100ms synchronization latency

### Component System

- **ComponentRegistry** (`packages/server/src/core/component_registry.py`): Validates and stores component definitions with JSON Schema validation, versioning support
- **DynamicComponent** (`packages/client/src/components/DynamicComponent.tsx`): Renders components from JSON schemas with error boundaries
- **ComponentMap** (`packages/client/src/components/ComponentMap.ts`): Maps component types to React implementations
- Default components in `packages/client/src/components/defaults/`

### Design System

- Theme system with three-level token hierarchy: component > page > global
- Theme context in `packages/client/src/theme/`
- Customizable through ThemeProvider

## Testing Strategy

### Property-Based Testing

The codebase uses property-based testing to validate 60+ correctness properties:

- **Frontend**: fast-check (TypeScript) with 100+ iterations per property
- **Backend**: Hypothesis (Python) with 100+ iterations per property

Key properties include:
- State synchronization correctness
- WebSocket reconnection behavior
- Message delivery guarantees
- Component schema validation
- Concurrent modification handling

### Running Property Tests

Property tests run automatically with the regular test suite:

```bash
# Client property tests
cd packages/client
npm run test                # Includes fast-check tests

# Server property tests
cd packages/server
pytest                      # Includes Hypothesis tests
```

## Code Style

### TypeScript/React
- Use TypeScript strict mode
- Follow ESLint configuration (extends React and TypeScript recommended)
- Format with Prettier (configured in `.prettierrc`)
- Prefer functional components with hooks
- Use Zod for runtime validation

### Python
- Python 3.11+ required
- Follow PEP 8 style guide
- Format with black (line length: 100)
- Lint with ruff (target: py311)
- Type check with mypy (strict mode)
- Use type hints for all function signatures
- Use Pydantic models for data validation

## Redis Setup

Redis is optional for development but recommended for production:

```bash
# Using Docker
docker-compose up -d

# Verify Redis is running
docker-compose ps
```

The server will fall back to in-memory state if Redis is unavailable.

## Important Implementation Details

### WebSocket Message Protocol

Messages use type discriminators for routing:
- `component:create`, `component:update`, `component:delete`
- `state:set`, `state:get`, `state:delete`
- `state:broadcast` for propagating changes
- Message compression enabled for payloads >1KB

### Error Handling

- **Client**: ErrorBoundary components wrap dynamic content
- **Server**: FastAPI exception handlers for consistent error responses
- **WebSocket**: Reconnection with exponential backoff (max 32s delay)

### Performance Targets

- State sync: <100ms latency
- Rendering: 60fps (16ms frame budget)
- Concurrent updates: 1000+ components supported
- Virtualization: Automatic for component trees >1000 nodes

## AI Integration (Planned)

The framework supports multiple AI frameworks through adapters:
- LangChain adapter (planned)
- CrewAI adapter (planned)
- AutoGen adapter (planned)
- Custom adapter interface

AI agents interact with the UI through:
- UI actions registered as tools/functions
- Component generation from natural language
- State manipulation through standardized API

## Common Pitfalls

1. **WebSocket Connection**: Always check connection status before sending messages
2. **State Updates**: Use the provided hooks/managers, don't bypass the sync layer
3. **Component Registration**: Validate schemas before registration to avoid runtime errors
4. **Type Safety**: Leverage TypeScript types from `packages/client/src/types/`
5. **Python Virtual Environment**: Always activate venv before running server commands

## Feature Specifications

Detailed specifications are in `specs/001-generative-ui-framework/`:
- `spec.md`: Feature overview and requirements
- `plan.md`: Design decisions and architecture
- `tasks.md`: Implementation roadmap with progress tracking
- `data-model.md`: Data structures and schemas
