# Testing

Test frameworks, structure, mocking strategies, and coverage practices.

## Test Frameworks

### Frontend: Vitest + fast-check + Testing Library

- **Test Runner**: Vitest 1.x
- **Property-Based Testing**: fast-check ^3.15.0 (100+ iterations per property)
- **Component Testing**: @testing-library/react ^14.1.0
- **User Events**: @testing-library/user-event ^14.5.0 (in example-agent-chat)
- **DOM Environment**: jsdom ^23.0.0
- **Coverage**: @vitest/coverage-v8 ^1.0.0

### Backend: pytest + hypothesis

- **Test Runner**: pytest >=7.4.0
- **Property-Based Testing**: hypothesis >=6.92.0
- **Async Support**: pytest-asyncio >=0.23.0 (auto mode)
- **Coverage**: pytest-cov >=4.1.0 (term-missing + HTML report)
- **HTTP Testing**: `fastapi.testclient.TestClient`

## Test File Locations

### Frontend Tests

| Package | Test Directory | Test Files |
|---------|---------------|------------|
| `@generative-ui/client` | `packages/client/tests/` | 8 test files |
| `@generative-ui/example-agent-chat` | `packages/example-agent-chat/tests/` | 4 test files |
| `@generative-ui/client` | `packages/client/src/index.test.ts` | 1 inline test |

### Backend Tests

| Package | Test Directory | Test Files |
|---------|---------------|------------|
| `generative-ui-server` | `packages/server/tests/` | 4 test files |

## Test Structure by Package

### packages/client/tests/

| File | Lines | Focus |
|------|-------|-------|
| `GenerativeUIProvider.test.tsx` | 50 | Context provider rendering, hook usage |
| `WebSocketClient.test.ts` | 50 | Property: reconnection with exponential backoff, offline queuing |
| `StateManager.test.ts` | 50 | Property: state sync and optimistic updates |
| `ComponentRegistry.test.ts` | 50 | Client-side component caching, fetch mocking |
| `DynamicComponent.test.tsx` | 50 | Dynamic rendering, error handling |
| `ErrorBoundary.test.tsx` | 50 | Error catching, fallback rendering |
| `ThemeManager.test.ts` | 47 | CSS custom property management |
| `useComponentState.test.tsx` | 50 | Hook integration with provider |

### packages/example-agent-chat/tests/

| File | Lines | Focus |
|------|-------|-------|
| `useAgentChat.test.ts` | 182 | Chat session state, message flow, form handling |
| `properties.test.ts` | 200 | Property-based: message validity, form schema rules |
| `DynamicForm.test.tsx` | 200 | Form rendering, validation, submission |
| `Message.test.tsx` | ~50 | Message component rendering |

### packages/server/tests/

| File | Lines | Focus |
|------|-------|-------|
| `test_main.py` | 31 | Root endpoint, health endpoint |
| `test_state_manager.py` | 282 | Property: state operations (Properties 8-12), CRUD with Redis mocks |
| `test_component_registry.py` | 279 | Property: component operations (Properties 13-16), registration, validation |
| `test_websocket_lifecycle.py` | 153 | Property: real-time channel establishment (Property 26), connect/disconnect |

## Property-Based Testing Patterns

### Frontend (fast-check)

**Message validation property** (`packages/example-agent-chat/tests/properties.test.ts`):
```typescript
it('Property 1: All messages must have valid IDs, roles, content, and timestamps', () => {
  fc.assert(
    fc.property(
      fc.record({
        id: fc.uuid(),
        role: fc.constantFrom('user', 'agent', 'system'),
        content: fc.string({ minLength: 0, maxLength: 1000 }),
        timestamp: fc.date(),
      }),
      (message) => {
        expect(message.id).toBeTruthy();
        expect(['user', 'agent', 'system']).toContain(message.role);
        // ...
      }
    )
  );
});
```

**Reconnection property** (`packages/client/tests/WebSocketClient.test.ts`):
- Tests exponential backoff timing
- Tests offline message queue behavior
- Uses `fc.integer()` for random attempt counts

### Backend (hypothesis)

**State operations** (`packages/server/tests/test_state_manager.py`):
```python
@given(
    session_id=st.text(min_size=1, max_size=50),
    key=st.text(min_size=1, max_size=50),
    value=st.one_of(st.text(), st.integers(), st.floats(), st.booleans())
)
@settings(max_examples=100)
async def test_state_set_and_get(self, state_manager, session_id, key, value):
    await state_manager.set(session_id, key, value)
    result = await state_manager.get(session_id, key)
    assert result == value
```

**Component registration** (`packages/server/tests/test_component_registry.py`):
- Tests component CRUD with random valid data
- Tests version uniqueness constraints
- Tests filter/query operations

## Mocking Strategies

### Frontend

- **fetch mocking**: `vi.fn()` with `vi.mock()` for global fetch
- **WebSocket mocking**: Mock `global.WebSocket` constructor
- **React hooks**: `renderHook()` from @testing-library/react
- **Component rendering**: `render()` with screen queries

### Backend

- **Redis mocking**: `AsyncMock` for `redis.Redis` methods
- **FastAPI TestClient**: `TestClient(app)` for HTTP endpoint tests
- **Module reset**: Fixtures to reset manager state between tests

**Example** (`packages/server/tests/test_state_manager.py`):
```python
@pytest.fixture
async def state_manager():
    manager = StateManager(redis_url="redis://localhost:6379")
    # Mock Redis connection
    with patch("redis.asyncio.Redis.from_url", new_callable=AsyncMock):
        await manager.connect()
    yield manager
```

## Coverage Configuration

### Frontend (Vitest)

```typescript
coverage: {
    provider: 'v8',
    reporter: ['text', 'html', 'json'],
    exclude: [
        'node_modules/',
        'tests/',
        '**/*.test.{ts,tsx}',
        '**/*.config.{ts,js}',
        'dist/',
    ],
}
```

### Backend (pytest-cov)

```toml
addopts = "-v --cov=src --cov-report=term-missing --cov-report=html"
```

## Test Commands

```bash
# Run all tests (root)
npm test

# Client tests
cd packages/client && npm run test          # Vitest watch mode
cd packages/client && npm run test:coverage  # With coverage report

# Server tests
cd packages/server && pytest                # All tests
cd packages/server && pytest -v             # Verbose
cd packages/server && pytest --cov=src      # With coverage
cd packages/server && pytest tests/test_main.py  # Single file

# Example agent chat tests
cd packages/example-agent-chat && npm run test
```

## Test Gaps

1. **No root-level `.github/workflows/ci.yml`** — no CI automation
2. **Client tests are thin** — most client test files are only ~50 lines (stubbed)
3. **No integration tests** — no end-to-end tests connecting client to server
4. **Monitoring not tested** — `monitoring/logger.py` and `monitoring/metrics.py` have no tests
5. **Adapters not tested** — `openai_adapter.py`, `langchain_adapter.py`, `crewai_adapter.py` lack test coverage
6. **No test for `chat_routes.py`** — file is empty anyway
7. **LLMService stub not tested** — echo behavior not verified
8. **UIActionRegistry not tested** — core agent tool system has no tests
9. **Property tests reference numbered properties** (Property 8-12, 13-16, 26, 27) but the master property list is only in spec docs, not linked from tests
