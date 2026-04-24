/**
 * WebSocket client with auto-reconnection and offline queuing
 */

import {
    Message,
    MessageType,
    ConnectionStatus,
    type WebSocketConfig,
    type MessageHandler,
} from "../types";

export class WebSocketClient {
    private ws: WebSocket | null = null;
    private config: Required<WebSocketConfig>;
    private status: ConnectionStatus = ConnectionStatus.DISCONNECTED;
    private sessionId: string | null = null;
    private reconnectAttempts = 0;
    private reconnectTimeout: ReturnType<typeof setTimeout> | null = null;
    private heartbeatInterval: ReturnType<typeof setInterval> | null = null;
    private messageQueue: Message[] = [];
    private messageHandlers = new Map<MessageType, Set<MessageHandler>>();
    private statusChangeHandlers = new Set<(status: ConnectionStatus) => void>();

    constructor(config: WebSocketConfig) {
        this.config = {
            url: config.url,
            reconnect: config.reconnect ?? true,
            reconnectInterval: config.reconnectInterval ?? 1000,
            reconnectMaxInterval: config.reconnectMaxInterval ?? 30000,
            reconnectBackoffMultiplier: config.reconnectBackoffMultiplier ?? 1.5,
            heartbeatInterval: config.heartbeatInterval ?? 30000,
            queueMessages: config.queueMessages ?? true,
        };
    }

    /**
     * Connect to WebSocket server
     */
    connect(sessionId?: string): void {
        if (this.ws) {
            console.warn("WebSocket already connected or connecting");
            return;
        }

        this.sessionId = sessionId || this.sessionId;
        this.setStatus(ConnectionStatus.CONNECTING);

        const url = this.sessionId
            ? `${this.config.url}?session_id=${this.sessionId}`
            : this.config.url;

        try {
            this.ws = new WebSocket(url);
            this.setupEventHandlers();
        } catch (error) {
            console.error("Failed to create WebSocket:", error);
            this.setStatus(ConnectionStatus.ERROR);
            this.scheduleReconnect();
        }
    }

    /**
     * Disconnect from WebSocket server
     */
    disconnect(): void {
        this.config.reconnect = false; // Disable auto-reconnect
        this.cleanup();
    }

    /**
     * Send a message to the server
     */
    send(message: Message): void {
        if (!message.session_id && this.sessionId) {
            message.session_id = this.sessionId;
        }

        if (!message.timestamp) {
            message.timestamp = Date.now();
        }

        if (this.status === ConnectionStatus.CONNECTED && this.ws) {
            try {
                this.ws.send(JSON.stringify(message));
            } catch (error) {
                console.error("Failed to send message:", error);
                if (this.config.queueMessages) {
                    this.messageQueue.push(message);
                }
            }
        } else if (this.config.queueMessages) {
            // Queue message for sending when reconnected
            this.messageQueue.push(message);
        } else {
            console.warn("Cannot send message: not connected");
        }
    }

    /**
     * Register a handler for a specific message type
     */
    on(type: MessageType, handler: MessageHandler): () => void {
        if (!this.messageHandlers.has(type)) {
            this.messageHandlers.set(type, new Set());
        }
        this.messageHandlers.get(type)!.add(handler);

        // Return unsubscribe function
        return () => {
            this.messageHandlers.get(type)?.delete(handler);
        };
    }

    /**
     * Register a handler for connection status changes
     */
    onStatusChange(handler: (status: ConnectionStatus) => void): () => void {
        this.statusChangeHandlers.add(handler);

        // Return unsubscribe function
        return () => {
            this.statusChangeHandlers.delete(handler);
        };
    }

    /**
     * Get current connection status
     */
    getStatus(): ConnectionStatus {
        return this.status;
    }

    /**
     * Get current session ID
     */
    getSessionId(): string | null {
        return this.sessionId;
    }

    private setupEventHandlers(): void {
        if (!this.ws) return;

        this.ws.onopen = () => {
            console.debug("[GenUI] WebSocket connected");
            this.reconnectAttempts = 0;
            this.setStatus(ConnectionStatus.CONNECTED);
            this.startHeartbeat();
            this.flushMessageQueue();
        };

        this.ws.onmessage = (event) => {
            try {
                const message: Message = JSON.parse(event.data);
                this.handleMessage(message);
            } catch (error) {
                console.error("Failed to parse message:", error);
            }
        };

        this.ws.onerror = (error) => {
            console.error("WebSocket error:", error);
            this.setStatus(ConnectionStatus.ERROR);
        };

        this.ws.onclose = () => {
            console.debug("[GenUI] WebSocket disconnected");
            this.cleanup();
            if (this.config.reconnect) {
                this.scheduleReconnect();
            } else {
                this.setStatus(ConnectionStatus.DISCONNECTED);
            }
        };
    }

    private handleMessage(message: Message): void {
        // Handle connection confirmation
        if (message.type === "connect" && message.session_id) {
            this.sessionId = message.session_id;
        }

        // Handle ping with automatic pong
        if (message.type === "ping") {
            this.send({
                type: "pong" as MessageType,
                request_id: message.request_id,
            });
            return;
        }

        // Dispatch to registered handlers
        const handlers = this.messageHandlers.get(message.type);
        if (handlers) {
            handlers.forEach((handler) => {
                try {
                    handler(message);
                } catch (error) {
                    console.error(`Error in message handler for ${message.type}:`, error);
                }
            });
        }
    }

    private setStatus(status: ConnectionStatus): void {
        if (this.status === status) return;

        this.status = status;
        this.statusChangeHandlers.forEach((handler) => {
            try {
                handler(status);
            } catch (error) {
                console.error("Error in status change handler:", error);
            }
        });
    }

    private scheduleReconnect(): void {
        if (!this.config.reconnect) return;

        this.setStatus(ConnectionStatus.RECONNECTING);

        // Calculate backoff delay with exponential backoff
        const delay = Math.min(
            this.config.reconnectInterval *
            Math.pow(this.config.reconnectBackoffMultiplier, this.reconnectAttempts),
            this.config.reconnectMaxInterval
        );

        console.debug(`[GenUI] Reconnecting in ${delay}ms (attempt ${this.reconnectAttempts + 1})`);

        this.reconnectTimeout = setTimeout(() => {
            this.reconnectAttempts++;
            this.ws = null;
            this.connect();
        }, delay);
    }

    private startHeartbeat(): void {
        this.stopHeartbeat();

        this.heartbeatInterval = setInterval(() => {
            if (this.status === ConnectionStatus.CONNECTED) {
                this.send({ type: "ping" as MessageType });
            }
        }, this.config.heartbeatInterval);
    }

    private stopHeartbeat(): void {
        if (this.heartbeatInterval) {
            clearInterval(this.heartbeatInterval);
            this.heartbeatInterval = null;
        }
    }

    private flushMessageQueue(): void {
        if (this.messageQueue.length === 0) return;

        console.debug(`[GenUI] Flushing ${this.messageQueue.length} queued messages`);

        const queue = [...this.messageQueue];
        this.messageQueue = [];

        queue.forEach((message) => {
            this.send(message);
        });
    }

    private cleanup(): void {
        this.stopHeartbeat();

        if (this.reconnectTimeout) {
            clearTimeout(this.reconnectTimeout);
            this.reconnectTimeout = null;
        }

        if (this.ws) {
            this.ws.onopen = null;
            this.ws.onmessage = null;
            this.ws.onerror = null;
            this.ws.onclose = null;

            if (this.ws.readyState === WebSocket.OPEN) {
                this.ws.close();
            }

            this.ws = null;
        }
    }
}
