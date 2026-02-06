/**
 * WebSocket client with reconnection and message handling
 */

import type { Message, MessageType } from '../types/message';

export interface WebSocketConfig {
  url: string;
  reconnectAttempts?: number;
  reconnectDelay?: number;
  debug?: boolean;
}

export type MessageHandler = (message: Message) => void;

export class WebSocketClient {
  private ws: WebSocket | null = null;
  private config: Required<WebSocketConfig>;
  private reconnectCount = 0;
  private messageHandlers: Map<MessageType, Set<MessageHandler>> = new Map();
  private sessionId: string;
  private reconnectTimeout: ReturnType<typeof setTimeout> | null = null;

  constructor(config: WebSocketConfig) {
    this.config = {
      reconnectAttempts: 5,
      reconnectDelay: 1000,
      debug: false,
      ...config,
    };
    this.sessionId = this.generateSessionId();
  }

  private generateSessionId(): string {
    return crypto.randomUUID();
  }

  private log(...args: any[]): void {
    if (this.config.debug) {
      console.log('[WebSocketClient]', ...args);
    }
  }

  connect(): Promise<void> {
    return new Promise((resolve, reject) => {
      try {
        this.ws = new WebSocket(this.config.url);

        this.ws.onopen = () => {
          this.log('Connected');
          this.reconnectCount = 0;
          resolve();
        };

        this.ws.onmessage = (event) => {
          this.handleMessage(event.data);
        };

        this.ws.onerror = (error) => {
          this.log('Error:', error);
        };

        this.ws.onclose = () => {
          this.log('Disconnected');
          this.handleReconnect();
        };
      } catch (error) {
        reject(error);
      }
    });
  }

  private handleReconnect(): void {
    if (this.reconnectCount < this.config.reconnectAttempts) {
      const delay = this.config.reconnectDelay * Math.pow(2, this.reconnectCount);
      this.reconnectCount++;

      this.log(`Reconnecting in ${delay}ms (attempt ${this.reconnectCount})`);

      this.reconnectTimeout = setTimeout(() => {
        this.connect().catch((error) => {
          this.log('Reconnection failed:', error);
        });
      }, delay);
    } else {
      this.log('Max reconnection attempts reached');
    }
  }

  private handleMessage(data: string): void {
    try {
      const message: Message = JSON.parse(data);
      this.log('Received:', message);

      const handlers = this.messageHandlers.get(message.type);
      if (handlers) {
        handlers.forEach((handler) => handler(message));
      }
    } catch (error) {
      this.log('Failed to parse message:', error);
    }
  }

  on(type: MessageType, handler: MessageHandler): () => void {
    if (!this.messageHandlers.has(type)) {
      this.messageHandlers.set(type, new Set());
    }
    this.messageHandlers.get(type)!.add(handler);

    // Return unsubscribe function
    return () => {
      const handlers = this.messageHandlers.get(type);
      if (handlers) {
        handlers.delete(handler);
      }
    };
  }

  send<T = any>(type: MessageType, payload: T, correlationId?: string): void {
    if (!this.ws || this.ws.readyState !== WebSocket.OPEN) {
      throw new Error('WebSocket is not connected');
    }

    const message: Message<T> = {
      type,
      payload,
      metadata: {
        messageId: crypto.randomUUID(),
        timestamp: Date.now(),
        sessionId: this.sessionId,
        correlationId,
      },
    };

    this.log('Sending:', message);
    this.ws.send(JSON.stringify(message));
  }

  disconnect(): void {
    if (this.reconnectTimeout) {
      clearTimeout(this.reconnectTimeout);
    }

    if (this.ws) {
      this.ws.close();
      this.ws = null;
    }
  }

  isConnected(): boolean {
    return this.ws !== null && this.ws.readyState === WebSocket.OPEN;
  }

  getSessionId(): string {
    return this.sessionId;
  }
}
