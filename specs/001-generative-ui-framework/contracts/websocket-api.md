# WebSocket API Contract

**Feature**: 001-generative-ui-framework
**Version**: 1.0.0
**Protocol**: WebSocket (RFC 6455)

## Connection

### Endpoint
```
ws://localhost:8000/ws/{session_id}
wss://api.example.com/ws/{session_id}
```

### Connection Flow
```
Client                          Server
  │                               │
  ├──── WebSocket Handshake ─────▶│
  │◀───── 101 Switching ───────────┤
  │        Protocols               │
  │                               │
  ├────── ping ───────────────────▶│
  │◀────── pong ────────────────────┤
  │                               │
  │◀─ Initial State Snapshot ──────┤
  │                               │
  ├─ component.create ────────────▶│
  │◀─ component.created ────────────┤
  │                               │
```

### Authentication
Optional: Pass `?token=<jwt>` query parameter for authenticated sessions.

---

## Message Envelope

All messages follow this structure:

```typescript
interface Message<T = any> {
  type: MessageType;
  payload: T;
  metadata: {
    messageId: string;        // UUID v4
    timestamp: number;        // Unix milliseconds
    sessionId: string;        // Session UUID
    agentId?: string;         // Optional agent identifier
    correlationId?: string;   // For request/response pairing
  };
}
```

---

## Message Types

### 1. Component Operations

#### component.create
**Direction**: Client → Server OR Agent → Server
**Purpose**: Create a new UI component

**Request**:
```json
{
  "type": "component.create",
  "payload": {
    "schema": {
      "type": "button",
      "props": {
        "label": "Click me",
        "variant": "primary"
      },
      "children": []
    },
    "parentId": "root-container"
  },
  "metadata": {
    "messageId": "550e8400-e29b-41d4-a716-446655440000",
    "timestamp": 1706868000000,
    "sessionId": "a1b2c3d4-...",
    "agentId": "agent-1"
  }
}
```

**Response** (Success):
```json
{
  "type": "component.created",
  "payload": {
    "componentId": "cmp-abc123",
    "schema": { /* full schema with generated ID */ }
  },
  "metadata": {
    "messageId": "660e8400-...",
    "timestamp": 1706868000100,
    "sessionId": "a1b2c3d4-...",
    "correlationId": "550e8400-..."
  }
}
```

**Response** (Error):
```json
{
  "type": "error",
  "payload": {
    "code": "INVALID_SCHEMA",
    "message": "Component type 'button' not found in registry",
    "suggestions": ["Available types: text, input, card, form"]
  },
  "metadata": {
    "messageId": "770e8400-...",
    "timestamp": 1706868000100,
    "sessionId": "a1b2c3d4-...",
    "correlationId": "550e8400-..."
  }
}
```

---

#### component.update
**Direction**: Client → Server OR Agent → Server
**Purpose**: Update existing component properties

**Request**:
```json
{
  "type": "component.update",
  "payload": {
    "componentId": "cmp-abc123",
    "updates": {
      "props": {
        "label": "Updated label"
      }
    }
  },
  "metadata": {
    "messageId": "880e8400-...",
    "timestamp": 1706868001000,
    "sessionId": "a1b2c3d4-..."
  }
}
```

**Response** (Broadcast to all clients in session):
```json
{
  "type": "component.updated",
  "payload": {
    "componentId": "cmp-abc123",
    "updates": {
      "props": {
        "label": "Updated label"
      }
    }
  },
  "metadata": {
    "messageId": "990e8400-...",
    "timestamp": 1706868001050,
    "sessionId": "a1b2c3d4-...",
    "correlationId": "880e8400-..."
  }
}
```

---

#### component.delete
**Direction**: Client → Server OR Agent → Server
**Purpose**: Delete a component

**Request**:
```json
{
  "type": "component.delete",
  "payload": {
    "componentId": "cmp-abc123"
  },
  "metadata": {
    "messageId": "aa0e8400-...",
    "timestamp": 1706868002000,
    "sessionId": "a1b2c3d4-..."
  }
}
```

**Response** (Broadcast):
```json
{
  "type": "component.deleted",
  "payload": {
    "componentId": "cmp-abc123"
  },
  "metadata": {
    "messageId": "bb0e8400-...",
    "timestamp": 1706868002050,
    "sessionId": "a1b2c3d4-...",
    "correlationId": "aa0e8400-..."
  }
}
```

---

### 2. State Operations

#### state.set
**Direction**: Client → Server OR Agent → Server
**Purpose**: Set a state value

**Request**:
```json
{
  "type": "state.set",
  "payload": {
    "key": "user.name",
    "value": "Alice"
  },
  "metadata": {
    "messageId": "cc0e8400-...",
    "timestamp": 1706868003000,
    "sessionId": "a1b2c3d4-..."
  }
}
```

**Response** (Broadcast `state.changed`):
```json
{
  "type": "state.changed",
  "payload": {
    "key": "user.name",
    "value": "Alice",
    "previousValue": null
  },
  "metadata": {
    "messageId": "dd0e8400-...",
    "timestamp": 1706868003050,
    "sessionId": "a1b2c3d4-...",
    "correlationId": "cc0e8400-..."
  }
}
```

---

#### state.get
**Direction**: Client → Server OR Agent → Server
**Purpose**: Retrieve a state value

**Request**:
```json
{
  "type": "state.get",
  "payload": {
    "key": "user.name"
  },
  "metadata": {
    "messageId": "ee0e8400-...",
    "timestamp": 1706868004000,
    "sessionId": "a1b2c3d4-..."
  }
}
```

**Response**:
```json
{
  "type": "state.value",
  "payload": {
    "key": "user.name",
    "value": "Alice"
  },
  "metadata": {
    "messageId": "ff0e8400-...",
    "timestamp": 1706868004050,
    "sessionId": "a1b2c3d4-...",
    "correlationId": "ee0e8400-..."
  }
}
```

---

### 3. Navigation

#### navigate
**Direction**: Client → Server OR Agent → Server
**Purpose**: Navigate to a different route

**Request**:
```json
{
  "type": "navigate",
  "payload": {
    "path": "/dashboard",
    "params": {
      "tab": "analytics"
    }
  },
  "metadata": {
    "messageId": "000f8400-...",
    "timestamp": 1706868005000,
    "sessionId": "a1b2c3d4-..."
  }
}
```

**Response** (Broadcast):
```json
{
  "type": "navigation.changed",
  "payload": {
    "path": "/dashboard",
    "params": {
      "tab": "analytics"
    }
  },
  "metadata": {
    "messageId": "110f8400-...",
    "timestamp": 1706868005050,
    "sessionId": "a1b2c3d4-...",
    "correlationId": "000f8400-..."
  }
}
```

---

### 4. Agent Communication

#### agent.message
**Direction**: Agent → Server → Agent
**Purpose**: Inter-agent communication

**Request**:
```json
{
  "type": "agent.message",
  "payload": {
    "targetAgentId": "agent-2",
    "content": {
      "action": "task_complete",
      "result": { /* task results */ }
    }
  },
  "metadata": {
    "messageId": "220f8400-...",
    "timestamp": 1706868006000,
    "sessionId": "a1b2c3d4-...",
    "agentId": "agent-1"
  }
}
```

**Response** (Delivered to target agent):
```json
{
  "type": "agent.message.received",
  "payload": {
    "fromAgentId": "agent-1",
    "content": {
      "action": "task_complete",
      "result": { /* task results */ }
    }
  },
  "metadata": {
    "messageId": "330f8400-...",
    "timestamp": 1706868006050,
    "sessionId": "a1b2c3d4-...",
    "correlationId": "220f8400-..."
  }
}
```

---

### 5. Connection Management

#### ping
**Direction**: Client → Server OR Server → Client
**Purpose**: Keep connection alive

**Request**:
```json
{
  "type": "ping",
  "payload": {},
  "metadata": {
    "messageId": "440f8400-...",
    "timestamp": 1706868007000,
    "sessionId": "a1b2c3d4-..."
  }
}
```

**Response**:
```json
{
  "type": "pong",
  "payload": {},
  "metadata": {
    "messageId": "550f8400-...",
    "timestamp": 1706868007010,
    "sessionId": "a1b2c3d4-...",
    "correlationId": "440f8400-..."
  }
}
```

---

### 6. Error Handling

#### error
**Direction**: Server → Client OR Server → Agent
**Purpose**: Report errors

**Message**:
```json
{
  "type": "error",
  "payload": {
    "code": "RATE_LIMIT_EXCEEDED",
    "message": "Too many requests. Please slow down.",
    "details": {
      "limit": 100,
      "window": "60s",
      "retryAfter": 30
    },
    "suggestions": [
      "Wait 30 seconds before retrying",
      "Reduce request frequency"
    ]
  },
  "metadata": {
    "messageId": "660f8400-...",
    "timestamp": 1706868008000,
    "sessionId": "a1b2c3d4-...",
    "correlationId": "original-message-id"
  }
}
```

---

## Error Codes

| Code | Description | Recovery Action |
|------|-------------|----------------|
| `INVALID_SCHEMA` | Component schema validation failed | Fix schema and retry |
| `INVALID_PROPS` | Component props don't match schema | Fix props and retry |
| `COMPONENT_NOT_FOUND` | Component ID doesn't exist | Verify component ID |
| `RENDER_FAILED` | Component rendering error | Check component code |
| `STATE_SYNC_FAILED` | State synchronization error | Retry after backoff |
| `CONNECTION_FAILED` | WebSocket connection lost | Reconnect |
| `XSS_DETECTED` | Malicious content detected | Remove unsafe content |
| `RATE_LIMIT_EXCEEDED` | Too many requests | Wait and retry |
| `UNAUTHORIZED` | Authentication failed | Re-authenticate |
| `FORBIDDEN` | Permission denied | Check permissions |
| `ADAPTER_ERROR` | AI framework adapter error | Check adapter config |
| `AGENT_UNAVAILABLE` | Target agent not found | Verify agent ID |

---

## Compression

Messages with payload size >1KB are automatically compressed using zlib.

**Compressed Message Format**:
```json
{
  "type": "compressed",
  "payload": "<base64-encoded-zlib-compressed-data>",
  "metadata": {
    "messageId": "770f8400-...",
    "timestamp": 1706868009000,
    "sessionId": "a1b2c3d4-...",
    "originalSize": 5000,
    "compressedSize": 1200
  }
}
```

Client/server must decompress before processing.

---

## Rate Limiting

- **Component operations**: 100 requests per minute per session
- **State operations**: 200 requests per minute per session
- **Agent messages**: 50 requests per minute per agent

Exceeding limits results in `RATE_LIMIT_EXCEEDED` error with `retryAfter` seconds.

---

## Reconnection

**Exponential Backoff**:
```
Attempt 1: Wait 100ms
Attempt 2: Wait 200ms
Attempt 3: Wait 400ms
Attempt 4: Wait 800ms
Attempt 5: Wait 1600ms
...
Max wait: 30 seconds
Max attempts: 10
```

After successful reconnection, server sends full state snapshot.

---

## Testing

### Example Test Cases

1. **Component Lifecycle**: Create → Update → Delete
2. **State Sync**: Set → Get → Verify change broadcast
3. **Navigation**: Navigate → Verify route change
4. **Error Handling**: Invalid schema → Receive error
5. **Reconnection**: Disconnect → Reconnect → Receive state snapshot
6. **Compression**: Large payload → Verify compression
7. **Rate Limiting**: Exceed limit → Receive rate limit error

### Property Tests

- All messages must have valid envelope structure
- Correlation IDs must match for request/response pairs
- Timestamps must be monotonically increasing per session
- Compressed messages must decompress to valid JSON

---

## Changelog

- **1.0.0** (2026-02-05): Initial WebSocket API contract
