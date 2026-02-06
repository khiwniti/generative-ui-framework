/**
 * Message protocol types for WebSocket communication
 */

export type MessageType =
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

export interface MessageMetadata {
  messageId: string;
  timestamp: number;
  sessionId: string;
  agentId?: string;
  correlationId?: string;
}

export interface Message<T = any> {
  type: MessageType;
  payload: T;
  metadata: MessageMetadata;
}

// Specific message payloads

export interface ComponentCreatePayload {
  schema: import('./component').ComponentSchema;
  parentId?: string;
}

export interface ComponentUpdatePayload {
  componentId: string;
  updates: Partial<import('./component').ComponentSchema>;
}

export interface ComponentDeletePayload {
  componentId: string;
}

export interface StateSetPayload {
  key: string;
  value: any;
}

export interface StateGetPayload {
  key: string;
}

export interface StateChangedPayload {
  key: string;
  value: any;
  previousValue?: any;
}

export interface NavigatePayload {
  path: string;
  params?: Record<string, any>;
}

export interface AgentMessagePayload {
  targetAgentId: string;
  content: any;
}

export interface ErrorPayload {
  code: string;
  message: string;
  details?: any;
  suggestions?: string[];
}
