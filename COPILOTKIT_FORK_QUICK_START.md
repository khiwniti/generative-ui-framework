# CopilotKit Fork - Quick Start Implementation

## 🎯 Executive Summary

This guide provides **immediate actionable steps** to start forking CopilotKit's best features into your Generative UI Framework.

**Timeline:** Start today, see results in 2 days
**Effort:** 16 hours for MVP (Phase 1A only)
**Impact:** Core AG-UI protocol + first CopilotKit-style hooks working

---

## Phase 1A: Quick Win (16 hours, 2 days)

### Day 1 Morning (4 hours): AG-UI Events

**Goal:** Replace custom WebSocket messages with standard AG-UI protocol

#### Step 1: Create Event Types (1h)

```bash
cd packages/client
mkdir -p src/protocol
touch src/protocol/ag-ui-events.ts
```

```typescript
// src/protocol/ag-ui-events.ts
export type AGUIEvent =
  | TextMessageEvent
  | ToolCallEvent
  | StateEvent
  | RunEvent;

// Message events
export type TextMessageEvent =
  | { type: "TEXT_MESSAGE_START"; messageId: string; role: "user" | "assistant" }
  | { type: "TEXT_MESSAGE_CHUNK"; messageId: string; delta: string }
  | { type: "TEXT_MESSAGE_END"; messageId: string; content: string };

// Tool events
export type ToolCallEvent =
  | { type: "TOOL_CALL_START"; toolCallId: string; tool: string; args: any }
  | { type: "TOOL_CALL_END"; toolCallId: string; result: any }
  | { type: "TOOL_CALL_ERROR"; toolCallId: string; error: string };

// State events
export type StateEvent =
  | { type: "STATE_SNAPSHOT"; state: Record<string, any>; version: number }
  | { type: "STATE_UPDATE"; key: string; value: any; source: "agent" | "ui" };

// Run events
export type RunEvent =
  | { type: "RUN_STARTED"; runId: string; agentId: string }
  | { type: "RUN_FINISHED"; runId: string; status: "success" | "error" }
  | { type: "RUN_ERROR"; runId: string; error: string };
```

#### Step 2: Update WebSocket Client (2h)

```bash
# Edit existing WebSocket client
code packages/client/src/websocket/WebSocketClient.ts
```

```typescript
// Add AG-UI event handling
import { AGUIEvent } from '../protocol/ag-ui-events';

export class WebSocketClient {
  private handlers = new Map<string, Set<(event: any) => void>>();

  // Existing connection logic...

  subscribe(eventType: string, handler: (event: any) => void): () => void {
    if (!this.handlers.has(eventType)) {
      this.handlers.set(eventType, new Set());
    }
    this.handlers.get(eventType)!.add(handler);

    return () => {
      this.handlers.get(eventType)?.delete(handler);
    };
  }

  private handleMessage(event: MessageEvent) {
    const aguiEvent: AGUIEvent = JSON.parse(event.data);

    // Route to type-specific handlers
    const handlers = this.handlers.get(aguiEvent.type);
    if (handlers) {
      handlers.forEach(handler => handler(aguiEvent));
    }
  }

  sendEvent(event: AGUIEvent): void {
    if (this.isConnected()) {
      this.socket!.send(JSON.stringify(event));
    }
  }
}
```

#### Step 3: Update Backend Events (1h)

```bash
cd packages/server
mkdir -p src/protocol
touch src/protocol/ag_ui_events.py
```

```python
# src/protocol/ag_ui_events.py
from enum import Enum
from typing import Any, Dict, Union, Literal
from pydantic import BaseModel

class AGUIEventType(str, Enum):
    TEXT_MESSAGE_START = "TEXT_MESSAGE_START"
    TEXT_MESSAGE_CHUNK = "TEXT_MESSAGE_CHUNK"
    TEXT_MESSAGE_END = "TEXT_MESSAGE_END"
    TOOL_CALL_START = "TOOL_CALL_START"
    TOOL_CALL_END = "TOOL_CALL_END"
    STATE_SNAPSHOT = "STATE_SNAPSHOT"
    STATE_UPDATE = "STATE_UPDATE"
    RUN_STARTED = "RUN_STARTED"
    RUN_FINISHED = "RUN_FINISHED"

class TextMessageStart(BaseModel):
    type: Literal["TEXT_MESSAGE_START"]
    messageId: str
    role: Literal["user", "assistant"]

class TextMessageChunk(BaseModel):
    type: Literal["TEXT_MESSAGE_CHUNK"]
    messageId: str
    delta: str

class ToolCallStart(BaseModel):
    type: Literal["TOOL_CALL_START"]
    toolCallId: str
    tool: str
    args: Dict[str, Any]

class ToolCallEnd(BaseModel):
    type: Literal["TOOL_CALL_END"]
    toolCallId: str
    result: Any

class StateSnapshot(BaseModel):
    type: Literal["STATE_SNAPSHOT"]
    state: Dict[str, Any]
    version: int

AGUIEvent = Union[
    TextMessageStart,
    TextMessageChunk,
    ToolCallStart,
    ToolCallEnd,
    StateSnapshot
]
```

---

### Day 1 Afternoon (4 hours): useAgent Hook

**Goal:** Implement CopilotKit's flagship `useAgent` hook

#### Step 4: Create Hook (3h)

```bash
cd packages/client
mkdir -p src/hooks
touch src/hooks/useAgent.ts
```

```typescript
// src/hooks/useAgent.ts
import { useState, useEffect, useCallback } from 'react';
import { AGUIEvent } from '../protocol/ag-ui-events';
import { useWebSocket } from '../websocket/useWebSocket';

export interface UseAgentOptions {
  agentId: string;
  initialState?: Record<string, any>;
}

export interface UseAgentReturn {
  agent: {
    state: Record<string, any>;
    setState: (updates: Record<string, any>) => void;
    messages: Message[];
  };
  visibleMessages: Message[];
  isRunning: boolean;
  run: (message: string) => Promise<void>;
  stop: () => void;
  error: Error | null;
}

export interface Message {
  id: string;
  role: "user" | "assistant";
  content: string;
  timestamp: Date;
}

export function useAgent(options: UseAgentOptions): UseAgentReturn {
  const { agentId, initialState = {} } = options;

  const [state, setState] = useState(initialState);
  const [messages, setMessages] = useState<Message[]>([]);
  const [visibleMessages, setVisibleMessages] = useState<Message[]>([]);
  const [isRunning, setIsRunning] = useState(false);
  const [error, setError] = useState<Error | null>(null);

  const { client } = useWebSocket();

  // Subscribe to state snapshots
  useEffect(() => {
    return client.subscribe('STATE_SNAPSHOT', (event: any) => {
      setState(event.state);
    });
  }, [client]);

  // Subscribe to message chunks (streaming)
  useEffect(() => {
    return client.subscribe('TEXT_MESSAGE_CHUNK', (event: any) => {
      setVisibleMessages(prev => {
        const existing = prev.find(m => m.id === event.messageId);
        if (existing) {
          return prev.map(m =>
            m.id === event.messageId
              ? { ...m, content: m.content + event.delta }
              : m
          );
        }
        return [...prev, {
          id: event.messageId,
          role: 'assistant',
          content: event.delta,
          timestamp: new Date()
        }];
      });
    });
  }, [client]);

  // Subscribe to run status
  useEffect(() => {
    const unsubscribeStart = client.subscribe('RUN_STARTED', (event: any) => {
      setIsRunning(true);
    });

    const unsubscribeFinish = client.subscribe('RUN_FINISHED', (event: any) => {
      setIsRunning(false);
    });

    return () => {
      unsubscribeStart();
      unsubscribeFinish();
    };
  }, [client]);

  const run = useCallback(async (message: string) => {
    setIsRunning(true);
    setError(null);

    const messageId = crypto.randomUUID();

    try {
      // Add user message
      const userMessage: Message = {
        id: messageId,
        role: 'user',
        content: message,
        timestamp: new Date()
      };
      setMessages(prev => [...prev, userMessage]);
      setVisibleMessages(prev => [...prev, userMessage]);

      // Send to agent
      client.sendEvent({
        type: 'TEXT_MESSAGE_START',
        messageId,
        role: 'user'
      });

      client.sendEvent({
        type: 'TEXT_MESSAGE_CHUNK',
        messageId,
        delta: message
      });

    } catch (err) {
      setError(err as Error);
      setIsRunning(false);
    }
  }, [client]);

  const stop = useCallback(() => {
    // TODO: Implement stop
    setIsRunning(false);
  }, []);

  return {
    agent: {
      state,
      setState: (updates) => {
        setState(prev => ({ ...prev, ...updates }));
        client.sendEvent({
          type: 'STATE_UPDATE',
          key: Object.keys(updates)[0],
          value: Object.values(updates)[0],
          source: 'ui'
        });
      },
      messages
    },
    visibleMessages,
    isRunning,
    run,
    stop,
    error
  };
}
```

#### Step 5: Create Test Component (1h)

```bash
touch packages/client/src/components/AgentDemo.tsx
```

```typescript
// src/components/AgentDemo.tsx
import React, { useState } from 'react';
import { useAgent } from '../hooks/useAgent';

export function AgentDemo() {
  const [input, setInput] = useState('');

  const { agent, visibleMessages, isRunning, run } = useAgent({
    agentId: 'demo-agent'
  });

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (input.trim()) {
      run(input);
      setInput('');
    }
  };

  return (
    <div className="agent-demo">
      <h2>Agent State: {JSON.stringify(agent.state)}</h2>

      <div className="messages">
        {visibleMessages.map(msg => (
          <div key={msg.id} className={`message ${msg.role}`}>
            <strong>{msg.role}:</strong> {msg.content}
          </div>
        ))}
      </div>

      <form onSubmit={handleSubmit}>
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Message agent..."
          disabled={isRunning}
        />
        <button type="submit" disabled={isRunning}>
          {isRunning ? 'Sending...' : 'Send'}
        </button>
      </form>
    </div>
  );
}
```

---

### Day 2 Morning (4 hours): useCoAgent Hook

**Goal:** Implement bidirectional state sync

#### Step 6: Create useCoAgent Hook (2h)

```bash
touch packages/client/src/hooks/useCoAgent.ts
```

```typescript
// src/hooks/useCoAgent.ts
import { useState, useEffect, useCallback } from 'react';
import { useWebSocket } from '../websocket/useWebSocket';

export interface UseCoAgentReturn<T = Record<string, any>> {
  state: T;
  setState: (updates: Partial<T>) => void;
  isLoading: boolean;
}

export function useCoAgent<T = Record<string, any>>(
  agentName: string
): UseCoAgentReturn<T> {
  const [state, setLocalState] = useState<T>({} as T);
  const [isLoading, setIsLoading] = useState(true);

  const { client } = useWebSocket();

  // Subscribe to state snapshots
  useEffect(() => {
    const unsubscribe = client.subscribe('STATE_SNAPSHOT', (event: any) => {
      setLocalState(event.state);
      setIsLoading(false);
    });

    // Request initial state
    client.sendEvent({
      type: 'STATE_GET',
      agentName
    } as any);

    return unsubscribe;
  }, [agentName, client]);

  const setState = useCallback((updates: Partial<T>) => {
    // Optimistic update
    setLocalState(prev => ({ ...prev, ...updates }));

    // Sync to backend
    Object.entries(updates).forEach(([key, value]) => {
      client.sendEvent({
        type: 'STATE_UPDATE',
        key,
        value,
        source: 'ui'
      });
    });
  }, [client]);

  return { state, setState, isLoading };
}
```

#### Step 7: Backend State Sync (2h)

```bash
cd packages/server
touch src/core/coagent_state.py
```

```python
# src/core/coagent_state.py
from typing import Dict, Any, Callable, List
import asyncio

class CoAgentState:
    """Bidirectional state synchronization"""

    def __init__(self, agent_name: str, redis_client=None):
        self.agent_name = agent_name
        self.redis = redis_client
        self._state: Dict[str, Any] = {}
        self._version = 0
        self._subscribers: List[Callable] = []

    async def get(self) -> Dict[str, Any]:
        """Get current state"""
        return self._state.copy()

    async def set(self, updates: Dict[str, Any], source: str = "agent") -> None:
        """Update state and broadcast"""
        self._state.update(updates)
        self._version += 1

        # Broadcast to all subscribers
        await self._broadcast({
            "type": "STATE_SNAPSHOT",
            "state": self._state,
            "version": self._version,
            "source": source
        })

    async def _broadcast(self, event: Dict[str, Any]) -> None:
        """Send event to all subscribers"""
        await asyncio.gather(*[
            sub(event) for sub in self._subscribers
        ])

    def subscribe(self, callback: Callable) -> Callable:
        """Subscribe to state changes"""
        self._subscribers.append(callback)
        return lambda: self._subscribers.remove(callback)
```

---

### Day 2 Afternoon (4 hours): Integration & Testing

#### Step 8: Wire Everything Together (2h)

```bash
# Update main.py to use AG-UI events
code packages/server/src/main.py
```

```python
# Add to main.py
from src.core.coagent_state import CoAgentState
from src.protocol.ag_ui_events import AGUIEvent

# Create global state
coagent_states = {}

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()

    try:
        while True:
            data = await websocket.receive_json()
            event_type = data.get("type")

            if event_type == "STATE_UPDATE":
                # Handle UI state update
                agent_name = data.get("agentName", "default")
                if agent_name not in coagent_states:
                    coagent_states[agent_name] = CoAgentState(agent_name)

                await coagent_states[agent_name].set({
                    data["key"]: data["value"]
                }, source="ui")

            elif event_type == "STATE_GET":
                # Send current state
                agent_name = data.get("agentName", "default")
                if agent_name in coagent_states:
                    state = await coagent_states[agent_name].get()
                    await websocket.send_json({
                        "type": "STATE_SNAPSHOT",
                        "state": state,
                        "version": coagent_states[agent_name]._version
                    })

    except WebSocketDisconnect:
        pass
```

#### Step 9: Test Everything (2h)

**Test 1: AG-UI Events**

```bash
cd packages/client
npm run dev

# Open browser console and test:
# WebSocket messages should now be AG-UI format
```

**Test 2: useAgent Hook**

```bash
# Add AgentDemo component to your demo app
# Test message sending and state updates
```

**Test 3: useCoAgent Hook**

```typescript
// Add to demo app
function StateDemo() {
  const { state, setState } = useCoAgent("test-agent");

  return (
    <div>
      <p>State: {JSON.stringify(state)}</p>
      <button onClick={() => setState({ count: (state.count || 0) + 1 })}>
        Increment
      </button>
    </div>
  );
}
```

---

## ✅ Success Criteria (Day 2 EOD)

After 16 hours, you should have:

- ✅ AG-UI protocol implemented (frontend + backend)
- ✅ `useAgent` hook working with real agent
- ✅ `useCoAgent` hook with bidirectional state sync
- ✅ Message streaming with visible updates
- ✅ State synchronization <100ms

**Demo:**
```typescript
// This should work:
function MyApp() {
  const { agent, visibleMessages, run } = useAgent({ agentId: "demo" });
  const { state, setState } = useCoAgent("demo");

  // State syncs automatically between UI and agent!
  // Messages stream in real-time!
}
```

---

## Next Steps (Phase 1B - Optional)

After MVP is working, continue with:

1. **useFrontendTool Hook** (4h) - Lifecycle-aware tool rendering
2. **Tool Registry** (4h) - Centralized tool management
3. **GraphQL Layer** (8h) - Upgrade from WebSocket to GraphQL streaming

---

## Quick Commands

```bash
# Day 1 setup
cd packages/client
mkdir -p src/protocol src/hooks
touch src/protocol/ag-ui-events.ts
touch src/hooks/useAgent.ts
touch src/hooks/useCoAgent.ts

cd ../server
mkdir -p src/protocol
touch src/protocol/ag_ui_events.py
touch src/core/coagent_state.py

# Install dependencies
cd packages/client
npm install

cd packages/server
pip install pydantic fastapi

# Start development
npm run dev  # Terminal 1 (client)
python -m uvicorn src.main:app --reload  # Terminal 2 (server)
```

---

## Troubleshooting

**WebSocket not connecting:**
- Check CORS settings in FastAPI
- Verify WebSocket URL in client config

**State not syncing:**
- Check Redux DevTools for STATE_SNAPSHOT events
- Verify backend emits events correctly
- Test with simple state first: `{ count: 0 }`

**Messages not streaming:**
- Verify TEXT_MESSAGE_CHUNK events
- Check visibleMessages state updates
- Test with mock backend first

---

## Documentation

After completing MVP, document:

1. **AG-UI_PROTOCOL.md** - Event specification
2. **HOOKS_GUIDE.md** - Hook usage examples
3. **STATE_SYNC_GUIDE.md** - CoAgent pattern documentation

---

**Ready to start?** Begin with Day 1 Morning tasks and you'll have AG-UI protocol working in 4 hours! 🚀

Let me know when you complete each checkpoint and I can help with any issues or the next phase.
