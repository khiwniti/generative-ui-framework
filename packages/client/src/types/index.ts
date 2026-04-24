/**
 * Type definitions for the Generative UI Framework
 */

export enum MessageType {
  // Connection
  CONNECT = "connect",
  DISCONNECT = "disconnect",
  PING = "ping",
  PONG = "pong",

  // State management
  STATE_GET = "state_get",
  STATE_SET = "state_set",
  STATE_DELETE = "state_delete",
  STATE_UPDATE = "state_update",

  // Component operations
  COMPONENT_CREATE = "component_create",
  COMPONENT_UPDATE = "component_update",
  COMPONENT_DELETE = "component_delete",
  COMPONENT_GET = "component_get",

  // Navigation
  NAVIGATE = "navigate",

  // Generic
  ERROR = "error",

  // Agent operations
  AGENT_ACTION = "agent_action",
  AGENT_RESPONSE = "agent_response",

  // Human interlude (Phase 3)
  CONTROL_TAKEOVER = "control_takeover",
  CONTROL_RETURN = "control_return",
  HUMAN_INTERLUDE_START = "human_interlude_start",
  HUMAN_INTERLUDE_END = "human_interlude_end",
}

export interface Message {
  type: MessageType;
  session_id?: string;
  data?: Record<string, unknown>;
  request_id?: string;
  timestamp?: number;
}

export enum ConnectionStatus {
  CONNECTING = "connecting",
  CONNECTED = "connected",
  DISCONNECTED = "disconnected",
  RECONNECTING = "reconnecting",
  ERROR = "error",
}

export interface WebSocketConfig {
  url: string;
  reconnect?: boolean;
  reconnectInterval?: number;
  reconnectMaxInterval?: number;
  reconnectBackoffMultiplier?: number;
  heartbeatInterval?: number;
  queueMessages?: boolean;
}

export type MessageHandler = (message: Message) => void;

// Re-export component types
export * from "./components";
