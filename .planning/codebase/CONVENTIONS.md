# Conventions

Code style, naming, patterns, and error handling conventions.

## TypeScript/React Conventions

### Strict Mode

All TypeScript packages use strict mode (`"strict": true` in `tsconfig.json`):
- `noUnusedLocals: true`
- `noUnusedParameters: true`
- `noFallthroughCasesInSwitch: true`
- `skipLibCheck: true`

### Component Style

- **Functional components with hooks** — no class components
- **TypeScript** — all props typed via interfaces or inline types
- **React.FC** used consistently (`packages/client/src/components/DynamicComponent.tsx`)
- **Error boundaries** — dynamic content wrapped in `ErrorBoundary`

**Example** (`packages/client/src/components/DynamicComponent.tsx`):
```tsx
export interface DynamicComponentProps {
    instance: ComponentInstance;
    onError?: (error: Error) => void;
}

export const DynamicComponent: React.FC<DynamicComponentProps> = ({
    instance,
    onError,
}) => {
    const { registry, componentMap } = useGenerativeUI();
    const [component, setComponent] = useState<ComponentDefinition | null>(null);
    // ...
};
```

### Hook Conventions

- Custom hooks prefixed with `use` (`useAgentChat`, `useComponentState`, `useGenerativeUI`)
- Hooks consume context via `useGenerativeUI()` for shared services
- Hook return objects with descriptive properties

### Code Formatting (Prettier)

`.prettierrc` at root:
```json
{
  "semi": true,
  "trailingComma": "es5",
  "singleQuote": true,
  "printWidth": 100,
  "tabWidth": 2,
  "useTabs": false,
  "arrowParens": "always",
  "endOfLine": "lf"
}
```

### ESLint Configuration

Per-package ESLint (no root `.eslintrc`):
- Extends: `eslint:recommended`, `plugin:@typescript-eslint/recommended`, `plugin:react/recommended`, `plugin:react-hooks/recommended`
- Parser: `@typescript-eslint/parser`
- Extensions: `.ts`, `.tsx`

### Import/Export Style

- **Barrel exports** — `index.ts` re-exports all public API
- **Named exports** preferred over default exports
- **Type imports** — `import type { ... }` for type-only imports
- **Path aliases** — `@/*` maps to `src/*` in tsconfig

### State Management Pattern

Client-side state follows observable pattern:
```typescript
class StateManager {
    private state = new Map<string, unknown>();
    private listeners = new Map<string, Set<StateChangeListener>>();

    set<T>(key: string, value: T): void {
        const oldValue = this.state.get(key);
        this.state.set(key, value);
        this.notifyListeners(key, value, oldValue);
    }
}
```

## Python Conventions

### Type Hints

- **Required** for all function signatures (mypy strict mode)
- `Optional[T]` for nullable types
- Pydantic models for data validation

**Example** (`packages/server/src/core/state_manager.py`):
```python
async def get(self, session_id: str, key: str, default: Any = None) -> Any:
    """Get a value from state storage"""
```

### Code Formatting (Black + Ruff)

- **Black**: line-length 100, target-version py311
- **Ruff**: select `["E", "F", "I", "N", "W", "UP"]`, ignore E501
- Per-file ignores: `F401` (unused imports) in `__init__.py`

### Pydantic Models

- `ConfigDict(extra="forbid")` for strict validation (`packages/server/src/models/component.py`)
- `Field()` with descriptions for all fields
- Enums for type discriminators (`ComponentType`, `MessageType`)

**Example** (`packages/server/src/models/component.py`):
```python
class ComponentDefinition(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(..., description="Unique component identifier")
    type: ComponentType = Field(..., description="Component type")
    name: str = Field(..., description="Display name")
    version: str = Field(default="1.0.0", description="Semantic version")
```

### Async Patterns

- All I/O operations are async (`async def`)
- `redis.asyncio` for async Redis operations
- `pytest-asyncio` with `asyncio_mode = "auto"`
- `asynccontextmanager` for lifespan management

### Dependency Injection

- Module-level `Optional` variables + setter functions
- Avoids circular imports between route modules and core services
- Pattern seen in `component_routes.py`, `state_routes.py`, `chat_routes.py`

### Logging

- Standard `logging` module with module-level loggers
- Format: `%(asctime)s - %(name)s - %(levelname)s - %(message)s`
- Structured JSON logging available in `monitoring/logger.py` (not wired into main.py)

## Error Handling

### Frontend

- **ErrorBoundary** class component wraps dynamic content
- `onError` callback prop on `DynamicComponent`
- Try/catch in async operations with user-facing error state

### Backend

- **HTTPException** from FastAPI for API errors
- **try/except** with logging around Redis connections
- **Graceful degradation** — in-memory fallback when Redis unavailable
- **ComponentValidator** catches XSS patterns and accessibility issues

**Example** (`packages/server/src/core/state_manager.py`):
```python
async def connect(self) -> None:
    try:
        self.redis_client = await redis.from_url(self.redis_url, ...)
        await self.redis_client.ping()
        logger.info(f"State manager connected to Redis at {self.redis_url}")
    except Exception as e:
        logger.error(f"Failed to connect to Redis: {e}")
        logger.warning("State manager running in in-memory mode")
        self.redis_client = None
```

### WebSocket Error Handling

- Connection errors caught in `handle_connection()`
- Invalid message types logged and ignored
- Disconnection handled gracefully with cleanup

## Validation

### Component Validation

`packages/server/src/components/validator.py`:
- **XSS detection**: regex patterns for `<script>`, `javascript:`, event handlers, data URIs
- **Accessibility**: checks for required ARIA attributes
- **Schema completeness**: validates required fields in component definitions
- **Severity levels**: info, warning, error, critical

### Runtime Validation

- **Zod** for client-side runtime validation
- **Pydantic** for server-side data validation
- **jsonschema** for component props schema validation

## Configuration Conventions

- **Environment variables** via `python-dotenv` (`.env` file)
- **CORS origins** from settings (not implemented yet — `config.py` is empty)
- **Redis URL** hardcoded defaults with env override potential
- **Vite proxy config** for dev server → backend routing

## Testing Conventions

### TypeScript (Vitest + fast-check)

- Property-based tests with `fc.assert(fc.property(...))`
- 100+ iterations per property
- `@testing-library/react` for component tests
- Mock fetch with `vi.fn()` and `vi.mock()`
- Setup files in both `src/test/setup.ts` and `tests/setup.ts`

### Python (pytest + hypothesis)

- Property-based tests with `@given` and `strategies`
- `@pytest.mark.asyncio` for async tests
- `AsyncMock` for mocking async dependencies
- `@pytest.fixture` for test setup
- Test classes prefixed with `Test`
