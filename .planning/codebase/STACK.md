# Stack

Technology stack and dependencies for the Generative UI Framework.

## Overview

The Generative UI Framework is an npm workspaces monorepo combining a TypeScript/React frontend SDK with a Python/FastAPI backend. It enables AI agents to dynamically generate, edit, and control UI components in real-time via WebSocket communication.

## Monorepo Structure

- **Package Manager**: npm workspaces (`packages/*`)
- **Node**: >=18.0.0, npm >=9.0.0
- **Python**: >=3.11

## Root Package

`package.json` — workspace orchestrator
- Scripts: `dev`, `build`, `test`, `lint`, `format`, `typecheck`, `clean`
- Workspace targets: `packages/*`
- Dev dependency: `prettier ^3.1.0`

## Frontend Packages

### @generative-ui/client (`packages/client/`)

The core React SDK — published as an npm library.

- **Runtime**: React 18.x, React DOM 18.x
- **Validation**: Zod ^3.22.4
- **AG-UI Protocol**: `@ag-ui/client ^0.1.0`, `@ag-ui/proto ^0.1.0`
- **Build**: Vite 5.x (library mode — outputs ESM + CJS)
- **Testing**: Vitest 1.x, fast-check ^3.15.0 (property-based), @testing-library/react ^14.1.0, jsdom ^23.0.0
- **Linting**: ESLint 8.x (@typescript-eslint ^6.0.0), Prettier ^3.1.0
- **TypeScript**: ^5.3.0 (strict mode, ES2020 target, bundler module resolution)
- **Coverage**: @vitest/coverage-v8 ^1.0.0

Key build config (`packages/client/vite.config.ts`):
- Library build with `react`, `react-dom`, `zod` as externals
- Outputs `index.js` (ESM) and `index.cjs` (CJS) with sourcemaps
- TypeScript declaration generation via `tsconfig.build.json`

### @generative-ui/example-agent-chat (`packages/example-agent-chat/`)

Example application demonstrating agent chat with form filling.

- **Dependencies**: React 18.x, @generative-ui/client 0.1.0, Zod ^3.22.4
- **Build**: Vite 5.x (library mode)
- **Testing**: Vitest 1.x, fast-check ^3.15.0, @testing-library/react + user-event
- **Dev Server**: port 3001 with proxy to backend (`/api` → `http://localhost:8000`, `/ws` → `ws://localhost:8000`)

### @generative-ui/demo (`packages/demo/`)

Simple demo application.

- **Dependencies**: React 18.x, @generative-ui/client (file:../client — local symlink)
- **Build**: Vite 5.x
- **Alias**: `@generative-ui/client` → `../client/src` (direct source reference)

### @generative-ui/react (`frontend/`)

Legacy/stale frontend package — duplicate of `packages/client/`. Contains type definitions and utility files but appears to be superseded by `packages/client/`.

- Same dependency set as `packages/client` but only has `src/types/` and `src/utils/` subdirectories
- No component implementations — just type stubs and utilities

## Backend Packages

### generative-ui-server (`packages/server/`)

FastAPI backend providing component registry, state management, WebSocket server, and AI agent adapters.

- **Framework**: FastAPI >=0.109.0
- **ASGI Server**: uvicorn[standard] >=0.27.0
- **Validation**: Pydantic >=2.5.0
- **WebSocket**: websockets >=12.0
- **Cache/Persistence**: redis >=5.0.0 (async via `redis.asyncio`)
- **Schema Validation**: jsonschema (used in `component_registry.py`)
- **Config**: python-dotenv >=1.0.0

**Optional Dependencies** (AI framework adapters):
- `langchain >=0.1.0`, `langchain-core >=0.1.0`
- `crewai >=0.1.0`
- `pyautogen >=0.2.0`

**Dev Tools**:
- Testing: pytest >=7.4.0, pytest-asyncio >=0.23.0, pytest-cov >=4.1.0, hypothesis >=6.92.0 (property-based)
- Linting: ruff >=0.1.0 (target py311, line-length 100), black >=23.12.0
- Type checking: mypy >=1.8.0 (strict mode)

**Code Quality Config**:
- ruff: select `["E", "F", "I", "N", "W", "UP"]`, ignore E501, per-file ignore F401 in `__init__.py`
- black: line-length 100, target py311
- mypy: strict mode, ignore_missing_imports = true
- pytest: asyncio_mode = "auto", coverage report in term-missing + html

### Legacy Backend (`backend/`)

Stale Python package — superseded by `packages/server/`. Contains 411 lines across models and utils but no running code. Appears to be an earlier iteration of the backend.

### Package Stubs

- `packages/ag-ui-client/` — Placeholder: `export const placeholder = true`
- `packages/ag-ui-proto/` — Placeholder: `export const proto = {}`

## Infrastructure

- **Redis**: docker-compose.yml provides Redis 7 Alpine with persistence (AOF + RDB snapshots)
- **Makefile**: Root-level Makefile targets `install`, `dev`, `test`, `lint`, `format`, `typecheck`, `clean` for the server package
- **Docker**: Only Redis via docker-compose; no Dockerfiles for app services

## Empty/Stub Files

Several files are empty or contain only stubs:
- `packages/server/src/config.py` — empty (settings referenced but not implemented)
- `packages/server/src/core/agent_session_manager.py` — empty
- `packages/server/src/models/state.py` — empty
- `packages/server/src/models/session.py` — empty
- `packages/server/src/services/__init__.py` — empty
- `packages/server/src/api/chat_routes.py` — empty
- `packages/server/src/services/ui_action_registry.py` — minimal stub (32 lines)
- `packages/server/src/services/llm_service.py` — stub (33 lines, echo response)
