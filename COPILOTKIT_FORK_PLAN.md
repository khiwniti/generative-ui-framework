# CopilotKit Fork Implementation Plan

## Executive Summary

This document outlines a comprehensive plan to adopt CopilotKit's proven patterns and architecture into our Generative UI Framework, creating a production-ready AI-native application framework.

**Timeline:** 4 weeks (160 hours)
**Goal:** Transform current prototype into CopilotKit-level production framework
**Strategy:** Incremental adoption of proven patterns while maintaining backward compatibility

---

## Phase 1: AG-UI Protocol & Event System (Week 1, 40 hours)

### 1.1 AG-UI Protocol Implementation (16h)

**Current State:** Basic WebSocket with custom messages
**Target State:** Standard AG-UI protocol with structured event types

**Implementation:**

```typescript
// packages/client/src/protocol/ag-ui-events.ts
export type AGUIEvent =
  // Message Lifecycle
  | { type: "TEXT_MESSAGE_START"; messageId: string; role: "user" | "assistant" }
  | { type: "TEXT_MESSAGE_END"; messageId: string; content: string }
  | { type: "TEXT_MESSAGE_CHUNK"; messageId: string; delta: string }

  // Tool Execution Lifecycle
  | { type: "TOOL_CALL_START"; toolCallId: string; tool: string; args: any }
  | { type: "TOOL_CALL_END"; toolCallId: string; result: any }
  | { type: "TOOL_CALL_PROGRESS"; toolCallId: string; phase: ExecutionPhase }

  // State Synchronization
  | { type: "STATE_SNAPSHOT"; state: Record<string, any>; timestamp: number }
  | { type: "STATE_UPDATE"; key: string; value: any; source: "agent" | "ui" }

  // Component Lifecycle
  | { type: "COMPONENT_CREATE"; componentId: string; schema: ComponentSchema }
  | { type: "COMPONENT_UPDATE"; componentId: string; updates: Partial<ComponentSchema> }
  | { type: "COMPONENT_DELETE"; componentId: string }

  // Execution Lifecycle
  | { type: "RUN_STARTED"; runId: string; agentId: string }
  | { type: "RUN_FINISHED"; runId: string; status: "success" | "error" }
  | { type: "RUN_ERROR"; runId: string; error: Error };

// Event router
export class AGUIEventRouter {
  private handlers: Map<string, Set<EventHandler>> = new Map();

  subscribe(eventType: string, handler: EventHandler): () => void;
  emit(event: AGUIEvent): void;
  emitTyped<T extends AGUIEvent>(event: T): void;
}
```

**Files to Create:**
- `packages/client/src/protocol/ag-ui-events.ts` (event types)
- `packages/client/src/protocol/event-router.ts` (routing logic)
- `packages/server/src/protocol/ag_ui_events.py` (Python equivalent)
- `packages/server/src/protocol/event_emitter.py` (server-side events)

**Integration Points:**
- Replace current WebSocket messages with AG-UI events
- Update StateManager to emit STATE_UPDATE/STATE_SNAPSHOT
- Modify ComponentRegistry to emit lifecycle events

### 1.2 GraphQL Streaming Layer (12h)

**Target:** Replace REST endpoints with GraphQL streaming API

```typescript
// packages/server/src/graphql/schema.ts
import { gql } from 'graphql-tag';

export const typeDefs = gql`
  type Subscription {
    copilotRequest(
      sessionId: ID!
      message: String!
      agentId: String
    ): CopilotResponse! @stream
  }

  type CopilotResponse {
    messages: [Message!]! @stream
    state: AgentState! @stream
    components: [Component!]! @stream
    toolCalls: [ToolCall!]! @stream
  }

  type Message {
    id: ID!
    role: Role!
    content: String!
    timestamp: DateTime!
  }

  type AgentState {
    data: JSON!
    version: Int!
  }

  type Component {
    id: ID!
    type: String!
    props: JSON!
    children: [Component!]
  }

  type ToolCall {
    id: ID!
    tool: String!
    args: JSON!
    result: JSON
    status: ToolCallStatus!
  }

  enum ToolCallStatus {
    IN_PROGRESS
    EXECUTING
    COMPLETE
    ERROR
  }
`;
```

**Files to Create:**
- `packages/server/src/graphql/schema.ts`
- `packages/server/src/graphql/resolvers.ts`
- `packages/server/src/graphql/streaming.ts` (streaming resolver utilities)
- `packages/client/src/graphql/client.ts` (GraphQL client with @stream support)

**Libraries to Add:**
- `graphql` (core)
- `@graphql-tools/schema` (schema building)
- `graphql-ws` (WebSocket transport)
- `@apollo/client` (frontend - optional, can use urql)

### 1.3 Event Bus Architecture (12h)

**Target:** Centralized event system for pub/sub across layers

```typescript
// packages/server/src/core/event_bus.py
from typing import Dict, Callable, List, Any
from enum import Enum
import asyncio

class EventType(Enum):
    MESSAGE_START = "message.start"
    MESSAGE_END = "message.end"
    TOOL_CALL_START = "tool.call.start"
    TOOL_CALL_END = "tool.call.end"
    STATE_UPDATE = "state.update"
    COMPONENT_CREATE = "component.create"
    COMPONENT_UPDATE = "component.update"
    RUN_STARTED = "run.started"
    RUN_FINISHED = "run.finished"

class EventBus:
    def __init__(self):
        self._handlers: Dict[EventType, List[Callable]] = {}
        self._middleware: List[Callable] = []

    def subscribe(self, event_type: EventType, handler: Callable) -> Callable:
        """Subscribe to event with handler function"""
        if event_type not in self._handlers:
            self._handlers[event_type] = []
        self._handlers[event_type].append(handler)

        # Return unsubscribe function
        def unsubscribe():
            self._handlers[event_type].remove(handler)
        return unsubscribe

    async def emit(self, event_type: EventType, data: Any) -> None:
        """Emit event to all subscribers"""
        # Run middleware first
        for middleware in self._middleware:
            data = await middleware(event_type, data)

        # Notify handlers
        handlers = self._handlers.get(event_type, [])
        await asyncio.gather(*[handler(data) for handler in handlers])

    def use_middleware(self, middleware: Callable) -> None:
        """Add middleware for event processing"""
        self._middleware.append(middleware)

# Global event bus instance
event_bus = EventBus()
```

**Integration:**
- Connect WebSocket broadcasts to event bus
- Emit events from StateManager, ComponentRegistry, AgentSessionManager
- Subscribe to events in WebSocketManager for client broadcasts

---

## Phase 2: React Hooks & CoAgents Pattern (Week 2, 40 hours)

### 2.1 Core Hooks Implementation (20h)

**Target:** Match CopilotKit's hook API

#### useAgent Hook (v2 pattern)

```typescript
// packages/client/src/hooks/useAgent.ts
import { useState, useEffect, useCallback } from 'react';
import { useWebSocket } from '../websocket/useWebSocket';

export interface UseAgentOptions {
  agentId: string;
  initialState?: Record<string, any>;
  onStateChange?: (state: Record<string, any>) => void;
}

export interface UseAgentReturn {
  // State
  agent: {
    state: Record<string, any>;
    setState: (updates: Record<string, any>) => void;
    messages: Message[];
    addMessage: (message: Omit<Message, 'id' | 'timestamp'>) => void;
  };

  // Messages with streaming
  visibleMessages: Message[];

  // Execution control
  isRunning: boolean;
  run: (message: string) => Promise<void>;
  stop: () => void;

  // Status
  error: Error | null;
}

export function useAgent(options: UseAgentOptions): UseAgentReturn {
  const { agentId, initialState = {}, onStateChange } = options;

  const [state, setState] = useState(initialState);
  const [messages, setMessages] = useState<Message[]>([]);
  const [visibleMessages, setVisibleMessages] = useState<Message[]>([]);
  const [isRunning, setIsRunning] = useState(false);
  const [error, setError] = useState<Error | null>(null);

  const { sendMessage, subscribe } = useWebSocket();

  // Subscribe to state updates
  useEffect(() => {
    const unsubscribe = subscribe('STATE_SNAPSHOT', (event) => {
      if (event.agentId === agentId) {
        setState(event.state);
        onStateChange?.(event.state);
      }
    });
    return unsubscribe;
  }, [agentId, subscribe, onStateChange]);

  // Subscribe to message chunks (streaming)
  useEffect(() => {
    const unsubscribe = subscribe('TEXT_MESSAGE_CHUNK', (event) => {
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
    return unsubscribe;
  }, [subscribe]);

  const run = useCallback(async (message: string) => {
    setIsRunning(true);
    setError(null);

    try {
      await sendMessage({
        type: 'TEXT_MESSAGE_START',
        agentId,
        message
      });
    } catch (err) {
      setError(err as Error);
    } finally {
      setIsRunning(false);
    }
  }, [agentId, sendMessage]);

  const stop = useCallback(() => {
    sendMessage({
      type: 'RUN_STOP',
      agentId
    });
    setIsRunning(false);
  }, [agentId, sendMessage]);

  return {
    agent: {
      state,
      setState: (updates) => {
        setState(prev => ({ ...prev, ...updates }));
        sendMessage({
          type: 'STATE_UPDATE',
          agentId,
          updates
        });
      },
      messages,
      addMessage: (message) => {
        const newMessage = {
          ...message,
          id: crypto.randomUUID(),
          timestamp: new Date()
        };
        setMessages(prev => [...prev, newMessage]);
      }
    },
    visibleMessages,
    isRunning,
    run,
    stop,
    error
  };
}
```

#### useCoAgent Hook (Bidirectional State)

```typescript
// packages/client/src/hooks/useCoAgent.ts
export interface UseCoAgentReturn<T = Record<string, any>> {
  state: T;
  setState: (updates: Partial<T>) => void;
  isLoading: boolean;
  error: Error | null;
}

export function useCoAgent<T = Record<string, any>>(
  agentName: string
): UseCoAgentReturn<T> {
  const [state, setLocalState] = useState<T>({} as T);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<Error | null>(null);

  const { subscribe, sendMessage } = useWebSocket();

  // Subscribe to agent state
  useEffect(() => {
    const unsubscribe = subscribe('STATE_SNAPSHOT', (event) => {
      if (event.source === agentName) {
        setLocalState(event.state);
        setIsLoading(false);
      }
    });

    // Request initial state
    sendMessage({
      type: 'STATE_GET',
      agentName
    });

    return unsubscribe;
  }, [agentName, subscribe]);

  const setState = useCallback((updates: Partial<T>) => {
    // Optimistic update
    setLocalState(prev => ({ ...prev, ...updates }));

    // Sync to agent
    sendMessage({
      type: 'STATE_UPDATE',
      agentName,
      updates
    });
  }, [agentName, sendMessage]);

  return { state, setState, isLoading, error };
}
```

#### useFrontendTool Hook (Lifecycle-Aware)

```typescript
// packages/client/src/hooks/useFrontendTool.ts
export type ToolStatus = "inProgress" | "executing" | "complete" | "error";

export interface ToolRenderContext<TArgs = any, TResult = any> {
  status: ToolStatus;
  args?: TArgs;
  result?: TResult;
  error?: Error;
}

export interface UseFrontendToolOptions<TArgs = any, TResult = any> {
  name: string;
  description: string;
  parameters: z.ZodSchema<TArgs>;
  handler: (args: TArgs) => Promise<TResult>;
  render: (context: ToolRenderContext<TArgs, TResult>) => React.ReactNode;
}

export function useFrontendTool<TArgs = any, TResult = any>(
  options: UseFrontendToolOptions<TArgs, TResult>
): void {
  const { name, description, parameters, handler, render } = options;
  const { registerTool } = useToolRegistry();

  useEffect(() => {
    registerTool({
      name,
      description,
      parameters: zodToJsonSchema(parameters),
      location: "frontend",
      handler: async (args: TArgs) => {
        try {
          const result = await handler(args);
          return result;
        } catch (error) {
          throw error;
        }
      },
      render
    });
  }, [name, description, parameters, handler, render, registerTool]);
}
```

#### useCopilotAction Hook

```typescript
// packages/client/src/hooks/useCopilotAction.ts
export interface CopilotActionParameter {
  name: string;
  type: string;
  description?: string;
  required?: boolean;
}

export interface UseCopilotActionOptions {
  name: string;
  description: string;
  parameters: CopilotActionParameter[];
  handler: (args: Record<string, any>) => Promise<any>;
  render?: string | ((context: any) => React.ReactNode);
}

export function useCopilotAction(options: UseCopilotActionOptions): void {
  const { name, description, parameters, handler, render } = options;
  const { registerAction } = useActionRegistry();

  useEffect(() => {
    registerAction({
      name,
      description,
      parameters,
      handler,
      render: typeof render === 'string'
        ? () => <span>{render}</span>
        : render
    });
  }, [name, description, parameters, handler, render, registerAction]);
}
```

#### useCopilotReadable Hook

```typescript
// packages/client/src/hooks/useCopilotReadable.ts
export interface UseCopilotReadableOptions {
  description: string;
  value: any;
  convert?: (value: any) => string;
}

export function useCopilotReadable(options: UseCopilotReadableOptions): void {
  const { description, value, convert } = options;
  const { addContext } = useAgentContext();

  useEffect(() => {
    const contextValue = convert ? convert(value) : JSON.stringify(value);
    addContext({
      description,
      value: contextValue
    });
  }, [description, value, convert, addContext]);
}
```

**Files to Create:**
- `packages/client/src/hooks/useAgent.ts`
- `packages/client/src/hooks/useCoAgent.ts`
- `packages/client/src/hooks/useFrontendTool.ts`
- `packages/client/src/hooks/useCopilotAction.ts`
- `packages/client/src/hooks/useCopilotReadable.ts`
- `packages/client/src/hooks/useCopilotChat.ts`
- `packages/client/src/hooks/useCoAgentStateRender.ts`

### 2.2 Tool Registry System (12h)

**Target:** Centralized tool management with automatic LLM integration

```typescript
// packages/client/src/tools/ToolRegistry.ts
export interface ToolDefinition {
  name: string;
  description: string;
  parameters: JSONSchema;
  location: "frontend" | "backend" | "remote";
  handler: (args: any) => Promise<any>;
  render?: (context: ToolRenderContext) => React.ReactNode;
}

export class ToolRegistry {
  private tools: Map<string, ToolDefinition> = new Map();
  private activeExecutions: Map<string, ToolExecution> = new Map();

  register(tool: ToolDefinition): () => void {
    this.tools.set(tool.name, tool);
    return () => this.tools.delete(tool.name);
  }

  async execute(
    toolName: string,
    args: any,
    toolCallId: string
  ): Promise<any> {
    const tool = this.tools.get(toolName);
    if (!tool) throw new Error(`Tool not found: ${toolName}`);

    // Create execution context
    const execution: ToolExecution = {
      toolCallId,
      tool: toolName,
      args,
      status: "inProgress",
      startTime: Date.now()
    };
    this.activeExecutions.set(toolCallId, execution);

    try {
      // Emit start event
      eventBus.emit('TOOL_CALL_START', { toolCallId, tool: toolName, args });

      // Execute
      execution.status = "executing";
      const result = await tool.handler(args);

      // Complete
      execution.status = "complete";
      execution.result = result;
      execution.endTime = Date.now();

      // Emit end event
      eventBus.emit('TOOL_CALL_END', { toolCallId, result });

      return result;
    } catch (error) {
      execution.status = "error";
      execution.error = error;
      execution.endTime = Date.now();
      throw error;
    }
  }

  getExecution(toolCallId: string): ToolExecution | undefined {
    return this.activeExecutions.get(toolCallId);
  }

  toOpenAIFunctions(): OpenAIFunction[] {
    return Array.from(this.tools.values()).map(tool => ({
      name: tool.name,
      description: tool.description,
      parameters: tool.parameters
    }));
  }
}
```

### 2.3 CoAgents State Sync Implementation (8h)

**Target:** Real-time bidirectional state sync with <100ms latency

```python
# packages/server/src/core/coagent_state.py
from typing import Dict, Any, Optional, Callable
import asyncio
import time

class CoAgentState:
    """Bidirectional state synchronization between agent and UI"""

    def __init__(self, agent_name: str, redis_client=None):
        self.agent_name = agent_name
        self.redis = redis_client
        self._state: Dict[str, Any] = {}
        self._version = 0
        self._subscribers: List[Callable] = []
        self._lock = asyncio.Lock()

    async def get(self, key: Optional[str] = None) -> Any:
        """Get state value or entire state"""
        async with self._lock:
            if key is None:
                return self._state.copy()
            return self._state.get(key)

    async def set(self, updates: Dict[str, Any], source: str = "agent") -> None:
        """Update state and broadcast to subscribers"""
        async with self._lock:
            self._state.update(updates)
            self._version += 1

            # Persist to Redis
            if self.redis:
                await self.redis.hset(
                    f"coagent:{self.agent_name}",
                    mapping={
                        "state": json.dumps(self._state),
                        "version": self._version,
                        "updated_at": time.time()
                    }
                )

            # Broadcast snapshot
            await self._broadcast_snapshot(source)

    async def _broadcast_snapshot(self, source: str) -> None:
        """Emit STATE_SNAPSHOT event to all subscribers"""
        snapshot = {
            "type": "STATE_SNAPSHOT",
            "agent_name": self.agent_name,
            "state": self._state,
            "version": self._version,
            "source": source,
            "timestamp": time.time()
        }

        # Notify all subscribers
        await asyncio.gather(*[
            subscriber(snapshot) for subscriber in self._subscribers
        ])

    def subscribe(self, callback: Callable) -> Callable:
        """Subscribe to state changes"""
        self._subscribers.append(callback)
        return lambda: self._subscribers.remove(callback)
```

---

## Phase 3: Generative UI Patterns (Week 3, 40 hours)

### 3.1 Three-Tier Pattern System (16h)

**Implementation:**

```typescript
// packages/client/src/generative-ui/patterns.ts

// Pattern 1: Static Generative UI
export interface StaticGenerativeUIConfig {
  pattern: "static";
  components: Map<string, React.ComponentType<any>>;
}

// Pattern 2: Declarative Generative UI
export interface DeclarativeGenerativeUIConfig {
  pattern: "declarative";
  schemas: Map<string, ComponentSchema>;
  renderers: Map<string, ComponentRenderer>;
  validator: SchemaValidator;
}

// Pattern 3: Open-ended Generative UI
export interface OpenEndedGenerativeUIConfig {
  pattern: "open-ended";
  sandbox: CodeSandbox;
  securityPolicy: SecurityPolicy;
}

export type GenerativeUIConfig =
  | StaticGenerativeUIConfig
  | DeclarativeGenerativeUIConfig
  | OpenEndedGenerativeUIConfig;

// Pattern Manager
export class GenerativeUIManager {
  private currentPattern: GenerativeUIConfig;

  constructor(config: GenerativeUIConfig) {
    this.currentPattern = config;
  }

  async renderComponent(spec: ComponentSpec): Promise<React.ReactNode> {
    switch (this.currentPattern.pattern) {
      case "static":
        return this.renderStatic(spec);
      case "declarative":
        return this.renderDeclarative(spec);
      case "open-ended":
        return this.renderOpenEnded(spec);
    }
  }

  private renderStatic(spec: ComponentSpec): React.ReactNode {
    const Component = this.currentPattern.components.get(spec.type);
    if (!Component) throw new Error(`Unknown component: ${spec.type}`);
    return <Component {...spec.props} />;
  }

  private renderDeclarative(spec: ComponentSpec): React.ReactNode {
    // Validate schema
    const schema = this.currentPattern.schemas.get(spec.type);
    if (!schema) throw new Error(`Unknown schema: ${spec.type}`);

    const validated = this.currentPattern.validator.validate(spec, schema);

    // Render with renderer
    const renderer = this.currentPattern.renderers.get(spec.type);
    return renderer(validated);
  }

  private renderOpenEnded(spec: ComponentSpec): React.ReactNode {
    // Execute in sandbox
    return this.currentPattern.sandbox.execute(spec.code);
  }
}
```

**Pattern 1: Static Components**

```typescript
// Example: Weather card (pre-built)
useFrontendTool({
  name: "show_weather",
  description: "Display weather information",
  parameters: z.object({
    location: z.string(),
    temp: z.number(),
    condition: z.string()
  }),
  handler: async ({ location }) => {
    return await fetchWeather(location);
  },
  render: ({ status, result }) => {
    if (status === "complete") {
      return <WeatherCard data={result} />;
    }
    return <Skeleton />;
  }
});
```

**Pattern 2: Declarative Schema**

```typescript
// Schema definition
const cardSchema = z.object({
  type: z.literal("card"),
  title: z.string(),
  content: z.record(z.any()),
  actions: z.array(z.object({
    label: z.string(),
    action: z.string()
  }))
});

// Agent returns:
{
  type: "card",
  title: "Weather Update",
  content: { temp: 72, condition: "sunny" },
  actions: [{ label: "Refresh", action: "refresh_weather" }]
}

// Frontend renders with schema validation:
<Card>
  <CardTitle>{schema.title}</CardTitle>
  <CardContent>{renderContent(schema.content)}</CardContent>
  <CardActions>{renderActions(schema.actions)}</CardActions>
</Card>
```

**Pattern 3: Open-Ended (Future)**

```typescript
// Sandboxed code execution
const sandbox = new CodeSandbox({
  timeout: 5000,
  memoryLimit: "50MB",
  allowedAPIs: ["React", "ReactDOM"]
});

// Agent returns JSX code
const code = `
  export default function WeatherWidget({ data }) {
    return (
      <div className="weather-widget">
        <h3>{data.location}</h3>
        <p>{data.temp}°F - {data.condition}</p>
      </div>
    );
  }
`;

// Sandbox executes and returns component
const Component = await sandbox.execute(code);
```

### 3.2 Component Schema System (12h)

**Target:** Type-safe component schemas with runtime validation

```typescript
// packages/client/src/schemas/component-schemas.ts
import { z } from 'zod';

// Base component schema
export const baseComponentSchema = z.object({
  id: z.string().uuid(),
  type: z.string(),
  props: z.record(z.any()),
  children: z.array(z.lazy(() => baseComponentSchema)).optional()
});

// Specific component schemas
export const buttonSchema = baseComponentSchema.extend({
  type: z.literal("button"),
  props: z.object({
    label: z.string(),
    variant: z.enum(["primary", "secondary", "outline"]).optional(),
    size: z.enum(["sm", "md", "lg"]).optional(),
    disabled: z.boolean().optional(),
    onClick: z.string().optional() // Action name
  })
});

export const inputSchema = baseComponentSchema.extend({
  type: z.literal("input"),
  props: z.object({
    name: z.string(),
    type: z.enum(["text", "email", "password", "number"]).optional(),
    placeholder: z.string().optional(),
    required: z.boolean().optional(),
    value: z.string().optional()
  })
});

export const formSchema = baseComponentSchema.extend({
  type: z.literal("form"),
  props: z.object({
    onSubmit: z.string(), // Action name
    method: z.enum(["get", "post"]).optional()
  }),
  children: z.array(z.union([inputSchema, buttonSchema]))
});

// Schema registry
export const componentSchemas = {
  button: buttonSchema,
  input: inputSchema,
  form: formSchema,
  card: cardSchema,
  // ... more schemas
};

// Validator
export function validateComponentSchema(
  component: unknown
): z.infer<typeof baseComponentSchema> {
  const parsed = baseComponentSchema.parse(component);
  const specificSchema = componentSchemas[parsed.type];

  if (specificSchema) {
    return specificSchema.parse(component);
  }

  return parsed;
}
```

### 3.3 Lifecycle-Aware Rendering (12h)

**Target:** Three-phase rendering with smooth transitions

```typescript
// packages/client/src/components/LifecycleRenderer.tsx
export interface LifecycleRenderProps {
  toolCallId: string;
  render: (context: ToolRenderContext) => React.ReactNode;
}

export function LifecycleRenderer({ toolCallId, render }: LifecycleRenderProps) {
  const [context, setContext] = useState<ToolRenderContext>({
    status: "inProgress"
  });

  const { subscribe } = useWebSocket();

  useEffect(() => {
    // Subscribe to tool lifecycle events
    const unsubscribes = [
      subscribe('TOOL_CALL_START', (event) => {
        if (event.toolCallId === toolCallId) {
          setContext({
            status: "inProgress",
            args: event.args
          });
        }
      }),

      subscribe('TOOL_CALL_PROGRESS', (event) => {
        if (event.toolCallId === toolCallId) {
          setContext(prev => ({
            ...prev,
            status: "executing"
          }));
        }
      }),

      subscribe('TOOL_CALL_END', (event) => {
        if (event.toolCallId === toolCallId) {
          setContext(prev => ({
            ...prev,
            status: "complete",
            result: event.result
          }));
        }
      }),

      subscribe('TOOL_CALL_ERROR', (event) => {
        if (event.toolCallId === toolCallId) {
          setContext(prev => ({
            ...prev,
            status: "error",
            error: event.error
          }));
        }
      })
    ];

    return () => unsubscribes.forEach(unsub => unsub());
  }, [toolCallId, subscribe]);

  // Render with smooth transitions
  return (
    <AnimatePresence mode="wait">
      <motion.div
        key={context.status}
        initial={{ opacity: 0, y: 10 }}
        animate={{ opacity: 1, y: 0 }}
        exit={{ opacity: 0, y: -10 }}
        transition={{ duration: 0.2 }}
      >
        {render(context)}
      </motion.div>
    </AnimatePresence>
  );
}
```

---

## Phase 4: Python SDK & Multi-Language Support (Week 4, 40 hours)

### 4.1 Python SDK Core (16h)

**Target:** FastAPI integration matching CopilotKit's Python SDK

```python
# packages/python-sdk/src/copilotkit_fork/__init__.py
from .runtime import GenerativeUIEndpoint
from .agents import BaseAgent, LangGraphAgent, CrewAIAgent
from .integrations.fastapi import add_fastapi_endpoint
from .integrations.flask import add_flask_endpoint
from .state import CoAgentState
from .tools import Tool, tool

__all__ = [
    "GenerativeUIEndpoint",
    "BaseAgent",
    "LangGraphAgent",
    "CrewAIAgent",
    "add_fastapi_endpoint",
    "add_flask_endpoint",
    "CoAgentState",
    "Tool",
    "tool"
]
```

**Core Components:**

```python
# packages/python-sdk/src/copilotkit_fork/runtime.py
from typing import List, Dict, Any
from fastapi import WebSocket
import asyncio

class GenerativeUIEndpoint:
    """Remote execution endpoint for agents"""

    def __init__(self, agents: List[BaseAgent]):
        self.agents = {agent.name: agent for agent in agents}
        self.active_runs: Dict[str, AgentRun] = {}

    async def handle_request(self, request: Dict[str, Any]) -> AsyncGenerator:
        """Handle AG-UI protocol request"""
        agent_id = request.get("agentId")
        message = request.get("message")
        session_id = request.get("sessionId")

        agent = self.agents.get(agent_id)
        if not agent:
            yield {"type": "RUN_ERROR", "error": f"Agent not found: {agent_id}"}
            return

        # Create run
        run = AgentRun(
            run_id=str(uuid.uuid4()),
            agent_id=agent_id,
            session_id=session_id
        )
        self.active_runs[run.run_id] = run

        # Emit start event
        yield {
            "type": "RUN_STARTED",
            "runId": run.run_id,
            "agentId": agent_id
        }

        try:
            # Stream agent execution
            async for event in agent.run(message, session_id):
                yield event

            # Emit finish event
            yield {
                "type": "RUN_FINISHED",
                "runId": run.run_id,
                "status": "success"
            }
        except Exception as e:
            yield {
                "type": "RUN_ERROR",
                "runId": run.run_id,
                "error": str(e)
            }
        finally:
            del self.active_runs[run.run_id]
```

**FastAPI Integration:**

```python
# packages/python-sdk/src/copilotkit_fork/integrations/fastapi.py
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from typing import Dict, Any
import json

def add_fastapi_endpoint(
    app: FastAPI,
    endpoint: GenerativeUIEndpoint,
    path: str = "/copilotkit"
) -> None:
    """Add GenerativeUI WebSocket endpoint to FastAPI app"""

    @app.websocket(path)
    async def copilotkit_endpoint(websocket: WebSocket):
        await websocket.accept()

        try:
            while True:
                # Receive request
                data = await websocket.receive_text()
                request = json.loads(data)

                # Handle request and stream response
                async for event in endpoint.handle_request(request):
                    await websocket.send_json(event)

        except WebSocketDisconnect:
            pass
        except Exception as e:
            await websocket.send_json({
                "type": "ERROR",
                "error": str(e)
            })
        finally:
            await websocket.close()
```

### 4.2 LangGraph Agent Integration (12h)

**Target:** Deep LangGraph integration with state streaming

```python
# packages/python-sdk/src/copilotkit_fork/agents/langgraph.py
from langgraph.graph import StateGraph, CompiledStateGraph
from typing import AsyncGenerator, Dict, Any

class LangGraphAgent(BaseAgent):
    """Agent powered by LangGraph workflow"""

    def __init__(
        self,
        name: str,
        description: str,
        agent_graph: CompiledStateGraph,
        state_manager: CoAgentState
    ):
        super().__init__(name, description)
        self.graph = agent_graph
        self.state_manager = state_manager

    async def run(
        self,
        message: str,
        session_id: str
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """Execute LangGraph workflow with state streaming"""

        # Initialize input
        input_data = {
            "messages": [{"role": "user", "content": message}],
            "session_id": session_id
        }

        # Stream graph execution
        async for event in self.graph.astream_events(input_data, version="v1"):
            event_type = event.get("event")

            # Handle different event types
            if event_type == "on_chat_model_stream":
                # Stream message chunks
                chunk = event["data"]["chunk"]
                yield {
                    "type": "TEXT_MESSAGE_CHUNK",
                    "messageId": event["run_id"],
                    "delta": chunk.content
                }

            elif event_type == "on_tool_start":
                # Tool execution started
                yield {
                    "type": "TOOL_CALL_START",
                    "toolCallId": event["run_id"],
                    "tool": event["name"],
                    "args": event["data"]["input"]
                }

            elif event_type == "on_tool_end":
                # Tool execution finished
                yield {
                    "type": "TOOL_CALL_END",
                    "toolCallId": event["run_id"],
                    "result": event["data"]["output"]
                }

            elif event_type == "on_chain_end":
                # Node finished, check for state updates
                if "state" in event["data"]:
                    state = event["data"]["state"]
                    await self.state_manager.set(state, source="agent")

                    # Broadcast state snapshot
                    yield {
                        "type": "STATE_SNAPSHOT",
                        "state": state,
                        "version": self.state_manager._version
                    }
```

### 4.3 Remote Execution Protocol (12h)

**Target:** HTTP/WebSocket protocol for remote agents

```typescript
// packages/server/src/integrations/remote_agent.ts
export class RemoteAgentClient {
  private endpoint: string;
  private ws: WebSocket | null = null;

  constructor(endpoint: string) {
    this.endpoint = endpoint;
  }

  async connect(): Promise<void> {
    return new Promise((resolve, reject) => {
      this.ws = new WebSocket(this.endpoint);

      this.ws.onopen = () => resolve();
      this.ws.onerror = (error) => reject(error);
    });
  }

  async *run(
    agentId: string,
    message: string,
    sessionId: string
  ): AsyncGenerator<AGUIEvent> {
    if (!this.ws) await this.connect();

    // Send request
    this.ws!.send(JSON.stringify({
      agentId,
      message,
      sessionId
    }));

    // Stream events
    const eventQueue: AGUIEvent[] = [];
    let resolveNext: ((event: AGUIEvent) => void) | null = null;

    this.ws!.onmessage = (event) => {
      const data = JSON.parse(event.data);

      if (resolveNext) {
        resolveNext(data);
        resolveNext = null;
      } else {
        eventQueue.push(data);
      }
    };

    while (true) {
      let event: AGUIEvent;

      if (eventQueue.length > 0) {
        event = eventQueue.shift()!;
      } else {
        event = await new Promise<AGUIEvent>((resolve) => {
          resolveNext = resolve;
        });
      }

      yield event;

      // Stop on finish/error
      if (event.type === "RUN_FINISHED" || event.type === "RUN_ERROR") {
        break;
      }
    }
  }
}
```

---

## Integration Roadmap

### Week 1: Foundation
- [ ] AG-UI protocol event types
- [ ] Event bus architecture
- [ ] GraphQL schema + resolvers
- [ ] Update WebSocket to use AG-UI events

### Week 2: React Hooks
- [ ] `useAgent` hook
- [ ] `useCoAgent` hook with bidirectional sync
- [ ] `useFrontendTool` with lifecycle rendering
- [ ] `useCopilotAction` + `useCopilotReadable`
- [ ] Tool registry system

### Week 3: Generative UI
- [ ] Three-tier pattern system
- [ ] Component schema system with validation
- [ ] Lifecycle-aware renderer component
- [ ] Security layer (XSS, injection prevention)

### Week 4: Python SDK
- [ ] Core runtime + endpoint
- [ ] FastAPI integration
- [ ] LangGraph agent adapter
- [ ] Remote execution protocol
- [ ] Documentation + examples

---

## Success Metrics

**Performance:**
- State sync latency: <100ms (p95)
- Message streaming: <50ms first token
- Component rendering: <200ms (p95)
- WebSocket reconnection: <2s

**Feature Completeness:**
- ✅ 7/7 core hooks implemented
- ✅ AG-UI protocol compliance
- ✅ Multi-language support (TypeScript + Python)
- ✅ Three generative UI patterns
- ✅ Production-grade security

**Developer Experience:**
- One-line state sync: `const { state } = useCoAgent("agent")`
- Lifecycle-aware rendering: automatic phase transitions
- Type safety: Full TypeScript + Zod validation
- Documentation: Complete API reference + examples

---

## Documentation Deliverables

1. **MIGRATION_GUIDE.md** - Upgrade from v0.1.0 to v1.0.0
2. **AG_UI_PROTOCOL.md** - Event specification
3. **HOOKS_API_REFERENCE.md** - Complete hooks documentation
4. **GENERATIVE_UI_PATTERNS.md** - Pattern usage guide
5. **PYTHON_SDK_GUIDE.md** - Python integration
6. **EXAMPLES/** - 10+ example applications

---

## Risk Mitigation

**Breaking Changes:**
- Maintain backward compatibility wrapper for v0.1.0 API
- Deprecation warnings for 2 versions before removal
- Migration scripts for automated upgrade

**Performance:**
- GraphQL query optimization
- WebSocket connection pooling
- Redis caching for state
- Debounced state updates

**Security:**
- Component schema validation
- XSS prevention in Pattern 2 (Declarative)
- Sandboxing for Pattern 3 (Open-ended)
- Rate limiting on agent endpoints

---

## Next Steps

1. **Review this plan** - Validate approach and priorities
2. **Set up project board** - GitHub Issues/Projects for tracking
3. **Start Phase 1** - AG-UI protocol implementation
4. **Incremental testing** - Test each phase before proceeding

**Ready to begin implementation?** Let me know which phase to start with!
