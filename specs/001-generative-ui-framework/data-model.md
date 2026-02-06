# Data Model: Generative UI Framework

**Feature**: 001-generative-ui-framework
**Phase**: 1 - Design & Contracts
**Date**: 2026-02-05

## Overview

This document defines all data structures, entities, and their relationships in the Generative UI Framework. The data model supports the three-layer architecture (Frontend SDK, Backend Services, AI Integration) with strong typing and validation.

---

## Core Entities

### 1. ComponentSchema

**Purpose**: Represents a UI component that can be generated and manipulated by AI agents.

**TypeScript Definition**:
```typescript
interface ComponentSchema {
  // Unique identifier (UUID v4)
  id?: string;

  // Component type (must exist in ComponentRegistry)
  type: string;

  // Component properties (validated against schema)
  props: Record<string, any>;

  // Child components (recursive structure)
  children?: ComponentSchema[];

  // Metadata for tracking and debugging
  metadata?: {
    generatedBy?: string;      // Agent ID
    timestamp?: number;         // Creation time (Unix ms)
    version?: string;           // Schema version
    tags?: string[];           // Custom tags
  };

  // Event handlers (serialized, not executable)
  events?: Record<string, string>;
}
```

**Python Definition**:
```python
from pydantic import BaseModel, Field
from typing import Any, Dict, List, Optional
from datetime import datetime

class ComponentMetadata(BaseModel):
    generated_by: Optional[str] = None
    timestamp: Optional[int] = None
    version: Optional[str] = "1.0.0"
    tags: Optional[List[str]] = []

class ComponentSchema(BaseModel):
    id: Optional[str] = None
    type: str = Field(..., min_length=1)
    props: Dict[str, Any] = {}
    children: Optional[List['ComponentSchema']] = []
    metadata: Optional[ComponentMetadata] = ComponentMetadata()
    events: Optional[Dict[str, str]] = {}
```

**Validation Rules**:
- `type` must exist in ComponentRegistry
- `props` must conform to component's JSON schema
- `id` is auto-generated if not provided (UUID v4)
- Cyclic children references are forbidden
- Event handlers must be non-executable strings (XSS prevention)

**Relationships**:
- Parent-child relationship through `children` array
- Registered in ComponentRegistry by `type`
- Created/modified by AI agents (via `metadata.generatedBy`)

---

### 2. State

**Purpose**: Application-wide key-value state synchronized across clients and agents.

**TypeScript Definition**:
```typescript
interface StateEntry {
  key: string;
  value: any;
  metadata: {
    lastModified: number;      // Unix ms
    modifiedBy: string;        // Session ID
    version: number;           // Optimistic locking
  };
}

interface StateSnapshot {
  entries: Record<string, StateEntry>;
  timestamp: number;
  version: number;
}
```

**Python Definition**:
```python
class StateEntry(BaseModel):
    key: str = Field(..., min_length=1)
    value: Any
    metadata: Dict[str, Any] = {
        'last_modified': 0,
        'modified_by': '',
        'version': 0
    }

class StateSnapshot(BaseModel):
    entries: Dict[str, StateEntry]
    timestamp: int
    version: int
```

**State Change Log**:
```python
class StateChange(BaseModel):
    key: str
    value: Any
    timestamp: datetime
    session_id: str
```

**Validation Rules**:
- Keys must be non-empty strings
- Version increments atomically for conflict detection
- Changes logged to transaction log (for replay/debugging)

**Relationships**:
- Modified by Sessions (via `modifiedBy`)
- Synchronized through WebSocket messages
- Persisted in Redis (production) or in-memory (dev)

---

### 3. Session

**Purpose**: Represents a connected client with associated state and active agents.

**Python Definition**:
```python
from datetime import datetime, timedelta
from typing import Dict, Any, List

class Session(BaseModel):
    session_id: str = Field(..., description="UUID v4")
    user_id: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.now)
    last_activity: datetime = Field(default_factory=datetime.now)
    state: Dict[str, Any] = {}
    active_agents: List[str] = []
    current_route: str = "/"
    metadata: Dict[str, Any] = {}

    def update_activity(self) -> None:
        self.last_activity = datetime.now()

    def is_expired(self, timeout_seconds: int = 3600) -> bool:
        elapsed = (datetime.now() - self.last_activity).total_seconds()
        return elapsed > timeout_seconds
```

**Lifecycle**:
1. Created on WebSocket connection
2. Updated on every client interaction
3. Expired after inactivity timeout (default 1 hour)
4. Cleaned up on disconnect or expiration

**Relationships**:
- Has one WebSocket connection
- Has many active agents
- Modifies global State
- Navigates through Routes

---

### 4. Message Protocol

**Purpose**: Standardized envelope for all WebSocket communication.

**TypeScript Definition**:
```typescript
type MessageType =
  | 'component.create'
  | 'component.update'
  | 'component.delete'
  | 'state.set'
  | 'state.get'
  | 'state.changed'
  | 'navigate'
  | 'agent.message'
  | 'error'
  | 'ping'
  | 'pong';

interface Message<T = any> {
  type: MessageType;
  payload: T;
  metadata: {
    messageId: string;        // UUID v4
    timestamp: number;        // Unix ms
    sessionId: string;        // Session UUID
    agentId?: string;         // Optional agent identifier
    correlationId?: string;   // For request/response pairing
  };
}
```

**Specific Message Payloads**:

```typescript
// Component operations
interface ComponentCreatePayload {
  schema: ComponentSchema;
  parentId?: string;
}

interface ComponentUpdatePayload {
  componentId: string;
  updates: Partial<ComponentSchema>;
}

interface ComponentDeletePayload {
  componentId: string;
}

// State operations
interface StateSetPayload {
  key: string;
  value: any;
}

interface StateGetPayload {
  key: string;
}

interface StateChangedPayload {
  key: string;
  value: any;
  previousValue?: any;
}

// Navigation
interface NavigatePayload {
  path: string;
  params?: Record<string, any>;
}

// Agent communication
interface AgentMessagePayload {
  targetAgentId: string;
  content: any;
}

// Errors
interface ErrorPayload {
  code: string;
  message: string;
  details?: any;
  suggestions?: string[];
}
```

**Python Definition**:
```python
from typing import Literal, Union, Any, Dict, Optional
from pydantic import BaseModel, Field

MessageType = Literal[
    'component.create',
    'component.update',
    'component.delete',
    'state.set',
    'state.get',
    'state.changed',
    'navigate',
    'agent.message',
    'error',
    'ping',
    'pong'
]

class MessageMetadata(BaseModel):
    message_id: str = Field(..., description="UUID v4")
    timestamp: int
    session_id: str
    agent_id: Optional[str] = None
    correlation_id: Optional[str] = None

class Message(BaseModel):
    type: MessageType
    payload: Any
    metadata: MessageMetadata
```

**Compression**: Messages with payload >1KB are compressed using zlib before transmission.

---

### 5. Theme

**Purpose**: Design system configuration with tokens for styling components.

**TypeScript Definition**:
```typescript
interface Theme {
  name: string;
  version: string;

  colors: {
    primary: string;
    secondary: string;
    background: string;
    surface: string;
    error: string;
    warning: string;
    success: string;
    info: string;
    text: {
      primary: string;
      secondary: string;
      disabled: string;
    };
  };

  typography: {
    fontFamily: string;
    fontSize: {
      xs: string;
      sm: string;
      md: string;
      lg: string;
      xl: string;
      xxl: string;
    };
    fontWeight: {
      light: number;
      regular: number;
      medium: number;
      bold: number;
    };
    lineHeight: {
      tight: number;
      normal: number;
      relaxed: number;
    };
  };

  spacing: {
    xs: string;
    sm: string;
    md: string;
    lg: string;
    xl: string;
    xxl: string;
  };

  borderRadius: {
    none: string;
    sm: string;
    md: string;
    lg: string;
    full: string;
  };

  shadows: {
    sm: string;
    md: string;
    lg: string;
    xl: string;
  };

  breakpoints: {
    xs: string;
    sm: string;
    md: string;
    lg: string;
    xl: string;
  };
}
```

**Override Hierarchy**: Component > Page > Global (most specific wins)

---

### 6. ComponentDefinition (Registry Entry)

**Purpose**: Metadata about available component types for AI agents.

**Python Definition**:
```python
from pydantic import BaseModel
from typing import List, Dict, Any, Optional

class ComponentDefinition(BaseModel):
    type: str = Field(..., min_length=1)
    display_name: str
    description: str
    schema: Dict[str, Any]  # JSON Schema for props validation
    category: str           # e.g., "input", "layout", "data-display"
    tags: List[str] = []
    version: str
    examples: List[Dict[str, Any]] = []
    deprecated: bool = False
```

**TypeScript Definition**:
```typescript
interface ComponentDefinition {
  type: string;
  displayName: string;
  description: string;
  schema: JSONSchema;
  category: string;
  tags: string[];
  version: string;
  examples: Array<Record<string, any>>;
  deprecated?: boolean;
}
```

**Relationships**:
- ComponentSchema references ComponentDefinition by `type`
- AI agents query ComponentDefinition to discover available components

---

### 7. Route

**Purpose**: Defines navigable pages/views in the application.

**Python Definition**:
```python
class Route(BaseModel):
    path: str = Field(..., regex=r'^/[a-zA-Z0-9/_-]*$')
    component: str  # Component type to render
    params: Dict[str, str] = {}
    metadata: Dict[str, Any] = {}
```

**Validation Rules**:
- `path` must start with `/`
- `component` must be a registered component type
- Dynamic parameters captured via URL patterns

---

### 8. Error Response

**Purpose**: Standardized error format across the framework.

**TypeScript/Python Definition**:
```typescript
enum ErrorCode {
  // Validation
  INVALID_SCHEMA = 'INVALID_SCHEMA',
  INVALID_PROPS = 'INVALID_PROPS',
  MISSING_REQUIRED_FIELD = 'MISSING_REQUIRED_FIELD',

  // Runtime
  COMPONENT_NOT_FOUND = 'COMPONENT_NOT_FOUND',
  RENDER_FAILED = 'RENDER_FAILED',
  STATE_SYNC_FAILED = 'STATE_SYNC_FAILED',
  CONNECTION_FAILED = 'CONNECTION_FAILED',

  // Security
  XSS_DETECTED = 'XSS_DETECTED',
  RATE_LIMIT_EXCEEDED = 'RATE_LIMIT_EXCEEDED',
  UNAUTHORIZED = 'UNAUTHORIZED',
  FORBIDDEN = 'FORBIDDEN',

  // Integration
  ADAPTER_ERROR = 'ADAPTER_ERROR',
  AGENT_UNAVAILABLE = 'AGENT_UNAVAILABLE',
}

interface ErrorResponse {
  error: {
    code: ErrorCode;
    message: string;
    details?: any;
    suggestions?: string[];
    timestamp: number;
    requestId?: string;
  };
}
```

---

## Entity Relationships Diagram

```
┌─────────────┐
│   Session   │
└──────┬──────┘
       │ 1:1
       ▼
┌─────────────┐      ┌──────────────┐
│  WebSocket  │─────▶│   Message    │
└─────────────┘      └──────────────┘
       │
       │ 1:N
       ▼
┌─────────────┐      ┌──────────────────┐
│   Agent     │─────▶│  UI Actions      │
└─────────────┘      └──────────────────┘
       │
       │ Creates/Modifies
       ▼
┌──────────────────┐      ┌─────────────────────┐
│ ComponentSchema  │◀─────│ ComponentDefinition │
└──────────────────┘      └─────────────────────┘
       │                         (Registry)
       │ 1:N
       ▼
┌──────────────────┐
│     State        │
└──────────────────┘
       │
       │ Applied to
       ▼
┌──────────────────┐
│     Theme        │
└──────────────────┘
```

---

## Data Validation Rules

### ComponentSchema
1. `type` must be in ComponentRegistry
2. `props` must match component's JSON schema
3. No cyclic children references
4. Events must be non-executable strings

### State
1. Keys must be non-empty
2. Version must increment atomically
3. All changes logged to transaction log

### Message
1. Must have valid MessageType
2. Payload must match type-specific schema
3. Metadata fields are required
4. Compression for payloads >1KB

### Session
1. `session_id` must be UUID v4
2. Expires after inactivity timeout
3. Must have associated WebSocket

### Route
1. `path` must start with `/`
2. `component` must be registered type
3. No duplicate paths

---

## Storage Schemas

### Redis Keys (Production)

```
session:{session_id}              → Session object (hash)
state:global:{key}                → State value (string/hash/list)
state:session:{session_id}:{key}  → Session-specific state
component:{component_id}          → ComponentSchema (hash)
registry:components               → Set of component types
pubsub:state:changed              → Pub/sub channel for state changes
```

**TTL**:
- Sessions: 3600 seconds (1 hour)
- State: No TTL (persistent)
- Components: Session-scoped (cleaned up on disconnect)

---

## Next Steps

- Define API contracts in `/contracts/`
- Generate quickstart.md for developer onboarding
- Update agent context with data model
