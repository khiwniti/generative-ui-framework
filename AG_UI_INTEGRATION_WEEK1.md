# AG-UI Protocol Integration - Week 1 Implementation

**Goal:** Integrate AG-UI packages to bring CopilotKit-level patterns to your Generative UI Framework

**Timeline:** 2 weeks (80 hours total)
- **Week 1 (40h):** React hooks with AG-UI client
- **Week 2 (40h):** Python SDK with AG-UI server

---

## Phase 1: Week 1 - React Integration (40 hours)

### Overview

Integrate `@ag-ui/client` to provide CopilotKit-compatible React hooks for your framework.

---

### Day 1: Setup & Core Protocol (8 hours)

#### **Task 1.1: Install AG-UI Packages (1h)**

```bash
cd packages/client

# Install AG-UI client
npm install @ag-ui/client
npm install @ag-ui/core

# Install peer dependencies
npm install zod socket.io-client
```

**Verify installation:**
```typescript
// Test import
import { AbstractAgent } from '@ag-ui/client';
console.log('AG-UI loaded:', AbstractAgent);
```

#### **Task 1.2: Create AG-UI Types (2h)**

Create `packages/client/src/protocol/ag-ui-types.ts`:

```typescript
import { z } from 'zod';

/**
 * AG-UI Protocol Events
 * Based on CopilotKit patterns
 */

// Message events
export const TextMessageChunkSchema = z.object({
  type: z.literal('TEXT_MESSAGE_CHUNK'),
  messageId: z.string(),
  delta: z.string(),
  timestamp: z.number()
});

export const TextMessageEndSchema = z.object({
  type: z.literal('TEXT_MESSAGE_END'),
  messageId: z.string(),
  timestamp: z.number()
});

// Tool call events
export const ToolCallStartSchema = z.object({
  type: z.literal('TOOL_CALL_START'),
  toolCallId: z.string(),
  tool: z.string(),
  args: z.record(z.any()),
  timestamp: z.number()
});

export const ToolCallResultSchema = z.object({
  type: z.literal('TOOL_CALL_RESULT'),
  toolCallId: z.string(),
  result: z.any(),
  timestamp: z.number()
});

export const ToolCallErrorSchema = z.object({
  type: z.literal('TOOL_CALL_ERROR'),
  toolCallId: z.string(),
  error: z.string(),
  timestamp: z.number()
});

// State events
export const StateSnapshotSchema = z.object({
  type: z.literal('STATE_SNAPSHOT'),
  state: z.record(z.any()),
  version: z.number(),
  timestamp: z.number()
});

export const StatePatchSchema = z.object({
  type: z.literal('STATE_PATCH'),
  patches: z.array(z.object({
    op: z.enum(['add', 'remove', 'replace', 'move', 'copy', 'test']),
    path: z.string(),
    value: z.any().optional()
  })),
  version: z.number(),
  timestamp: z.number()
});

// Run events
export const RunStartedSchema = z.object({
  type: z.literal('RUN_STARTED'),
  runId: z.string(),
  agentId: z.string(),
  timestamp: z.number()
});

export const RunCompletedSchema = z.object({
  type: z.literal('RUN_COMPLETED'),
  runId: z.string(),
  success: z.boolean(),
  timestamp: z.number()
});

// Union type for all events
export const AGUIEventSchema = z.discriminatedUnion('type', [
  TextMessageChunkSchema,
  TextMessageEndSchema,
  ToolCallStartSchema,
  ToolCallResultSchema,
  ToolCallErrorSchema,
  StateSnapshotSchema,
  StatePatchSchema,
  RunStartedSchema,
  RunCompletedSchema
]);

export type AGUIEvent = z.infer<typeof AGUIEventSchema>;
export type TextMessageChunk = z.infer<typeof TextMessageChunkSchema>;
export type TextMessageEnd = z.infer<typeof TextMessageEndSchema>;
export type ToolCallStart = z.infer<typeof ToolCallStartSchema>;
export type ToolCallResult = z.infer<typeof ToolCallResultSchema>;
export type ToolCallError = z.infer<typeof ToolCallErrorSchema>;
export type StateSnapshot = z.infer<typeof StateSnapshotSchema>;
export type StatePatch = z.infer<typeof StatePatchSchema>;
export type RunStarted = z.infer<typeof RunStartedSchema>;
export type RunCompleted = z.infer<typeof RunCompletedSchema>;
```

#### **Task 1.3: Create Event Bus (2h)**

Create `packages/client/src/protocol/event-bus.ts`:

```typescript
import { AGUIEvent, AGUIEventSchema } from './ag-ui-types';

type EventListener = (event: AGUIEvent) => void;

export class AGUIEventBus {
  private listeners: Map<string, Set<EventListener>> = new Map();
  private allListeners: Set<EventListener> = new Set();

  /**
   * Subscribe to specific event type
   */
  on(eventType: string, listener: EventListener): () => void {
    if (!this.listeners.has(eventType)) {
      this.listeners.set(eventType, new Set());
    }
    this.listeners.get(eventType)!.add(listener);

    // Return unsubscribe function
    return () => {
      this.listeners.get(eventType)?.delete(listener);
    };
  }

  /**
   * Subscribe to all events
   */
  onAll(listener: EventListener): () => void {
    this.allListeners.add(listener);
    return () => {
      this.allListeners.delete(listener);
    };
  }

  /**
   * Emit event to listeners
   */
  emit(event: AGUIEvent): void {
    // Validate event
    const validated = AGUIEventSchema.parse(event);

    // Notify type-specific listeners
    const typeListeners = this.listeners.get(validated.type);
    if (typeListeners) {
      typeListeners.forEach(listener => listener(validated));
    }

    // Notify all listeners
    this.allListeners.forEach(listener => listener(validated));
  }

  /**
   * Clear all listeners
   */
  clear(): void {
    this.listeners.clear();
    this.allListeners.clear();
  }
}

// Global event bus instance
export const globalEventBus = new AGUIEventBus();
```

#### **Task 1.4: Create AG-UI Adapter (3h)**

Create `packages/client/src/adapters/ag-ui-adapter.ts`:

```typescript
import { AbstractAgent } from '@ag-ui/client';
import { AGUIEvent, StateSnapshot } from '../protocol/ag-ui-types';
import { globalEventBus } from '../protocol/event-bus';

export interface AgentConfig {
  agentId: string;
  endpoint: string;
  apiKey?: string;
}

export class GenerativeUIAgent implements AbstractAgent {
  private agentId: string;
  private endpoint: string;
  private apiKey?: string;
  private ws: WebSocket | null = null;
  private messageBuffer: string[] = [];
  private currentState: Record<string, any> = {};

  constructor(config: AgentConfig) {
    this.agentId = config.agentId;
    this.endpoint = config.endpoint;
    this.apiKey = config.apiKey;
  }

  /**
   * Connect to agent backend
   */
  async connect(): Promise<void> {
    const wsUrl = this.endpoint.replace('http', 'ws') + '/ws';
    this.ws = new WebSocket(wsUrl);

    return new Promise((resolve, reject) => {
      if (!this.ws) return reject(new Error('WebSocket not initialized'));

      this.ws.onopen = () => {
        console.log(`[AG-UI] Connected to agent: ${this.agentId}`);
        resolve();
      };

      this.ws.onerror = (error) => {
        console.error('[AG-UI] WebSocket error:', error);
        reject(error);
      };

      this.ws.onmessage = (event) => {
        this.handleMessage(event.data);
      };

      this.ws.onclose = () => {
        console.log('[AG-UI] Disconnected from agent');
        // Attempt reconnection
        setTimeout(() => this.connect(), 3000);
      };
    });
  }

  /**
   * Send message to agent
   */
  async sendMessage(content: string, context?: Record<string, any>): Promise<void> {
    if (!this.ws || this.ws.readyState !== WebSocket.OPEN) {
      throw new Error('WebSocket not connected');
    }

    const message = {
      type: 'user_message',
      content,
      context,
      agentId: this.agentId,
      timestamp: Date.now()
    };

    this.ws.send(JSON.stringify(message));
  }

  /**
   * Update agent state
   */
  async updateState(state: Record<string, any>): Promise<void> {
    this.currentState = { ...this.currentState, ...state };

    if (!this.ws || this.ws.readyState !== WebSocket.OPEN) {
      return;
    }

    const message = {
      type: 'state_update',
      state: this.currentState,
      agentId: this.agentId,
      timestamp: Date.now()
    };

    this.ws.send(JSON.stringify(message));
  }

  /**
   * Get current agent state
   */
  getState(): Record<string, any> {
    return { ...this.currentState };
  }

  /**
   * Get message history
   */
  getMessages(): string[] {
    return [...this.messageBuffer];
  }

  /**
   * Handle incoming WebSocket message
   */
  private handleMessage(data: string): void {
    try {
      const event: AGUIEvent = JSON.parse(data);

      // Emit to global event bus
      globalEventBus.emit(event);

      // Handle specific events
      switch (event.type) {
        case 'TEXT_MESSAGE_CHUNK':
          this.messageBuffer.push(event.delta);
          break;

        case 'STATE_SNAPSHOT':
          this.currentState = event.state;
          break;

        case 'TOOL_CALL_START':
          console.log(`[AG-UI] Tool call: ${event.tool}`, event.args);
          break;

        case 'RUN_COMPLETED':
          console.log(`[AG-UI] Run completed: ${event.runId}`);
          break;
      }
    } catch (error) {
      console.error('[AG-UI] Failed to parse message:', error);
    }
  }

  /**
   * Disconnect from agent
   */
  async disconnect(): Promise<void> {
    if (this.ws) {
      this.ws.close();
      this.ws = null;
    }
  }
}
```

---

### Day 2: Core Hooks (8 hours)

#### **Task 2.1: useAgent Hook (4h)**

Create `packages/client/src/hooks/useAgent.ts`:

```typescript
import { useEffect, useReducer, useRef } from 'react';
import { GenerativeUIAgent } from '../adapters/ag-ui-adapter';
import { globalEventBus } from '../protocol/event-bus';
import { AGUIEvent } from '../protocol/ag-ui-types';

export interface UseAgentProps {
  agentId: string;
  endpoint?: string;
  apiKey?: string;
  autoConnect?: boolean;
}

export interface UseAgentReturn {
  // Connection state
  isConnected: boolean;
  isLoading: boolean;
  error: Error | null;

  // Agent interaction
  run: (message: string, context?: Record<string, any>) => Promise<void>;
  stop: () => void;

  // Message state
  visibleMessages: Array<{ role: 'user' | 'assistant'; content: string }>;
  isRunning: boolean;

  // State management
  state: Record<string, any>;
  setState: (state: Record<string, any>) => void;

  // Agent instance
  agent: GenerativeUIAgent | null;
}

export function useAgent({
  agentId,
  endpoint = 'http://localhost:8000',
  apiKey,
  autoConnect = true
}: UseAgentProps): UseAgentReturn {
  const agentRef = useRef<GenerativeUIAgent | null>(null);
  const [, forceUpdate] = useReducer((x) => x + 1, 0);

  const [state, setState] = useReducer(
    (prev: any, next: any) => ({ ...prev, ...next }),
    {
      isConnected: false,
      isLoading: false,
      error: null,
      visibleMessages: [],
      isRunning: false,
      agentState: {}
    }
  );

  // Initialize agent
  useEffect(() => {
    const agent = new GenerativeUIAgent({ agentId, endpoint, apiKey });
    agentRef.current = agent;

    if (autoConnect) {
      setState({ isLoading: true });
      agent.connect()
        .then(() => setState({ isConnected: true, isLoading: false }))
        .catch(error => setState({ error, isLoading: false }));
    }

    return () => {
      agent.disconnect();
    };
  }, [agentId, endpoint, apiKey, autoConnect]);

  // Subscribe to events
  useEffect(() => {
    const unsubscribe = globalEventBus.onAll((event: AGUIEvent) => {
      switch (event.type) {
        case 'TEXT_MESSAGE_CHUNK':
          // Update visible messages
          forceUpdate();
          break;

        case 'STATE_SNAPSHOT':
          setState({ agentState: event.state });
          break;

        case 'RUN_STARTED':
          setState({ isRunning: true });
          break;

        case 'RUN_COMPLETED':
          setState({ isRunning: false });
          break;

        case 'TOOL_CALL_START':
          console.log('[useAgent] Tool called:', event.tool);
          break;
      }
    });

    return unsubscribe;
  }, []);

  // Run agent
  const run = async (message: string, context?: Record<string, any>) => {
    if (!agentRef.current) {
      throw new Error('Agent not initialized');
    }

    setState({
      isRunning: true,
      visibleMessages: [...state.visibleMessages, { role: 'user', content: message }]
    });

    try {
      await agentRef.current.sendMessage(message, context);
    } catch (error) {
      setState({ error: error as Error, isRunning: false });
    }
  };

  // Stop agent
  const stop = () => {
    setState({ isRunning: false });
  };

  // Update agent state
  const updateState = (newState: Record<string, any>) => {
    if (agentRef.current) {
      agentRef.current.updateState(newState);
    }
  };

  return {
    isConnected: state.isConnected,
    isLoading: state.isLoading,
    error: state.error,
    run,
    stop,
    visibleMessages: state.visibleMessages,
    isRunning: state.isRunning,
    state: state.agentState,
    setState: updateState,
    agent: agentRef.current
  };
}
```

#### **Task 2.2: useCoAgent Hook (4h)**

Create `packages/client/src/hooks/useCoAgent.ts`:

```typescript
import { useEffect, useState, useCallback } from 'react';
import { useAgent } from './useAgent';

export interface UseCoAgentProps {
  agentId: string;
  endpoint?: string;
  initialState?: Record<string, any>;
}

export interface UseCoAgentReturn<T = Record<string, any>> {
  // State management
  state: T;
  setState: (state: Partial<T>) => void;

  // Connection status
  isConnected: boolean;
  isLoading: boolean;

  // Synchronization status
  lastSyncTime: number | null;
  isSyncing: boolean;
}

export function useCoAgent<T = Record<string, any>>({
  agentId,
  endpoint,
  initialState = {}
}: UseCoAgentProps): UseCoAgentReturn<T> {
  const { agent, isConnected, isLoading, state: agentState } = useAgent({
    agentId,
    endpoint,
    autoConnect: true
  });

  const [localState, setLocalState] = useState<T>(initialState as T);
  const [lastSyncTime, setLastSyncTime] = useState<number | null>(null);
  const [isSyncing, setIsSyncing] = useState(false);

  // Sync local state to agent
  const setState = useCallback((newState: Partial<T>) => {
    setLocalState(prev => ({ ...prev, ...newState }));

    if (agent) {
      setIsSyncing(true);
      agent.updateState(newState as Record<string, any>)
        .then(() => {
          setLastSyncTime(Date.now());
          setIsSyncing(false);
        })
        .catch(error => {
          console.error('[useCoAgent] Failed to sync state:', error);
          setIsSyncing(false);
        });
    }
  }, [agent]);

  // Sync agent state to local
  useEffect(() => {
    if (agentState && Object.keys(agentState).length > 0) {
      setLocalState(prev => ({ ...prev, ...agentState as T }));
      setLastSyncTime(Date.now());
    }
  }, [agentState]);

  return {
    state: localState,
    setState,
    isConnected,
    isLoading,
    lastSyncTime,
    isSyncing
  };
}
```

---

### Day 3: Tool Hooks (8 hours)

#### **Task 3.1: useFrontendTool Hook (4h)**

Create `packages/client/src/hooks/useFrontendTool.ts`:

```typescript
import { useEffect, useState } from 'react';
import { globalEventBus } from '../protocol/event-bus';
import { ToolCallStart, ToolCallResult, ToolCallError } from '../protocol/ag-ui-types';

export type ToolStatus = 'idle' | 'executing' | 'complete' | 'error';

export interface UseFrontendToolProps<TArgs = any, TResult = any> {
  name: string;
  render: (props: {
    status: ToolStatus;
    args: TArgs | null;
    result: TResult | null;
    error: string | null;
  }) => React.ReactNode;
  onExecute?: (args: TArgs) => Promise<TResult>;
}

export function useFrontendTool<TArgs = any, TResult = any>({
  name,
  render,
  onExecute
}: UseFrontendToolProps<TArgs, TResult>) {
  const [status, setStatus] = useState<ToolStatus>('idle');
  const [args, setArgs] = useState<TArgs | null>(null);
  const [result, setResult] = useState<TResult | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const unsubscribe = globalEventBus.onAll(async (event) => {
      switch (event.type) {
        case 'TOOL_CALL_START':
          if ((event as ToolCallStart).tool === name) {
            setStatus('executing');
            setArgs((event as ToolCallStart).args as TArgs);
            setError(null);

            // Execute tool if handler provided
            if (onExecute) {
              try {
                const toolResult = await onExecute((event as ToolCallStart).args as TArgs);
                setResult(toolResult);
                setStatus('complete');
              } catch (err) {
                setError(err instanceof Error ? err.message : String(err));
                setStatus('error');
              }
            }
          }
          break;

        case 'TOOL_CALL_RESULT':
          if ((event as ToolCallResult).toolCallId.includes(name)) {
            setResult((event as ToolCallResult).result as TResult);
            setStatus('complete');
          }
          break;

        case 'TOOL_CALL_ERROR':
          if ((event as ToolCallError).toolCallId.includes(name)) {
            setError((event as ToolCallError).error);
            setStatus('error');
          }
          break;
      }
    });

    return unsubscribe;
  }, [name, onExecute]);

  // Render tool UI based on status
  return render({ status, args, result, error });
}
```

---

### Day 4: Testing & Integration (8 hours)

#### **Task 4.1: Write Tests (4h)**

Create `packages/client/tests/ag-ui/useAgent.test.ts`:

```typescript
import { renderHook, waitFor } from '@testing-library/react';
import { describe, it, expect, vi } from 'vitest';
import { useAgent } from '../../src/hooks/useAgent';

describe('useAgent', () => {
  it('should initialize agent', async () => {
    const { result } = renderHook(() =>
      useAgent({ agentId: 'test', autoConnect: false })
    );

    expect(result.current.isConnected).toBe(false);
    expect(result.current.agent).not.toBeNull();
  });

  it('should send messages', async () => {
    const { result } = renderHook(() =>
      useAgent({ agentId: 'test', autoConnect: false })
    );

    await waitFor(() => {
      expect(result.current.agent).not.toBeNull();
    });

    // Mock WebSocket
    const mockSend = vi.fn();
    if (result.current.agent) {
      // @ts-ignore - Accessing private property for test
      result.current.agent.ws = { send: mockSend, readyState: WebSocket.OPEN };
    }

    await result.current.run('Create a button');

    expect(mockSend).toHaveBeenCalled();
    expect(result.current.visibleMessages).toHaveLength(1);
  });
});
```

#### **Task 4.2: Integration Example (4h)**

Create `packages/example-agent-chat/src/demo/AgentDemo.tsx`:

```typescript
import React from 'react';
import { useAgent, useCoAgent, useFrontendTool } from '@generative-ui/client';

export function AgentDemo() {
  const { run, visibleMessages, isRunning } = useAgent({
    agentId: 'demo',
    endpoint: 'http://localhost:8000'
  });

  const { state, setState } = useCoAgent<{ city: string; temperature?: number }>({
    agentId: 'demo',
    initialState: { city: 'San Francisco' }
  });

  // Frontend tool for weather
  const weatherUI = useFrontendTool({
    name: 'get_weather',
    render: ({ status, args, result }) => {
      if (status === 'executing') {
        return <div className="spinner">Getting weather for {args?.city}...</div>;
      }
      if (status === 'complete' && result) {
        return (
          <div className="weather-card">
            <h3>{result.city}</h3>
            <p>{result.temperature}°F</p>
            <p>{result.conditions}</p>
          </div>
        );
      }
      return null;
    }
  });

  return (
    <div className="agent-demo">
      <h1>AG-UI Agent Demo</h1>

      {/* Shared state */}
      <div className="state-panel">
        <h2>Shared State</h2>
        <input
          value={state.city}
          onChange={(e) => setState({ city: e.target.value })}
          placeholder="City"
        />
        {state.temperature && <p>Temperature: {state.temperature}°F</p>}
      </div>

      {/* Messages */}
      <div className="messages">
        {visibleMessages.map((msg, i) => (
          <div key={i} className={`message ${msg.role}`}>
            {msg.content}
          </div>
        ))}
      </div>

      {/* Frontend tool rendering */}
      {weatherUI}

      {/* Input */}
      <form onSubmit={(e) => {
        e.preventDefault();
        const input = e.currentTarget.elements.namedItem('message') as HTMLInputElement;
        run(input.value);
        input.value = '';
      }}>
        <input name="message" placeholder="Ask agent..." disabled={isRunning} />
        <button type="submit" disabled={isRunning}>
          {isRunning ? 'Running...' : 'Send'}
        </button>
      </form>
    </div>
  );
}
```

---

### Day 5: Documentation & Polish (8 hours)

#### **Task 5.1: Documentation (4h)**

Update `packages/client/README.md` with AG-UI examples.

#### **Task 5.2: Performance Testing (2h)**

- Test state sync latency (<100ms)
- Test message throughput (100+ msg/s)
- Test tool execution overhead

#### **Task 5.3: Polish & Bug Fixes (2h)**

---

## Success Criteria

After Week 1, you should have:

✅ AG-UI protocol types and event bus
✅ `useAgent` hook for agent connection
✅ `useCoAgent` hook for bidirectional state sync
✅ `useFrontendTool` hook for lifecycle-aware rendering
✅ Working demo application
✅ Comprehensive tests (80%+ coverage)
✅ Performance validation (<100ms sync, >100 msg/s)

---

## Next: Week 2 - Python SDK

See `AG_UI_INTEGRATION_WEEK2.md` for server-side AG-UI integration with FastAPI backend.

---

**Ready to start Week 1? Follow the tasks day-by-day!** 🚀
