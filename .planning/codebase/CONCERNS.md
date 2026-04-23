# Concerns

Technical debt, known issues, security concerns, performance risks, and fragile areas.

## Critical Issues

### Empty/Stub Core Services

Several core server files are empty or contain only stubs:

- **`packages/server/src/config.py`** — EMPTY. `main.py` imports `settings` from here and references `settings.redis_url`, `settings.cors_origins_list`, `settings.llm_base_url`, `settings.llm_api_key`, `settings.llm_model`, `settings.llm_temperature`, `settings.llm_timeout`, `settings.session_ttl`, `settings.log_level`. **Server will crash on startup** because this module is empty.

- **`packages/server/src/core/agent_session_manager.py`** — EMPTY. `main.py` instantiates `AgentSessionManager(state_manager, ttl=settings.session_ttl)`. **Import will succeed (empty file) but class doesn't exist — crash on startup.**

- **`packages/server/src/services/llm_service.py`** — STUB. Returns echo responses. No real LLM API integration. Agent chat cannot work.

- **`packages/server/src/services/ui_action_registry.py`** — STUB. Minimal 32-line registry. Does not match the full implementation in `packages/server/src/core/ui_action_registry.py` (436 lines). **Two conflicting implementations exist** — which one is used?

- **`packages/server/src/api/chat_routes.py`** — EMPTY. No chat API endpoint. Agent cannot receive messages via REST.

- **`packages/server/src/models/state.py`** — EMPTY.
- **`packages/server/src/models/session.py`** — EMPTY.

### Duplicate/Conflicting Implementations

1. **UIActionRegistry exists in TWO places**:
   - `packages/server/src/core/ui_action_registry.py` — Full implementation (436 lines) with default actions, validation, OpenAI tool definitions
   - `packages/server/src/services/ui_action_registry.py` — Minimal stub (32 lines)
   - `main.py` imports from `core.ui_action_registry` but `adapters/base.py` imports from `services.ui_action_registry`

2. **Duplicate spec directories**:
   - `specs/001-generative-ui-framework/` — Current Speckit spec
   - `specs/generative-ui-framework/` — Older duplicate with different files

3. **Legacy frontend/backend directories**:
   - `frontend/` — Superseded by `packages/client/`, contains only type stubs
   - `backend/` — Superseded by `packages/server/`, contains 411 lines of dead code

### AG-UI Protocol Stub Dependencies

`packages/client/package.json` depends on `@ag-ui/client ^0.1.0` and `@ag-ui/proto ^0.1.0`, which are local workspace packages containing only stubs:
- `packages/ag-ui-client/index.js` — `export const placeholder = true`
- `packages/ag-ui-proto/index.js` — `export const proto = {}`

These are **placeholder packages** — real AG-UI protocol implementation is in `packages/client/src/protocol/`. The workspace stub packages may cause confusion or import errors.

## Security Concerns

### XSS Vulnerability Risk

- `packages/server/src/components/validator.py` has XSS pattern detection, but it uses regex matching which can be bypassed
- Patterns: `<script>`, `javascript:`, `on*=` event handlers, `data:` URIs
- **No HTML sanitization library** (e.g., bleach, DOMPurify) for server-side rendering
- Client-side `packages/frontend/src/utils/sanitization.ts` exists but is in the legacy `frontend/` directory, not `packages/client/`

### CORS Configuration

- `main.py` uses `settings.cors_origins_list` which is not implemented (`config.py` is empty)
- **Server cannot start** without this settings object
- When implemented, ensure CORS origins are not `["*"]` in production

### No Authentication/Authorization

- No auth middleware on any API endpoints
- WebSocket endpoint `/ws` accepts any connection
- No rate limiting on API routes
- State is session-scoped but session IDs are client-provided (no auth)

### Secret Management

- `config.py` is expected to handle `llm_api_key` but is empty
- No `.env.example` file showing required environment variables
- API keys would need to be in environment variables or `.env` file

## Performance Concerns

### No Database Connection Pooling

- Redis connections created individually per manager (`redis.from_url()`)
- No connection pool configuration
- Under load, each manager creates its own connection

### In-Memory Caches Have No Eviction

- `ComponentRegistry.components_cache` — unbounded dict
- `StateManager` in-memory fallback — unbounded dict
- `WebSocketManager.active_connections` — unbounded dict
- No TTL or size limits on any cache

### Heartbeat Without Cleanup

- `WebSocketManager` has heartbeat but no connection limit
- Malicious client could open unlimited connections
- No rate limiting on message frequency

### No Pagination

- `ComponentRegistry.list()` returns all components
- `StateManager.get_all_keys()` returns all keys
- No pagination for large datasets

## Code Quality Issues

### Tight Coupling

- `main.py` creates all manager instances at module level
- Route modules depend on global state via module-level variables
- Testing requires mocking at module level, which is fragile

### Import Path Inconsistency

- `main.py` uses `from .adapters import OpenAIAdapter` (relative)
- `packages/server/src/core/ui_action_registry.py` uses `from src.components.validator import ...` (absolute)
- Mixed relative and absolute imports within the same package

### Duplicate Test Setup Files

- `packages/client/src/test/setup.ts` — Vitest setup
- `packages/client/tests/setup.ts` — Duplicate setup file
- Both are referenced in different configs

### Hardcoded Defaults

- Redis URL hardcoded as `redis://localhost:6379` in multiple places
- No environment variable override mechanism (since `config.py` is empty)
- WebSocket heartbeat interval (30s) and timeout (60s) hardcoded in `main.py`

## Missing Features (Per Spec)

The spec (`specs/001-generative-ui-framework/spec.md`) defines 5 core capabilities, many not implemented:

1. **AI-Driven Component Generation** — LLMService is a stub, no natural language to UI
2. **Real-Time State Synchronization** — Implemented but untested end-to-end
3. **Multi-Agent Orchestration** — AgentSessionManager is empty
4. **Customizable Design System** — ThemeManager exists but minimal
5. **Property-Based Testing** — Tests exist but many are thin/stubbed

## Architectural Debt

### Dual Package Structure

The monorepo has TWO parallel structures:
- `packages/` — current npm workspaces structure
- `frontend/` + `backend/` — legacy root-level structure

This creates confusion about where to add new code.

### No CI/CD Pipeline

- No `.github/workflows/` directory
- No automated testing on PR
- No automated builds or deployments
- Manual testing required for every change

### Monitoring Not Wired In

- `monitoring/logger.py` and `monitoring/metrics.py` exist but are never imported in `main.py`
- No observability in production
- No error tracking, no request logging, no performance metrics

### Empty Makefile Reference

Root `Makefile` references `requirements.txt` at `packages/server/requirements.txt` but `packages/server/pyproject.toml` uses standard Python packaging — `requirements.txt` may not exist.

## Fragile Areas

1. **`main.py` will crash on startup** due to empty `config.py` and `agent_session_manager.py`
2. **Two UIActionRegistry implementations** — unclear which is authoritative
3. **AG-UI stub packages** — may break if real AG-UI protocol changes
4. **Test coverage gaps** — many properties referenced by number but not all tested
5. **No migration path** from legacy `frontend/` and `backend/` directories
6. **Property tests reference Properties 8-12, 13-16, 26, 27** but the numbering suggests 60+ properties — most are untested
