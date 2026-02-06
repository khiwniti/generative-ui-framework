# Research: Generative UI Framework

**Feature**: 001-generative-ui-framework
**Phase**: 0 - Outline & Research
**Date**: 2026-02-05

## Research Questions

### 1. Production Storage Strategy

**Question**: What storage solution should be used for production state persistence?

**Decision**: **Redis** for production state store

**Rationale**:
- **Performance**: In-memory data store with microsecond latency, meeting <100ms requirement
- **Pub/Sub Support**: Native publish/subscribe for real-time state change broadcasting
- **Data Structures**: Rich data types (hashes, sets, sorted sets) suitable for component trees and state
- **TTL/Expiration**: Built-in session expiration handling
- **Persistence Options**: Configurable RDB snapshots + AOF for durability without sacrificing speed
- **Scalability**: Proven at scale with clustering and replication support
- **WebSocket Integration**: Many FastAPI + Redis examples for real-time apps

**Alternatives Considered**:

1. **PostgreSQL**
   - ❌ Too slow for real-time (<100ms) state synchronization
   - ❌ Overkill for ephemeral session state
   - ✅ Good for persistent data, but not needed for v1

2. **In-Memory Only** (no persistence)
   - ❌ Lose all state on server restart
   - ❌ Can't scale horizontally with multiple server instances
   - ✅ Simple, works for development

3. **Memcached**
   - ❌ No pub/sub support (critical for broadcasting state changes)
   - ❌ Simpler data model than Redis
   - ❌ No built-in persistence

**Implementation Notes**:
- Use `redis-py` with async support (`aioredis`)
- Store session state as Redis hashes
- Use Redis pub/sub for state change broadcasting across server instances
- Configure RDB snapshots (every 60s if changes) + AOF for persistence
- Use connection pooling for performance

---

### 2. WebSocket Library Selection

**Question**: Which WebSocket library to use for FastAPI backend?

**Decision**: **FastAPI native WebSocket support** with `websockets` library

**Rationale**:
- **Built-in**: FastAPI has first-class WebSocket support
- **Simple API**: `@app.websocket()` decorator for routes
- **Performance**: Built on Starlette, highly performant async framework
- **Integration**: Seamless with FastAPI dependency injection
- **Standards Compliant**: Follows WebSocket RFC 6455

**Alternatives Considered**:
- Socket.IO: Adds unnecessary complexity, fallback mechanisms not needed for modern browsers
- Django Channels: Not using Django, FastAPI better for async APIs

**Implementation Pattern**:
```python
@app.websocket("/ws/{session_id}")
async def websocket_endpoint(websocket: WebSocket, session_id: str):
    await websocket_manager.connect(session_id, websocket)
    try:
        while True:
            data = await websocket.receive_json()
            await handle_message(session_id, data)
    except WebSocketDisconnect:
        await websocket_manager.disconnect(session_id)
```

---

### 3. Component Schema Validation

**Question**: What schema validation library to use for component schemas?

**Decision**: **Pydantic v2** (backend) + **Zod** (frontend)

**Rationale**:

**Backend (Pydantic v2)**:
- ✅ FastAPI uses Pydantic natively
- ✅ Runtime validation with type hints
- ✅ Automatic JSON schema generation
- ✅ High performance (Rust core in v2)
- ✅ Great error messages

**Frontend (Zod)**:
- ✅ TypeScript-first schema validation
- ✅ Type inference from schemas
- ✅ Composable schemas
- ✅ Better DX than JSON Schema validators
- ✅ Runtime type checking in JavaScript

**Alternatives Considered**:
- JSON Schema: More verbose, less ergonomic than Pydantic/Zod
- Yup: Older, less TypeScript-native than Zod
- Joi: Node.js-focused, not ideal for browser

---

### 4. Property-Based Testing Strategy

**Question**: How to structure 60 property tests across frontend and backend?

**Decision**: **Mirror architecture with property test organization**

**Structure**:
```
frontend/tests/properties/
├── component-lifecycle.test.ts       # Properties 1-5
├── component-manipulation.test.ts    # Properties 6-8
├── state-sync.test.ts                # Properties 9-13
├── theming.test.ts                   # Properties 14-17
├── navigation.test.ts                # Properties 18-21
└── realtime.test.ts                  # Properties 26-31

backend/tests/properties/
├── ai-integration.test.py            # Properties 22-25
├── component-registry.test.py        # Properties 32-37
├── multi-agent.test.py               # Properties 39-44
├── security.test.py                  # Properties 45-50
├── error-handling.test.py            # Properties 51-56
└── performance.test.py               # Properties 57-60
```

**Testing Configuration**:
- **Iterations**: 100 runs per property (fast feedback), 1000 runs in CI nightly
- **Timeout**: 30s per property test
- **Shrinking**: Enabled (fast-check and Hypothesis both support)
- **Seed**: Random by default, reproducible with `--seed` flag

**Best Practices**:
- Each property test references its design doc number in comments
- Use custom generators for domain types (ComponentSchema, StateChange, etc.)
- Separate "happy path" generators from "adversarial" generators
- Test both valid and invalid inputs where applicable

---

### 5. Real-Time Message Protocol Design

**Question**: What message format for WebSocket communication?

**Decision**: **JSON with typed message envelope**

**Format**:
```typescript
interface Message<T = any> {
  type: MessageType;          // Union of valid message types
  payload: T;                 // Type-specific payload
  metadata: {
    messageId: string;        // UUID v4
    timestamp: number;        // Unix ms
    sessionId: string;        // Session UUID
    agentId?: string;         // Optional agent ID
    correlationId?: string;   // For request/response pairing
  };
}
```

**Rationale**:
- ✅ Human-readable for debugging
- ✅ Easy to extend with new message types
- ✅ Type-safe with TypeScript discriminated unions
- ✅ Correlation IDs enable request/response patterns
- ✅ Metadata enables logging, tracing, debugging

**Compression**: Use `zlib` for payloads >1KB (requirement 7.6)

**Alternatives Considered**:
- Protocol Buffers: Faster but harder to debug, premature optimization
- MessagePack: Binary format, less debuggable than JSON
- Custom binary: Not worth the complexity for v1

---

### 6. AI Framework Adapter Architecture

**Question**: How to structure adapters for LangChain, CrewAI, AutoGen?

**Decision**: **Abstract base class with framework-specific implementations**

**Pattern**:
```python
class BaseAgentAdapter(ABC):
    """Abstract base for all AI framework adapters"""

    @abstractmethod
    def register_ui_actions(self) -> None:
        """Register UI actions as tools in framework"""
        pass

    @abstractmethod
    def execute_action(self, action: str, params: Dict) -> Any:
        """Execute a UI action"""
        pass

    @abstractmethod
    def format_response(self, result: Any) -> Any:
        """Format response for framework"""
        pass
```

**Implementation**:
- Each adapter (LangChain, CrewAI, AutoGen) inherits from `BaseAgentAdapter`
- Adapters convert standard UI actions to framework-specific formats
- Plugin system allows custom adapters without modifying core
- Factory pattern for adapter instantiation

**Rationale**:
- ✅ Framework-agnostic core (easy to add new frameworks)
- ✅ Clear contract via abstract base class
- ✅ Testable in isolation
- ✅ Follows dependency inversion principle

---

### 7. State Conflict Resolution

**Question**: How to handle concurrent state modifications from multiple agents?

**Decision**: **Last-Write-Wins (LWW) with vector clocks for ordering**

**Algorithm**:
1. Each state change tagged with:
   - Timestamp (server time)
   - Session ID
   - Sequence number per session
2. Compare (timestamp, session_id, seq) tuples
3. Higher tuple wins, deterministic ordering
4. Log all conflicts for debugging

**Rationale**:
- ✅ Simple and deterministic
- ✅ No distributed consensus needed (server timestamps authoritative)
- ✅ Conflict-free replicated data type (CRDT) principles
- ✅ Works for independent state keys

**For complex cases** (future):
- Operational transformation for text fields
- Three-way merge for structured data
- User-defined conflict resolvers

**Alternatives Considered**:
- First-write-wins: Less intuitive for users
- Manual conflict resolution: Too slow for real-time
- CRDTs everywhere: Overkill for v1

---

## Technology Stack Summary

| Layer | Technology | Version | Rationale |
|-------|-----------|---------|-----------|
| Frontend Runtime | TypeScript | 5.0+ | Type safety, great DX |
| Frontend Framework | React | 18+ | Component model, hooks, ecosystem |
| Frontend Testing | Vitest | Latest | Fast, Vite-native, good DX |
| Property Testing (TS) | fast-check | Latest | Most mature TS property testing |
| Schema Validation (TS) | Zod | Latest | TypeScript-first, type inference |
| Backend Runtime | Python | 3.11+ | Async, great AI ecosystem |
| Backend Framework | FastAPI | Latest | Native WebSocket, async, Pydantic |
| Backend Testing | pytest | Latest | Standard Python testing |
| Property Testing (Py) | Hypothesis | Latest | Most mature Python property testing |
| Schema Validation (Py) | Pydantic | v2 | FastAPI native, performance |
| Real-Time | WebSocket | RFC 6455 | Standard, widely supported |
| State Store (prod) | Redis | 7+ | Pub/sub, performance, persistence |
| State Store (dev) | In-memory | N/A | Simplicity |

## Next Steps (Phase 1)

1. Generate `data-model.md` - Document all data structures (ComponentSchema, StateEntry, Message types, etc.)
2. Generate `contracts/` - Define WebSocket message types and REST API endpoints
3. Generate `quickstart.md` - Developer onboarding guide
4. Update agent context with technology choices

All NEEDS CLARIFICATION items resolved. Ready to proceed to Phase 1.
