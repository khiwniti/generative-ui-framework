/**
 * AG-UI Protocol Exports
 *
 * Core protocol types and utilities for AG-UI agent communication.
 */

// Event types and utilities
export {
  // Event types
  type AGUIEventType,
  type AGUIBaseEvent,
  type AGUIEvent,
  type AGUIEventHandler,
  type AGUIEventEmitter,

  // Lifecycle events
  type RunStartedEvent,
  type RunFinishedEvent,
  type RunErrorEvent,

  // Message events
  type TextMessageStartEvent,
  type TextMessageChunkEvent,
  type TextMessageEndEvent,

  // Tool events
  type ToolCallStatus,
  type ToolCallStartEvent,
  type ToolCallArgsChunkEvent,
  type ToolCallEndEvent,

  // State events
  type StateSnapshotEvent,
  type StateDeltaEvent,
  type StateDeltaOperation,

  // Custom events
  type CustomEvent,

  // Utilities
  createEvent,
  isLifecycleEvent,
  isMessageEvent,
  isToolEvent,
  isStateEvent,
  createEventEmitter,
} from './ag-ui-events';

// Agent client
export {
  AgentClient,
  createAgentClient,
  type AgentConfig,
  type AgentState,
  type AgentConnectionState,
  type AgentClientCallbacks,
  type Message,
  type ToolCall,
} from './agent-client';
