# Tasks: Generative UI Framework

**Input**: Design documents from `/specs/001-generative-ui-framework/`
**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/

**Tests**: Property-based tests are REQUIRED per specification (60 properties, 80%+ coverage target). All test tasks are included.

**Organization**: Tasks are grouped by capability/layer to enable systematic implementation across the three-layer architecture.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- Include exact file paths in descriptions

## Path Conventions

Web application structure (frontend + backend):
- **Backend**: `backend/src/`, `backend/tests/`
- **Frontend**: `frontend/src/`, `frontend/tests/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Project initialization and basic structure

- [ ] T001 Create project directory structure per plan.md (frontend/, backend/, docs/)
- [ ] T002 Initialize backend Python project with pyproject.toml, FastAPI, Pydantic v2, Redis dependencies
- [ ] T003 Initialize frontend TypeScript project with package.json, React 18+, TypeScript 5.0+, Vitest dependencies
- [ ] T004 [P] Configure ESLint and Prettier for frontend in frontend/.eslintrc.js and frontend/.prettierrc
- [ ] T005 [P] Configure Ruff and Black for backend in backend/pyproject.toml
- [ ] T006 [P] Setup Git repository with .gitignore for Python and Node.js
- [ ] T007 [P] Create Docker Compose configuration for Redis in docker-compose.yml
- [ ] T008 [P] Setup CI/CD configuration skeleton (GitHub Actions or equivalent)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core infrastructure that MUST be complete before feature implementation

**⚠️ CRITICAL**: No feature work can begin until this phase is complete

### Backend Foundation

- [ ] T009 Create base message protocol in backend/src/models/message.py (Message, MessageType, MessageMetadata)
- [ ] T010 [P] Create error response models in backend/src/models/error.py (ErrorCode, ErrorResponse)
- [ ] T011 [P] Create validation utilities in backend/src/utils/validation.py (schema validation, sanitization)
- [ ] T012 [P] Create security utilities in backend/src/utils/security.py (XSS prevention, input sanitization)
- [ ] T013 Setup Redis connection manager in backend/src/core/redis_manager.py (connection pooling, pub/sub)
- [ ] T014 Create WebSocket manager skeleton in backend/src/core/websocket_manager.py (connection management, broadcast)
- [ ] T015 Setup FastAPI app initialization in backend/src/main.py (CORS, middleware, routes)
- [ ] T016 [P] Create logging configuration in backend/src/utils/logging.py

### Frontend Foundation

- [ ] T017 Create message protocol types in frontend/src/types/message.ts (Message, MessageType, MessageMetadata)
- [ ] T018 [P] Create component types in frontend/src/types/component.ts (ComponentSchema, ComponentMetadata)
- [ ] T019 [P] Create state types in frontend/src/types/state.ts (StateEntry, StateSnapshot)
- [ ] T020 [P] Create theme types in frontend/src/types/theme.ts (Theme interface)
- [ ] T021 Create WebSocket client in frontend/src/utils/websocket.ts (connection, reconnection, exponential backoff)
- [ ] T022 [P] Create sanitization utilities in frontend/src/utils/sanitization.ts (XSS prevention)
- [ ] T023 [P] Create validation utilities in frontend/src/utils/validation.ts (schema validation)

**Checkpoint**: Foundation ready - feature implementation can now begin in parallel

---

## Phase 3: Core Component System (Backend)

**Goal**: Backend component registry, validation, and management

**Independent Test**: Can register, validate, and query component definitions

### Property Tests for Component System

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [ ] T024 [P] Property test: Component IDs are unique in backend/tests/properties/test_component_registry.py
- [ ] T025 [P] Property test: Component schema validation in backend/tests/properties/test_component_registry.py
- [ ] T026 [P] Property test: No cyclic children references in backend/tests/properties/test_component_registry.py
- [ ] T027 [P] Property test: Event handlers are non-executable in backend/tests/properties/test_component_registry.py
- [ ] T028 [P] Property test: Registry queries are consistent in backend/tests/properties/test_component_registry.py

### Implementation

- [ ] T029 Create ComponentSchema model in backend/src/models/component.py (Pydantic model with validation)
- [ ] T030 Create ComponentDefinition model in backend/src/models/component.py
- [ ] T031 Create ComponentRegistry class in backend/src/registry/component_registry.py (register, query, validate)
- [ ] T032 Implement component validation logic in backend/src/core/component_engine.py
- [ ] T033 Register default components in backend/src/registry/default_components.py (button, text, input, card, form)
- [ ] T034 Create REST API endpoint GET /api/v1/registry/components in backend/src/api/http.py
- [ ] T035 [P] Create REST API endpoint GET /api/v1/registry/components/{type} in backend/src/api/http.py
- [ ] T036 [P] Create REST API endpoint POST /api/v1/registry/components in backend/src/api/http.py
- [ ] T037 Add integration tests for component registry in backend/tests/integration/test_component_registry.py

**Checkpoint**: Component registry fully functional, can register and query components

---

## Phase 4: State Management System (Backend)

**Goal**: Global and session-scoped state synchronization with Redis

**Independent Test**: Can set, get, and synchronize state across sessions

### Property Tests for State System

- [ ] T038 [P] Property test: State changes are logged in backend/tests/properties/test_state_manager.py
- [ ] T039 [P] Property test: Concurrent state updates converge (LWW) in backend/tests/properties/test_state_manager.py
- [ ] T040 [P] Property test: State versions increment monotonically in backend/tests/properties/test_state_manager.py
- [ ] T041 [P] Property test: State snapshots are consistent in backend/tests/properties/test_state_manager.py

### Implementation

- [ ] T042 Create State models in backend/src/models/state.py (StateEntry, StateSnapshot, StateChange)
- [ ] T043 Create StateManager class in backend/src/core/state_manager.py (set, get, snapshot, transaction log)
- [ ] T044 Implement conflict resolution (LWW with vector clocks) in backend/src/core/state_manager.py
- [ ] T045 Integrate Redis pub/sub for state broadcasting in backend/src/core/state_manager.py
- [ ] T046 Create WebSocket message handlers for state.set and state.get in backend/src/api/websocket.py
- [ ] T047 Implement state.changed broadcast in backend/src/api/websocket.py
- [ ] T048 Add integration tests for state synchronization in backend/tests/integration/test_state_manager.py

**Checkpoint**: State management operational with Redis persistence and broadcasting

---

## Phase 5: WebSocket Real-Time Communication

**Goal**: Bidirectional real-time communication with <100ms latency

**Independent Test**: Can connect, send messages, receive broadcasts with proper routing

### Property Tests for WebSocket System

- [ ] T049 [P] Property test: Message envelopes are valid in backend/tests/properties/test_websocket.py
- [ ] T050 [P] Property test: Correlation IDs match request/response in backend/tests/properties/test_websocket.py
- [ ] T051 [P] Property test: Timestamps are monotonic per session in backend/tests/properties/test_websocket.py
- [ ] T052 [P] Property test: Compression works for payloads >1KB in backend/tests/properties/test_websocket.py

### Implementation

- [ ] T053 Create Session model in backend/src/models/session.py (lifecycle management, expiration)
- [ ] T054 Implement WebSocket connection handler in backend/src/api/websocket.py (connect, disconnect, routing)
- [ ] T055 Implement message routing logic in backend/src/core/websocket_manager.py (type-based dispatch)
- [ ] T056 Implement message compression (zlib for >1KB) in backend/src/utils/compression.py
- [ ] T057 Implement ping/pong keepalive in backend/src/api/websocket.py
- [ ] T058 Create session management endpoints in backend/src/api/http.py (POST /sessions, GET /sessions/{id}, DELETE /sessions/{id})
- [ ] T059 Implement rate limiting in backend/src/utils/rate_limiter.py (100/min components, 200/min state)
- [ ] T060 Add WebSocket integration tests in backend/tests/integration/test_websocket.py

**Checkpoint**: Real-time communication operational with proper message routing and rate limiting

---

## Phase 6: Navigation Controller (Backend)

**Goal**: AI-controlled routing with validation

**Independent Test**: Can navigate to registered routes with parameter validation

### Property Tests for Navigation

- [ ] T061 [P] Property test: Route paths are validated in backend/tests/properties/test_navigation.py
- [ ] T062 [P] Property test: Navigation preserves state correctly in backend/tests/properties/test_navigation.py

### Implementation

- [ ] T063 Create Route model in backend/src/models/route.py (path validation, params)
- [ ] T064 Create NavigationController class in backend/src/core/navigation_controller.py (register routes, validate navigation)
- [ ] T065 Implement WebSocket navigate message handler in backend/src/api/websocket.py
- [ ] T066 Create REST API endpoints for routes in backend/src/api/http.py (GET /routes, POST /routes)
- [ ] T067 Add navigation integration tests in backend/tests/integration/test_navigation.py

**Checkpoint**: Navigation system functional with route registration and validation

---

## Phase 7: AI Framework Adapters (Backend)

**Goal**: Framework-agnostic AI integration supporting LangChain, CrewAI, AutoGen

**Independent Test**: Can register UI actions as tools in each framework

### Property Tests for AI Adapters

- [ ] T068 [P] Property test: All adapters expose same base interface in backend/tests/properties/test_adapters.py
- [ ] T069 [P] Property test: Tool registration is idempotent in backend/tests/properties/test_adapters.py

### Implementation

- [ ] T070 Create BaseAgentAdapter abstract class in backend/src/adapters/base.py (register_ui_actions, execute_action, format_response)
- [ ] T071 [P] Implement LangChainAdapter in backend/src/adapters/langchain_adapter.py
- [ ] T072 [P] Implement CrewAIAdapter in backend/src/adapters/crewai_adapter.py
- [ ] T073 [P] Implement AutoGenAdapter in backend/src/adapters/autogen_adapter.py
- [ ] T074 Create adapter registry in backend/src/adapters/registry.py (register, get_adapter)
- [ ] T075 Implement agent.message WebSocket handler in backend/src/api/websocket.py (inter-agent communication)
- [ ] T076 Add adapter integration tests in backend/tests/integration/test_adapters.py

**Checkpoint**: AI adapters operational for LangChain, CrewAI, and AutoGen

---

## Phase 8: Frontend SDK - Core Components

**Goal**: React components for rendering AI-generated UI

**Independent Test**: Can mount GenerativeUIProvider and render DynamicComponent

### Property Tests for Frontend Components

- [ ] T077 [P] Property test: Component instantiation produces unique IDs in frontend/tests/properties/test_components.test.ts
- [ ] T078 [P] Property test: Component trees render without errors in frontend/tests/properties/test_components.test.ts
- [ ] T079 [P] Property test: Event handlers are sanitized in frontend/tests/properties/test_components.test.ts

### Implementation

- [ ] T080 Create GenerativeUIProvider component in frontend/src/components/GenerativeUIProvider.tsx (context setup, WebSocket initialization)
- [ ] T081 Create DynamicComponent component in frontend/src/components/DynamicComponent.tsx (schema-to-React rendering)
- [ ] T082 Create ErrorBoundary component in frontend/src/components/ErrorBoundary.tsx (error recovery)
- [ ] T083 Create useGenerativeUI hook in frontend/src/hooks/useGenerativeUI.ts (createComponent, updateComponent, deleteComponent)
- [ ] T084 Create useWebSocket hook in frontend/src/hooks/useWebSocket.ts (connection management, reconnection)
- [ ] T085 Add component unit tests in frontend/tests/unit/test_components.test.tsx

**Checkpoint**: Frontend SDK can render AI-generated components with real-time updates

---

## Phase 9: Frontend SDK - State & Registry

**Goal**: Client-side state management and component registry

**Independent Test**: Can synchronize state bidirectionally and render custom components

### Property Tests for Frontend State

- [ ] T086 [P] Property test: State updates propagate correctly in frontend/tests/properties/test_state.test.ts
- [ ] T087 [P] Property test: Offline queue preserves operations in frontend/tests/properties/test_state.test.ts

### Implementation

- [ ] T088 Create StateManagerClient in frontend/src/state/StateManagerClient.ts (setState, getState, subscribe)
- [ ] T089 Implement offline queueing in frontend/src/state/OfflineQueue.ts (queue operations, replay on reconnect)
- [ ] T090 Create ComponentRegistryClient in frontend/src/registry/ComponentRegistryClient.ts (register custom components)
- [ ] T091 Implement default component implementations in frontend/src/components/defaults/ (Button, Input, Text, Card, Form)
- [ ] T092 Add state management tests in frontend/tests/unit/test_state.test.ts

**Checkpoint**: Frontend state management operational with offline support

---

## Phase 10: Theme System (Frontend & Backend)

**Goal**: Customizable design system with token hierarchy

**Independent Test**: Can apply custom themes at component, page, and global levels

### Property Tests for Theme System

- [ ] T093 [P] Property test: Theme tokens cascade correctly in frontend/tests/properties/test_theme.test.ts
- [ ] T094 [P] Property test: Theme validation prevents invalid tokens in backend/tests/properties/test_theme.py

### Implementation

- [ ] T095 Create Theme model in backend/src/models/theme.py (colors, typography, spacing, etc.)
- [ ] T096 [P] Create default theme in frontend/src/theme/defaultTheme.ts
- [ ] T097 [P] Implement theme context in frontend/src/components/ThemeProvider.tsx
- [ ] T098 [P] Create theme utility functions in frontend/src/utils/theme.ts (token resolution, cascading)
- [ ] T099 Add theme tests in frontend/tests/unit/test_theme.test.ts

**Checkpoint**: Theme system operational with customization support

---

## Phase 11: Multi-Agent Orchestration (Backend)

**Goal**: Coordinate multiple AI agents with conflict resolution

**Independent Test**: Multiple agents can collaborate on UI tasks without conflicts

### Property Tests for Multi-Agent System

- [ ] T100 [P] Property test: Agent permissions are enforced in backend/tests/properties/test_multi_agent.py
- [ ] T101 [P] Property test: Concurrent agent actions converge in backend/tests/properties/test_multi_agent.py
- [ ] T102 [P] Property test: Agent message routing is correct in backend/tests/properties/test_multi_agent.py

### Implementation

- [ ] T103 Create AgentCoordinator class in backend/src/core/agent_coordinator.py (agent registration, permission management)
- [ ] T104 Implement conflict resolution for concurrent agent actions in backend/src/core/agent_coordinator.py
- [ ] T105 Implement inter-agent message passing in backend/src/core/agent_coordinator.py
- [ ] T106 Add agent orchestration tests in backend/tests/integration/test_multi_agent.py

**Checkpoint**: Multi-agent coordination operational with conflict resolution

---

## Phase 12: Security Hardening

**Goal**: Prevent XSS, code injection, and abuse

**Independent Test**: Security measures block malicious inputs and enforce rate limits

### Property Tests for Security

- [ ] T107 [P] Property test: XSS attempts are blocked in backend/tests/properties/test_security.py
- [ ] T108 [P] Property test: Code injection is prevented in backend/tests/properties/test_security.py
- [ ] T109 [P] Property test: Rate limits are enforced in backend/tests/properties/test_security.py

### Implementation

- [ ] T110 Implement XSS sanitization in backend/src/utils/security.py (HTML sanitization, event handler validation)
- [ ] T111 [P] Implement code injection prevention in backend/src/utils/security.py (eval/exec blocking)
- [ ] T112 [P] Implement authentication hooks in backend/src/api/auth.py (JWT validation)
- [ ] T113 [P] Implement authorization middleware in backend/src/api/auth.py (permission checks)
- [ ] T114 Add security tests in backend/tests/integration/test_security.py

**Checkpoint**: Security measures operational and validated

---

## Phase 13: Performance Optimization

**Goal**: Meet <100ms latency, 60fps rendering, handle 1000+ concurrent updates

**Independent Test**: Performance benchmarks meet requirements

### Property Tests for Performance

- [ ] T115 [P] Property test: Update latency <100ms in backend/tests/properties/test_performance.py
- [ ] T116 [P] Property test: Component updates batch correctly in frontend/tests/properties/test_performance.test.ts
- [ ] T117 [P] Property test: Virtualization works for >1000 nodes in frontend/tests/properties/test_performance.test.ts

### Implementation

- [ ] T118 Implement debouncing for rapid updates in frontend/src/utils/debounce.ts
- [ ] T119 Implement batching (16ms frame budget) in frontend/src/utils/batch.ts
- [ ] T120 [P] Implement lazy loading for large component trees in frontend/src/components/LazyComponent.tsx
- [ ] T121 [P] Implement virtualization for >1000 nodes in frontend/src/components/VirtualizedTree.tsx
- [ ] T122 Add performance benchmarks in backend/tests/performance/ and frontend/tests/performance/

**Checkpoint**: Performance requirements met and validated

---

## Phase 14: Developer Experience

**Goal**: Comprehensive documentation, testing utilities, and debugging tools

**Independent Test**: Developers can onboard and build with framework using documentation

### Implementation

- [ ] T123 [P] Create API reference documentation in docs/api/
- [ ] T124 [P] Create framework guides in docs/guides/ (component creation, AI integration, theming)
- [ ] T125 [P] Create troubleshooting guide in docs/troubleshooting.md
- [ ] T126 [P] Create testing utilities in backend/tests/utils.py and frontend/tests/utils.ts
- [ ] T127 [P] Create example applications in examples/ (basic, multi-agent, custom-theme)
- [ ] T128 Validate quickstart.md by following steps in docs/quickstart.md

**Checkpoint**: Documentation complete, developers can successfully onboard

---

## Phase 15: End-to-End Testing

**Goal**: Validate complete user journeys across frontend and backend

**Independent Test**: Critical user flows work end-to-end

### E2E Tests (Playwright)

- [ ] T129 [P] E2E test: Component generation flow in frontend/tests/e2e/test_component_generation.spec.ts
- [ ] T130 [P] E2E test: State synchronization flow in frontend/tests/e2e/test_state_sync.spec.ts
- [ ] T131 [P] E2E test: Multi-agent collaboration in frontend/tests/e2e/test_multi_agent.spec.ts
- [ ] T132 [P] E2E test: Theme customization in frontend/tests/e2e/test_theming.spec.ts
- [ ] T133 [P] E2E test: Reconnection and offline queueing in frontend/tests/e2e/test_reconnection.spec.ts

**Checkpoint**: All critical user journeys validated end-to-end

---

## Phase 16: Polish & Final Validation

**Purpose**: Final refinements and validation before release

- [ ] T134 [P] Code cleanup and refactoring across frontend and backend
- [ ] T135 [P] Security audit and hardening review
- [ ] T136 Run full test suite and validate 80%+ coverage target
- [ ] T137 Validate all 60 property tests pass with 100+ iterations
- [ ] T138 Performance profiling and optimization
- [ ] T139 [P] Update CLAUDE.md with final implementation notes
- [ ] T140 [P] Create deployment guide in docs/deployment.md
- [ ] T141 Final validation: Run quickstart.md from scratch

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies - can start immediately
- **Foundational (Phase 2)**: Depends on Setup completion - BLOCKS all feature phases
- **Feature Phases (3-13)**: All depend on Foundational phase completion
  - Phases 3-7 (Backend features) can proceed in sequence or parallel
  - Phases 8-10 (Frontend features) can proceed in parallel with backend once foundation ready
  - Phase 11 (Multi-Agent) depends on Phases 3-7 completion
  - Phase 12 (Security) can proceed in parallel with other phases
  - Phase 13 (Performance) should be after basic features are functional
- **Developer Experience (Phase 14)**: Can proceed in parallel with feature development
- **E2E Testing (Phase 15)**: Depends on Phases 3-13 completion
- **Polish (Phase 16)**: Depends on all previous phases

### Critical Path

1. Setup (Phase 1) → 2. Foundational (Phase 2) → 3-7. Backend Core → 8-10. Frontend Core → 11. Multi-Agent → 15. E2E Testing → 16. Polish

### Parallel Opportunities

**Within Setup**: T003-T008 can all run in parallel

**Within Foundational**:
- Backend: T010-T012, T016 can run in parallel
- Frontend: T018-T020, T022-T023 can run in parallel
- Backend and Frontend foundational work can proceed in parallel

**Across Feature Phases**:
- Backend phases (3-7) can have some parallelism if well-coordinated
- Frontend phases (8-10) can proceed mostly in parallel
- Security (Phase 12) can proceed in parallel with feature work

**Property Tests**: All property tests marked [P] within a phase can be written in parallel

---

## Parallel Example: Phase 2 Foundational

```bash
# Backend Foundation (parallel):
Task T010: "Create error response models in backend/src/models/error.py"
Task T011: "Create validation utilities in backend/src/utils/validation.py"
Task T012: "Create security utilities in backend/src/utils/security.py"
Task T016: "Create logging configuration in backend/src/utils/logging.py"

# Frontend Foundation (parallel):
Task T018: "Create component types in frontend/src/types/component.ts"
Task T019: "Create state types in frontend/src/types/state.ts"
Task T020: "Create theme types in frontend/src/types/theme.ts"
Task T022: "Create sanitization utilities in frontend/src/utils/sanitization.ts"
Task T023: "Create validation utilities in frontend/src/utils/validation.ts"

# Backend and Frontend can proceed in parallel
```

---

## Implementation Strategy

### MVP First (Phases 1-2 + Basic Backend + Basic Frontend)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL - blocks everything)
3. Complete Phase 3: Component System (basic registry)
4. Complete Phase 4: State Management (basic sync)
5. Complete Phase 5: WebSocket Communication
6. Complete Phase 8: Frontend Core Components
7. Complete Phase 9: Frontend State & Registry
8. **STOP and VALIDATE**: Can generate and render components with state sync
9. Demo basic functionality

### Full Feature Set

1. Complete MVP (above)
2. Add Phase 6: Navigation
3. Add Phase 7: AI Framework Adapters
4. Add Phase 10: Theme System
5. Add Phase 11: Multi-Agent Orchestration
6. Validate with Phase 15: E2E Testing
7. Complete Phase 12: Security Hardening
8. Complete Phase 13: Performance Optimization
9. Complete Phase 14: Developer Experience
10. Complete Phase 16: Polish & Final Validation

### Parallel Team Strategy

With multiple developers:

**Team Structure**:
- Backend Team (2-3 devs): Phases 3-7, 11-13 (backend portions)
- Frontend Team (2-3 devs): Phases 8-10, 13 (frontend portions)
- DevOps/QA (1 dev): Phases 14-15

**Execution**:
1. All teams complete Setup + Foundational together
2. Once Foundational done, teams work in parallel on their domains
3. Regular integration checkpoints to ensure alignment
4. Security and performance work can be distributed across teams

---

## Notes

- **[P] tasks** = different files, no dependencies within phase
- **Property tests are REQUIRED** per specification (60 properties total, 80%+ coverage)
- **Tests must FAIL first** before implementation (TDD approach for property tests)
- Each phase has clear checkpoint criteria
- Commit after each task or logical group
- Stop at any checkpoint to validate independently
- Avoid: vague tasks, same file conflicts, blocking dependencies

---

## Task Count Summary

- **Total Tasks**: 141
- **Setup**: 8 tasks
- **Foundational**: 15 tasks (Backend: 8, Frontend: 7)
- **Component System**: 14 tasks (Tests: 5, Implementation: 9)
- **State Management**: 11 tasks (Tests: 4, Implementation: 7)
- **WebSocket Communication**: 12 tasks (Tests: 4, Implementation: 8)
- **Navigation**: 7 tasks (Tests: 2, Implementation: 5)
- **AI Adapters**: 9 tasks (Tests: 2, Implementation: 7)
- **Frontend Components**: 9 tasks (Tests: 3, Implementation: 6)
- **Frontend State & Registry**: 8 tasks (Tests: 2, Implementation: 6)
- **Theme System**: 7 tasks (Tests: 2, Implementation: 5)
- **Multi-Agent**: 7 tasks (Tests: 3, Implementation: 4)
- **Security**: 8 tasks (Tests: 3, Implementation: 5)
- **Performance**: 8 tasks (Tests: 3, Implementation: 5)
- **Developer Experience**: 6 tasks
- **E2E Testing**: 5 tasks
- **Polish**: 8 tasks

**Property Tests**: 37 property test tasks (covering 60+ properties when implemented)
**Parallel Opportunities**: 89 tasks marked [P] (~63% parallelizable)

**MVP Scope** (Phases 1-2, 3-5, 8-9): ~75 tasks for basic functional system
**Full Feature Set**: All 141 tasks for complete framework
