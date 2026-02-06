/**
 * Client-side state manager with server synchronization
 */

import { WebSocketClient } from "../websocket/WebSocketClient";
import { Message, MessageType } from "../types";

export interface StateOptions {
    /**
     * Automatically sync state changes to server
     */
    autoSync?: boolean;

    /**
     * Enable optimistic updates (apply changes immediately before server confirms)
     */
    optimistic?: boolean;

    /**
     * WebSocket client for server synchronization
     */
    wsClient?: WebSocketClient;

    /**
     * Session ID for state isolation
     */
    sessionId?: string;
}

export type StateChangeListener<T = unknown> = (
    key: string,
    newValue: T,
    oldValue: T | undefined
) => void;

export class StateManager {
    private state: Map<string, unknown> = new Map();
    private listeners: Map<string, Set<StateChangeListener>> = new Map();
    private options: Required<StateOptions>;
    private pendingUpdates: Map<string, unknown> = new Map();

    constructor(options: StateOptions = {}) {
        this.options = {
            autoSync: options.autoSync ?? true,
            optimistic: options.optimistic ?? true,
            wsClient: options.wsClient ?? null as any,
            sessionId: options.sessionId ?? "",
        };

        // Subscribe to state updates from server
        if (this.options.wsClient) {
            this.options.wsClient.on(MessageType.STATE_UPDATE, (message: Message) => {
                this.handleServerUpdate(message);
            });
        }
    }

    /**
     * Get a value from state
     */
    get<T = unknown>(key: string, defaultValue?: T): T {
        return (this.state.get(key) as T) ?? (defaultValue as T);
    }

    /**
     * Set a value in state
     */
    async set<T = unknown>(key: string, value: T): Promise<void> {
        const oldValue = this.state.get(key);

        // Optimistic update
        if (this.options.optimistic) {
            this.state.set(key, value);
            this.notifyListeners(key, value, oldValue);
        }

        // Sync to server
        if (this.options.autoSync && this.options.wsClient) {
            try {
                this.pendingUpdates.set(key, value);

                this.options.wsClient.send({
                    type: MessageType.STATE_SET,
                    session_id: this.options.sessionId,
                    data: {
                        key,
                        value,
                    },
                });

                // Wait for server confirmation if not optimistic
                if (!this.options.optimistic) {
                    // For non-optimistic updates, apply after server confirms
                    // This will be handled by handleServerUpdate
                }
            } catch (error) {
                console.error(`Failed to sync state ${key}:`, error);

                // Rollback optimistic update on error
                if (this.options.optimistic) {
                    if (oldValue === undefined) {
                        this.state.delete(key);
                    } else {
                        this.state.set(key, oldValue);
                    }
                    this.notifyListeners(key, oldValue, value);
                }

                throw error;
            }
        } else if (!this.options.optimistic) {
            // Apply immediately if not syncing and not optimistic
            this.state.set(key, value);
            this.notifyListeners(key, value, oldValue);
        }
    }

    /**
     * Delete a value from state
     */
    async delete(key: string): Promise<void> {
        const oldValue = this.state.get(key);

        // Optimistic delete
        if (this.options.optimistic) {
            this.state.delete(key);
            this.notifyListeners(key, undefined, oldValue);
        }

        // Sync to server
        if (this.options.autoSync && this.options.wsClient) {
            try {
                this.options.wsClient.send({
                    type: MessageType.STATE_DELETE,
                    session_id: this.options.sessionId,
                    data: { key },
                });
            } catch (error) {
                console.error(`Failed to delete state ${key}:`, error);

                // Rollback optimistic delete on error
                if (this.options.optimistic && oldValue !== undefined) {
                    this.state.set(key, oldValue);
                    this.notifyListeners(key, oldValue, undefined);
                }

                throw error;
            }
        } else if (!this.options.optimistic) {
            // Apply immediately if not syncing and not optimistic
            this.state.delete(key);
            this.notifyListeners(key, undefined, oldValue);
        }
    }

    /**
     * Get all state keys
     */
    keys(): string[] {
        return Array.from(this.state.keys());
    }

    /**
     * Get all state as an object
     */
    getAll(): Record<string, unknown> {
        return Object.fromEntries(this.state.entries());
    }

    /**
     * Clear all state
     */
    async clear(): Promise<void> {
        const oldState = new Map(this.state);

        // Optimistic clear
        if (this.options.optimistic) {
            this.state.clear();
            oldState.forEach((value, key) => {
                this.notifyListeners(key, undefined, value);
            });
        }

        // Sync to server
        if (this.options.autoSync && this.options.wsClient) {
            try {
                // Send individual deletes for each key
                const keys = Array.from(oldState.keys());
                for (const key of keys) {
                    this.options.wsClient.send({
                        type: MessageType.STATE_DELETE,
                        session_id: this.options.sessionId,
                        data: { key },
                    });
                }
            } catch (error) {
                console.error("Failed to clear state:", error);

                // Rollback optimistic clear on error
                if (this.options.optimistic) {
                    this.state = oldState;
                    oldState.forEach((value, key) => {
                        this.notifyListeners(key, value, undefined);
                    });
                }

                throw error;
            }
        } else if (!this.options.optimistic) {
            // Apply immediately if not syncing and not optimistic
            this.state.clear();
            oldState.forEach((value, key) => {
                this.notifyListeners(key, undefined, value);
            });
        }
    }

    /**
     * Subscribe to state changes for a specific key
     */
    subscribe<T = unknown>(
        key: string,
        listener: StateChangeListener<T>
    ): () => void {
        if (!this.listeners.has(key)) {
            this.listeners.set(key, new Set());
        }

        this.listeners.get(key)!.add(listener as StateChangeListener);

        // Return unsubscribe function
        return () => {
            const keyListeners = this.listeners.get(key);
            if (keyListeners) {
                keyListeners.delete(listener as StateChangeListener);
                if (keyListeners.size === 0) {
                    this.listeners.delete(key);
                }
            }
        };
    }

    /**
     * Subscribe to all state changes
     */
    subscribeAll(listener: StateChangeListener): () => void {
        const unsubscribes: Array<() => void> = [];

        // Subscribe to existing keys
        this.state.forEach((_, key) => {
            unsubscribes.push(this.subscribe(key, listener));
        });

        // Return combined unsubscribe function
        return () => {
            unsubscribes.forEach((unsub) => unsub());
        };
    }

    /**
     * Handle state update from server
     */
    private handleServerUpdate(message: Message): void {
        const { key, value } = message.data || {};

        if (!key || typeof key !== 'string') {
            console.warn("Received state update without valid key:", message);
            return;
        }

        // Remove from pending updates
        this.pendingUpdates.delete(key);

        const oldValue = this.state.get(key);

        // Only update if value actually changed or this is server confirmation
        if (oldValue !== value || !this.options.optimistic) {
            this.state.set(key, value);
            this.notifyListeners(key, value, oldValue);
        }
    }

    /**
     * Notify all listeners for a key
     */
    private notifyListeners(key: string, newValue: unknown, oldValue: unknown): void {
        const keyListeners = this.listeners.get(key);

        if (keyListeners) {
            keyListeners.forEach((listener) => {
                try {
                    listener(key, newValue, oldValue);
                } catch (error) {
                    console.error(`Error in state listener for ${key}:`, error);
                }
            });
        }
    }

    /**
     * Check if a key is pending synchronization
     */
    isPending(key: string): boolean {
        return this.pendingUpdates.has(key);
    }

    /**
     * Get number of pending updates
     */
    getPendingCount(): number {
        return this.pendingUpdates.size;
    }

    /**
     * Set session ID
     */
    setSessionId(sessionId: string): void {
        this.options.sessionId = sessionId;
    }

    /**
     * Get session ID
     */
    getSessionId(): string {
        return this.options.sessionId;
    }
}
