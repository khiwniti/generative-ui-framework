/**
 * AG-UI Agent Client
 *
 * Client-side agent management for connecting to AI agents via AG-UI protocol.
 * Handles WebSocket connections, message routing, and state synchronization.
 */

import {
  AGUIEvent,
  AGUIEventEmitter,
  AGUIEventHandler,
  createEventEmitter,
  type RunStartedEvent,
  type RunErrorEvent,
  TextMessageChunkEvent,
  TextMessageEndEvent,
  ToolCallStartEvent,
  ToolCallEndEvent,
  StateSnapshotEvent,
  StateDeltaEvent,
  ToolCallStatus,
} from './ag-ui-events';

// ============================================================================
// Types
// ============================================================================

/**
 * Message in a conversation
 */
export interface Message {
  id: string;
  role: 'user' | 'assistant' | 'system' | 'tool';
  content: string;
  createdAt: Date;
  metadata?: Record<string, unknown>;
}

/**
 * Tool call information
 */
export interface ToolCall {
  id: string;
  name: string;
  args: Record<string, unknown>;
  status: ToolCallStatus;
  result?: unknown;
  error?: string;
  parentMessageId?: string;
}

/**
 * Agent connection configuration
 */
export interface AgentConfig {
  /** Agent identifier */
  agentId: string;
  /** Backend URL */
  baseUrl: string;
  /** Session ID for conversation persistence */
  sessionId?: string;
  /** Optional authentication token */
  authToken?: string;
  /** WebSocket reconnection settings */
  reconnect?: {
    enabled: boolean;
    maxAttempts: number;
    baseDelay: number;
    maxDelay: number;
  };
  /** Timeout for requests in ms */
  timeout?: number;
}

/**
 * Agent connection state
 */
export type AgentConnectionState =
  | 'disconnected'
  | 'connecting'
  | 'connected'
  | 'reconnecting'
  | 'error';

/**
 * Agent state
 */
export interface AgentState {
  /** Current connection state */
  connectionState: AgentConnectionState;
  /** Whether the agent is currently running */
  isRunning: boolean;
  /** Current run ID if running */
  currentRunId?: string;
  /** All messages in the conversation */
  messages: Message[];
  /** Pending tool calls */
  toolCalls: Map<string, ToolCall>;
  /** Shared state synchronized with agent */
  sharedState: Record<string, unknown>;
  /** State version for optimistic concurrency */
  stateVersion: number;
  /** Error if in error state */
  error?: string;
}

/**
 * Agent client event callbacks
 */
export interface AgentClientCallbacks {
  onStateChange?: (state: AgentState) => void;
  onMessage?: (message: Message) => void;
  onToolCall?: (toolCall: ToolCall) => void;
  onError?: (error: Error) => void;
  onConnectionChange?: (state: AgentConnectionState) => void;
}

// ============================================================================
// Agent Client Implementation
// ============================================================================

/**
 * AG-UI Agent Client
 *
 * Manages connection to an AI agent and handles bidirectional communication.
 */
export class AgentClient {
  private config: Required<AgentConfig>;
  private state: AgentState;
  private eventEmitter: AGUIEventEmitter;
  private ws: WebSocket | null = null;
  private reconnectAttempts = 0;
  private callbacks: AgentClientCallbacks = {};
  private messageBuffer: string = '';

  constructor(config: AgentConfig) {
    this.config = {
      sessionId: crypto.randomUUID(),
      authToken: '',
      reconnect: {
        enabled: true,
        maxAttempts: 5,
        baseDelay: 1000,
        maxDelay: 32000,
      },
      timeout: 30000,
      ...config,
    };

    this.state = {
      connectionState: 'disconnected',
      isRunning: false,
      messages: [],
      toolCalls: new Map(),
      sharedState: {},
      stateVersion: 0,
    };

    this.eventEmitter = createEventEmitter();
    this.setupEventHandlers();
  }

  // --------------------------------------------------------------------------
  // Public API
  // --------------------------------------------------------------------------

  /**
   * Connect to the agent
   */
  async connect(): Promise<void> {
    if (this.state.connectionState === 'connected') {
      return;
    }

    this.updateState({ connectionState: 'connecting' });

    try {
      await this.createWebSocketConnection();
    } catch (error) {
      this.handleConnectionError(error as Error);
    }
  }

  /**
   * Disconnect from the agent
   */
  disconnect(): void {
    if (this.ws) {
      this.ws.close();
      this.ws = null;
    }
    this.updateState({ connectionState: 'disconnected' });
  }

  /**
   * Send a message to the agent
   */
  async sendMessage(content: string): Promise<void> {
    if (this.state.connectionState !== 'connected') {
      throw new Error('Not connected to agent');
    }

    // Add user message to state
    const userMessage: Message = {
      id: crypto.randomUUID(),
      role: 'user',
      content,
      createdAt: new Date(),
    };

    this.state.messages.push(userMessage);
    this.notifyStateChange();
    this.callbacks.onMessage?.(userMessage);

    // Send to backend via HTTP (WebSocket is for receiving)
    const response = await this.httpRequest('/chat/message', {
      method: 'POST',
      body: JSON.stringify({
        message: content,
        session_id: this.config.sessionId,
        agent_id: this.config.agentId,
      }),
    });

    if (!response.ok) {
      throw new Error(`Failed to send message: ${response.statusText}`);
    }
  }

  /**
   * Run the agent with a message
   */
  async run(message: string): Promise<void> {
    await this.sendMessage(message);
  }

  /**
   * Get visible messages (user and assistant only)
   */
  get visibleMessages(): Message[] {
    return this.state.messages.filter(
      m => m.role === 'user' || m.role === 'assistant'
    );
  }

  /**
   * Get all messages including tool and system
   */
  get allMessages(): Message[] {
    return [...this.state.messages];
  }

  /**
   * Get current shared state
   */
  get sharedState(): Record<string, unknown> {
    return { ...this.state.sharedState };
  }

  /**
   * Update shared state
   */
  async setState(update: Record<string, unknown>): Promise<void> {
    // Optimistic update
    const newState = { ...this.state.sharedState, ...update };
    this.updateState({
      sharedState: newState,
      stateVersion: this.state.stateVersion + 1,
    });

    // Sync with backend
    try {
      await this.httpRequest('/state/update', {
        method: 'POST',
        body: JSON.stringify({
          session_id: this.config.sessionId,
          state: update,
          version: this.state.stateVersion,
        }),
      });
    } catch (error) {
      // Rollback on error
      console.error('Failed to sync state:', error);
      this.callbacks.onError?.(error as Error);
    }
  }

  /**
   * Get current agent state
   */
  get currentState(): AgentState {
    return { ...this.state };
  }

  /**
   * Check if agent is running
   */
  get isRunning(): boolean {
    return this.state.isRunning;
  }

  /**
   * Subscribe to events
   */
  on<T extends AGUIEvent['type']>(
    type: T,
    handler: AGUIEventHandler
  ): () => void {
    return this.eventEmitter.on(type, handler);
  }

  /**
   * Set callbacks
   */
  setCallbacks(callbacks: AgentClientCallbacks): void {
    this.callbacks = { ...this.callbacks, ...callbacks };
  }

  // --------------------------------------------------------------------------
  // Private Methods
  // --------------------------------------------------------------------------

  private async createWebSocketConnection(): Promise<void> {
    return new Promise((resolve, reject) => {
      const wsUrl = this.buildWebSocketUrl();
      this.ws = new WebSocket(wsUrl);

      this.ws.onopen = () => {
        this.reconnectAttempts = 0;
        this.updateState({ connectionState: 'connected' });
        this.callbacks.onConnectionChange?.('connected');
        resolve();
      };

      this.ws.onmessage = (event) => {
        this.handleWebSocketMessage(event.data);
      };

      this.ws.onerror = (event) => {
        console.error('WebSocket error:', event);
        reject(new Error('WebSocket connection failed'));
      };

      this.ws.onclose = () => {
        this.handleWebSocketClose();
      };
    });
  }

  private buildWebSocketUrl(): string {
    const url = new URL(this.config.baseUrl);
    url.protocol = url.protocol === 'https:' ? 'wss:' : 'ws:';
    url.pathname = '/ws/agent';
    url.searchParams.set('session_id', this.config.sessionId);
    url.searchParams.set('agent_id', this.config.agentId);
    if (this.config.authToken) {
      url.searchParams.set('token', this.config.authToken);
    }
    return url.toString();
  }

  private handleWebSocketMessage(data: string): void {
    try {
      const event = JSON.parse(data) as AGUIEvent;
      this.eventEmitter.emit(event);
    } catch (error) {
      console.error('Failed to parse WebSocket message:', error);
    }
  }

  private handleWebSocketClose(): void {
    if (
      this.config.reconnect.enabled &&
      this.reconnectAttempts < this.config.reconnect.maxAttempts
    ) {
      this.updateState({ connectionState: 'reconnecting' });
      this.callbacks.onConnectionChange?.('reconnecting');
      this.scheduleReconnect();
    } else {
      this.updateState({ connectionState: 'disconnected' });
      this.callbacks.onConnectionChange?.('disconnected');
    }
  }

  private scheduleReconnect(): void {
    const delay = Math.min(
      this.config.reconnect.baseDelay * Math.pow(2, this.reconnectAttempts),
      this.config.reconnect.maxDelay
    );

    this.reconnectAttempts++;

    setTimeout(() => {
      this.connect().catch(error => {
        console.error('Reconnection failed:', error);
      });
    }, delay);
  }

  private handleConnectionError(error: Error): void {
    this.updateState({
      connectionState: 'error',
      error: error.message,
    });
    this.callbacks.onError?.(error);
    this.callbacks.onConnectionChange?.('error');
  }

  private setupEventHandlers(): void {
    // Run lifecycle events
    this.eventEmitter.on('RUN_STARTED', (event) => {
      const e = event as RunStartedEvent;
      this.updateState({
        isRunning: true,
        currentRunId: e.runId,
      });
    });

    this.eventEmitter.on('RUN_FINISHED', () => {
      this.updateState({
        isRunning: false,
        currentRunId: undefined,
      });
    });

    this.eventEmitter.on('RUN_ERROR', (event) => {
      const e = event as RunErrorEvent;
      this.updateState({
        isRunning: false,
        error: e.error,
      });
      this.callbacks.onError?.(new Error(e.error));
    });

    // Message events
    this.eventEmitter.on('TEXT_MESSAGE_START', () => {
      this.messageBuffer = '';
    });

    this.eventEmitter.on('TEXT_MESSAGE_CHUNK', (event) => {
      const e = event as TextMessageChunkEvent;
      this.messageBuffer += e.delta;
      this.notifyStateChange();
    });

    this.eventEmitter.on('TEXT_MESSAGE_END', (event) => {
      const e = event as TextMessageEndEvent;
      const message: Message = {
        id: e.messageId,
        role: 'assistant',
        content: e.content || this.messageBuffer,
        createdAt: new Date(),
      };
      this.state.messages.push(message);
      this.messageBuffer = '';
      this.notifyStateChange();
      this.callbacks.onMessage?.(message);
    });

    // Tool events
    this.eventEmitter.on('TOOL_CALL_START', (event) => {
      const e = event as ToolCallStartEvent;
      const toolCall: ToolCall = {
        id: e.toolCallId,
        name: e.tool,
        args: {},
        status: 'pending',
        parentMessageId: e.parentMessageId,
      };
      this.state.toolCalls.set(e.toolCallId, toolCall);
      this.notifyStateChange();
      this.callbacks.onToolCall?.(toolCall);
    });

    this.eventEmitter.on('TOOL_CALL_END', (event) => {
      const e = event as ToolCallEndEvent;
      const toolCall = this.state.toolCalls.get(e.toolCallId);
      if (toolCall) {
        toolCall.args = e.args;
        toolCall.result = e.result;
        toolCall.error = e.error;
        toolCall.status = e.error ? 'error' : 'complete';
        this.notifyStateChange();
        this.callbacks.onToolCall?.(toolCall);
      }
    });

    // State events
    this.eventEmitter.on('STATE_SNAPSHOT', (event) => {
      const e = event as StateSnapshotEvent;
      this.updateState({
        sharedState: e.state,
        stateVersion: e.version,
      });
    });

    this.eventEmitter.on('STATE_DELTA', (event) => {
      const e = event as StateDeltaEvent;
      if (e.fromVersion === this.state.stateVersion) {
        const newState = this.applyDelta(this.state.sharedState, e.delta);
        this.updateState({
          sharedState: newState,
          stateVersion: e.toVersion,
        });
      } else {
        // Request full snapshot on version mismatch
        this.requestStateSnapshot();
      }
    });
  }

  private applyDelta(
    state: Record<string, unknown>,
    delta: { op: string; path: string; value?: unknown }[]
  ): Record<string, unknown> {
    const newState = { ...state };
    for (const op of delta) {
      const keys = op.path.split('/').filter(Boolean);
      if (op.op === 'add' || op.op === 'replace') {
        this.setPath(newState, keys, op.value);
      } else if (op.op === 'remove') {
        this.deletePath(newState, keys);
      }
    }
    return newState;
  }

  private setPath(obj: Record<string, unknown>, keys: string[], value: unknown): void {
    let current: Record<string, unknown> = obj;
    for (let i = 0; i < keys.length - 1; i++) {
      if (!(keys[i] in current)) {
        current[keys[i]] = {};
      }
      current = current[keys[i]] as Record<string, unknown>;
    }
    current[keys[keys.length - 1]] = value;
  }

  private deletePath(obj: Record<string, unknown>, keys: string[]): void {
    let current: Record<string, unknown> = obj;
    for (let i = 0; i < keys.length - 1; i++) {
      if (!(keys[i] in current)) {
        return;
      }
      current = current[keys[i]] as Record<string, unknown>;
    }
    delete current[keys[keys.length - 1]];
  }

  private async requestStateSnapshot(): Promise<void> {
    try {
      const response = await this.httpRequest('/state/snapshot', {
        method: 'GET',
      });
      if (response.ok) {
        const data = await response.json();
        this.updateState({
          sharedState: data.state,
          stateVersion: data.version,
        });
      }
    } catch (error) {
      console.error('Failed to get state snapshot:', error);
    }
  }

  private updateState(update: Partial<AgentState>): void {
    this.state = { ...this.state, ...update };
    this.notifyStateChange();
  }

  private notifyStateChange(): void {
    this.callbacks.onStateChange?.({ ...this.state });
  }

  private async httpRequest(
    path: string,
    options: RequestInit
  ): Promise<Response> {
    const url = new URL(path, this.config.baseUrl);
    const headers: Record<string, string> = {
      'Content-Type': 'application/json',
    };

    if (this.config.authToken) {
      headers['Authorization'] = `Bearer ${this.config.authToken}`;
    }

    const controller = new AbortController();
    const timeoutId = setTimeout(
      () => controller.abort(),
      this.config.timeout
    );

    try {
      const response = await fetch(url.toString(), {
        ...options,
        headers: { ...headers, ...options.headers },
        signal: controller.signal,
      });
      return response;
    } finally {
      clearTimeout(timeoutId);
    }
  }
}

// ============================================================================
// Factory Function
// ============================================================================

/**
 * Create a new agent client
 */
export function createAgentClient(config: AgentConfig): AgentClient {
  return new AgentClient(config);
}
