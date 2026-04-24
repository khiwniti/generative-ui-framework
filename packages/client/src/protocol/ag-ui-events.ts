/**
 * AG-UI Protocol Events
 *
 * Standard event types for AI agent to UI communication following the AG-UI protocol.
 * Based on CopilotKit's proven patterns for real-time generative UI.
 *
 * @see https://github.com/CopilotKit/CopilotKit
 */

// ============================================================================
// Base Event Types
// ============================================================================

/**
 * All possible AG-UI event types
 */
export type AGUIEventType =
  // Lifecycle Events
  | 'RUN_STARTED'
  | 'RUN_FINISHED'
  | 'RUN_ERROR'
  // Message Events
  | 'TEXT_MESSAGE_START'
  | 'TEXT_MESSAGE_CHUNK'
  | 'TEXT_MESSAGE_END'
  // Tool Events
  | 'TOOL_CALL_START'
  | 'TOOL_CALL_ARGS_CHUNK'
  | 'TOOL_CALL_END'
  // State Events
  | 'STATE_SNAPSHOT'
  | 'STATE_DELTA'
  // Custom Events
  | 'CUSTOM_EVENT';

/**
 * Base interface for all AG-UI events
 */
export interface AGUIBaseEvent {
  /** The type of event */
  type: AGUIEventType;
  /** Timestamp when the event was created */
  timestamp?: number;
  /** Correlation ID for tracking related events */
  correlationId?: string;
}

// ============================================================================
// Lifecycle Events
// ============================================================================

/**
 * Emitted when an agent run starts
 */
export interface RunStartedEvent extends AGUIBaseEvent {
  type: 'RUN_STARTED';
  /** Unique identifier for this run */
  runId: string;
  /** The agent that started the run */
  agentId: string;
  /** Optional configuration for the run */
  config?: Record<string, unknown>;
}

/**
 * Emitted when an agent run finishes successfully
 */
export interface RunFinishedEvent extends AGUIBaseEvent {
  type: 'RUN_FINISHED';
  /** Unique identifier for this run */
  runId: string;
  /** Final result of the run */
  result?: unknown;
  /** Execution statistics */
  stats?: {
    startTime: number;
    endTime: number;
    tokensUsed?: number;
  };
}

/**
 * Emitted when an agent run encounters an error
 */
export interface RunErrorEvent extends AGUIBaseEvent {
  type: 'RUN_ERROR';
  /** Unique identifier for this run */
  runId: string;
  /** Error message */
  error: string;
  /** Error code for categorization */
  code?: string;
  /** Stack trace for debugging */
  stack?: string;
  /** Whether the error is recoverable */
  recoverable?: boolean;
}

// ============================================================================
// Message Events
// ============================================================================

/**
 * Emitted when a text message starts
 */
export interface TextMessageStartEvent extends AGUIBaseEvent {
  type: 'TEXT_MESSAGE_START';
  /** Unique identifier for this message */
  messageId: string;
  /** Role of the message sender */
  role: 'assistant' | 'user' | 'system' | 'tool';
}

/**
 * Emitted for each chunk of a streaming text message
 */
export interface TextMessageChunkEvent extends AGUIBaseEvent {
  type: 'TEXT_MESSAGE_CHUNK';
  /** Unique identifier for this message */
  messageId: string;
  /** The text chunk content */
  delta: string;
}

/**
 * Emitted when a text message is complete
 */
export interface TextMessageEndEvent extends AGUIBaseEvent {
  type: 'TEXT_MESSAGE_END';
  /** Unique identifier for this message */
  messageId: string;
  /** The complete message content */
  content?: string;
}

// ============================================================================
// Tool Events
// ============================================================================

/**
 * Execution status of a tool call
 */
export type ToolCallStatus =
  | 'pending'
  | 'executing'
  | 'streaming'
  | 'complete'
  | 'error';

/**
 * Emitted when a tool call starts
 */
export interface ToolCallStartEvent extends AGUIBaseEvent {
  type: 'TOOL_CALL_START';
  /** Unique identifier for this tool call */
  toolCallId: string;
  /** Name of the tool being called */
  tool: string;
  /** Parent message ID if applicable */
  parentMessageId?: string;
}

/**
 * Emitted for streaming tool call arguments
 */
export interface ToolCallArgsChunkEvent extends AGUIBaseEvent {
  type: 'TOOL_CALL_ARGS_CHUNK';
  /** Unique identifier for this tool call */
  toolCallId: string;
  /** Chunk of arguments (JSON string fragment) */
  delta: string;
}

/**
 * Emitted when a tool call completes
 */
export interface ToolCallEndEvent extends AGUIBaseEvent {
  type: 'TOOL_CALL_END';
  /** Unique identifier for this tool call */
  toolCallId: string;
  /** Complete parsed arguments */
  args: Record<string, unknown>;
  /** Result of the tool execution */
  result?: unknown;
  /** Error if the tool call failed */
  error?: string;
}

// ============================================================================
// State Events
// ============================================================================

/**
 * Emitted to provide a complete state snapshot
 */
export interface StateSnapshotEvent extends AGUIBaseEvent {
  type: 'STATE_SNAPSHOT';
  /** The complete state object */
  state: Record<string, unknown>;
  /** Version number for optimistic concurrency */
  version: number;
  /** Checksum for validation */
  checksum?: string;
}

/**
 * Emitted for incremental state updates
 */
export interface StateDeltaEvent extends AGUIBaseEvent {
  type: 'STATE_DELTA';
  /** JSON Patch operations */
  delta: StateDeltaOperation[];
  /** Previous version this delta applies to */
  fromVersion: number;
  /** Resulting version after applying delta */
  toVersion: number;
}

/**
 * JSON Patch operation for state deltas
 */
export interface StateDeltaOperation {
  /** Operation type */
  op: 'add' | 'remove' | 'replace' | 'move' | 'copy' | 'test';
  /** Path to the value */
  path: string;
  /** New value (for add, replace) */
  value?: unknown;
  /** Source path (for move, copy) */
  from?: string;
}

// ============================================================================
// Custom Events
// ============================================================================

/**
 * Custom event for extension
 */
export interface CustomEvent extends AGUIBaseEvent {
  type: 'CUSTOM_EVENT';
  /** Custom event name */
  eventName: string;
  /** Custom payload */
  payload: unknown;
}

// ============================================================================
// Union Type
// ============================================================================

/**
 * Union of all AG-UI events
 */
export type AGUIEvent =
  | RunStartedEvent
  | RunFinishedEvent
  | RunErrorEvent
  | TextMessageStartEvent
  | TextMessageChunkEvent
  | TextMessageEndEvent
  | ToolCallStartEvent
  | ToolCallArgsChunkEvent
  | ToolCallEndEvent
  | StateSnapshotEvent
  | StateDeltaEvent
  | CustomEvent;

// ============================================================================
// Event Utilities
// ============================================================================

/**
 * Create a new AG-UI event with timestamp
 */
export function createEvent<T extends AGUIEvent>(
  event: Omit<T, 'timestamp'>
): T {
  return {
    ...event,
    timestamp: Date.now(),
  } as T;
}

/**
 * Type guard for lifecycle events
 */
export function isLifecycleEvent(event: AGUIEvent): event is RunStartedEvent | RunFinishedEvent | RunErrorEvent {
  return ['RUN_STARTED', 'RUN_FINISHED', 'RUN_ERROR'].includes(event.type);
}

/**
 * Type guard for message events
 */
export function isMessageEvent(event: AGUIEvent): event is TextMessageStartEvent | TextMessageChunkEvent | TextMessageEndEvent {
  return ['TEXT_MESSAGE_START', 'TEXT_MESSAGE_CHUNK', 'TEXT_MESSAGE_END'].includes(event.type);
}

/**
 * Type guard for tool events
 */
export function isToolEvent(event: AGUIEvent): event is ToolCallStartEvent | ToolCallArgsChunkEvent | ToolCallEndEvent {
  return ['TOOL_CALL_START', 'TOOL_CALL_ARGS_CHUNK', 'TOOL_CALL_END'].includes(event.type);
}

/**
 * Type guard for state events
 */
export function isStateEvent(event: AGUIEvent): event is StateSnapshotEvent | StateDeltaEvent {
  return ['STATE_SNAPSHOT', 'STATE_DELTA'].includes(event.type);
}

// ============================================================================
// Event Emitter Interface
// ============================================================================

/**
 * Event handler function type
 */
export type AGUIEventHandler<T extends AGUIEvent = AGUIEvent> = (event: T) => void;

/**
 * Event emitter interface for AG-UI events
 */
export interface AGUIEventEmitter {
  /** Subscribe to events */
  on<T extends AGUIEventType>(type: T, handler: AGUIEventHandler): () => void;
  /** Subscribe to all events */
  onAny(handler: AGUIEventHandler): () => void;
  /** Emit an event */
  emit(event: AGUIEvent): void;
  /** Remove all listeners */
  removeAllListeners(): void;
}

/**
 * Create a simple event emitter for AG-UI events
 */
export function createEventEmitter(): AGUIEventEmitter {
  const handlers = new Map<string, Set<AGUIEventHandler>>();
  const anyHandlers = new Set<AGUIEventHandler>();

  return {
    on(type, handler) {
      if (!handlers.has(type)) {
        handlers.set(type, new Set());
      }
      handlers.get(type)!.add(handler);
      return () => handlers.get(type)?.delete(handler);
    },

    onAny(handler) {
      anyHandlers.add(handler);
      return () => anyHandlers.delete(handler);
    },

    emit(event) {
      handlers.get(event.type)?.forEach(h => h(event));
      anyHandlers.forEach(h => h(event));
    },

    removeAllListeners() {
      handlers.clear();
      anyHandlers.clear();
    },
  };
}
