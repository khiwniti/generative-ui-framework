/**
 * Property-based tests for client-side StateManager
 * Tests state synchronization and optimistic updates
 */

import { describe, it, expect, beforeEach, afterEach, vi } from "vitest";
import { fc } from "fast-check";
import { StateManager } from "../src/state/StateManager";
import { WebSocketClient } from "../src/websocket/WebSocketClient";
import { MessageType } from "../src/types";

// Mock WebSocket
class MockWebSocket {
    url: string;
    onopen: ((event: Event) => void) | null = null;
    onmessage: ((event: MessageEvent) => void) | null = null;
    onerror: ((event: Event) => void) | null = null;
    onclose: ((event: CloseEvent) => void) | null = null;
    readyState = WebSocket.CONNECTING;

    static CONNECTING = 0;
    static OPEN = 1;
    static CLOSING = 2;
    static CLOSED = 3;

    constructor(url: string) {
        this.url = url;
    }

    send(data: string): void {
        // Mock send
    }

    close(): void {
        this.readyState = MockWebSocket.CLOSED;
        if (this.onclose) {
            this.onclose(new CloseEvent("close"));
        }
    }

    simulateOpen(): void {
        this.readyState = MockWebSocket.OPEN;
        if (this.onopen) {
            this.onopen(new Event("open"));
        }
    }

    simulateMessage(data: unknown): void {
        if (this.onmessage) {
            this.onmessage(
                new MessageEvent("message", { data: JSON.stringify(data) })
            );
        }
    }
}

describe("StateManager", () => {
    let mockWS: MockWebSocket | null = null;
    let wsClient: WebSocketClient;
    let stateManager: StateManager;

    beforeEach(() => {
        // Setup mock WebSocket
        global.WebSocket = vi.fn((url: string) => {
            mockWS = new MockWebSocket(url);
            return mockWS as unknown as WebSocket;
        }) as unknown as typeof WebSocket;

        // Create WebSocket client
        wsClient = new WebSocketClient({ url: "ws://localhost:8000/ws" });

        // Create state manager without starting sync yet
        stateManager = new StateManager({
            wsClient,
            sessionId: "test-session",
            autoSync: true,
            optimistic: true,
        });
    });

    afterEach(() => {
        mockWS = null;
        vi.clearAllTimers();
        vi.clearAllMocks();
    });

    describe("Local State Operations", () => {
        it("should get and set values", () => {
            stateManager.set("key1", "value1");
            expect(stateManager.get("key1")).toBe("value1");
        });

        it("should return default value for nonexistent keys", () => {
            expect(stateManager.get("nonexistent", "default")).toBe("default");
        });

        it("should delete values", async () => {
            await stateManager.set("key1", "value1");
            await stateManager.delete("key1");
            expect(stateManager.get("key1")).toBeUndefined();
        });

        it("should get all state", () => {
            stateManager.set("key1", "value1");
            stateManager.set("key2", "value2");

            const all = stateManager.getAll();
            expect(all).toEqual({
                key1: "value1",
                key2: "value2",
            });
        });

        it("should get all keys", () => {
            stateManager.set("key1", "value1");
            stateManager.set("key2", "value2");

            const keys = stateManager.keys();
            expect(keys).toContain("key1");
            expect(keys).toContain("key2");
            expect(keys.length).toBe(2);
        });

        it("should clear all state", async () => {
            stateManager.set("key1", "value1");
            stateManager.set("key2", "value2");

            await stateManager.clear();

            expect(stateManager.keys().length).toBe(0);
        });
    });

    describe("Subscriptions", () => {
        it("should notify subscribers on state changes", async () => {
            const listener = vi.fn();
            stateManager.subscribe("key1", listener);

            await stateManager.set("key1", "value1");

            expect(listener).toHaveBeenCalledWith("key1", "value1", undefined);
        });

        it("should provide old value to listeners", async () => {
            const listener = vi.fn();

            await stateManager.set("key1", "old_value");
            stateManager.subscribe("key1", listener);
            await stateManager.set("key1", "new_value");

            expect(listener).toHaveBeenCalledWith("key1", "new_value", "old_value");
        });

        it("should support unsubscribe", async () => {
            const listener = vi.fn();
            const unsubscribe = stateManager.subscribe("key1", listener);

            await stateManager.set("key1", "value1");
            expect(listener).toHaveBeenCalledTimes(1);

            unsubscribe();
            await stateManager.set("key1", "value2");
            expect(listener).toHaveBeenCalledTimes(1); // Should not be called again
        });

        it("should support multiple subscribers", async () => {
            const listener1 = vi.fn();
            const listener2 = vi.fn();

            stateManager.subscribe("key1", listener1);
            stateManager.subscribe("key1", listener2);

            await stateManager.set("key1", "value1");

            expect(listener1).toHaveBeenCalledWith("key1", "value1", undefined);
            expect(listener2).toHaveBeenCalledWith("key1", "value1", undefined);
        });
    });

    describe("Optimistic Updates", () => {
        it("should apply optimistic updates immediately", () => {
            stateManager.set("key1", "value1");
            expect(stateManager.get("key1")).toBe("value1");
        });

        it("should track pending updates", () => {
            stateManager.set("key1", "value1");
            expect(stateManager.isPending("key1")).toBe(true);
        });

        it("should count pending updates", () => {
            stateManager.set("key1", "value1");
            stateManager.set("key2", "value2");
            expect(stateManager.getPendingCount()).toBe(2);
        });
    });

    describe("Server Synchronization", () => {
        it("should send state updates to server", async () => {
            wsClient.connect();
            mockWS?.simulateOpen();
            mockWS?.simulateMessage({
                type: "connect",
                session_id: "test-session",
            });

            const sendSpy = vi.spyOn(mockWS as MockWebSocket, "send");

            await stateManager.set("key1", "value1");

            // Should have sent STATE_SET message
            expect(sendSpy).toHaveBeenCalled();
            const sentMessage = JSON.parse(
                (sendSpy.mock.calls[sendSpy.mock.calls.length - 1] as [string])[0]
            );
            expect(sentMessage.type).toBe(MessageType.STATE_SET);
            expect(sentMessage.data.key).toBe("key1");
            expect(sentMessage.data.value).toBe("value1");
        });

        it("should handle server state updates", () => {
            const listener = vi.fn();
            stateManager.subscribe("key1", listener);

            wsClient.connect();
            mockWS?.simulateOpen();

            // Simulate server sending state update
            mockWS?.simulateMessage({
                type: MessageType.STATE_UPDATE,
                session_id: "test-session",
                data: {
                    key: "key1",
                    value: "server_value",
                },
            });

            expect(stateManager.get("key1")).toBe("server_value");
            expect(listener).toHaveBeenCalledWith("key1", "server_value", undefined);
        });
    });

    describe("Session Management", () => {
        it("should get session ID", () => {
            expect(stateManager.getSessionId()).toBe("test-session");
        });

        it("should set session ID", () => {
            stateManager.setSessionId("new-session");
            expect(stateManager.getSessionId()).toBe("new-session");
        });
    });

    describe("Error Handling", () => {
        it("should handle listener errors gracefully", async () => {
            const badListener = vi.fn(() => {
                throw new Error("Listener error");
            });
            const goodListener = vi.fn();

            stateManager.subscribe("key1", badListener);
            stateManager.subscribe("key1", goodListener);

            await stateManager.set("key1", "value");

            // Good listener should still be called
            expect(goodListener).toHaveBeenCalled();
        });
    });

    describe("Non-optimistic Mode", () => {
        beforeEach(() => {
            stateManager = new StateManager({
                wsClient,
                sessionId: "test-session",
                autoSync: false,
                optimistic: false,
            });
        });

        it("should apply updates immediately when not syncing", async () => {
            await stateManager.set("key1", "value1");
            expect(stateManager.get("key1")).toBe("value1");
        });

        it("should not have pending updates when not syncing", () => {
            stateManager.set("key1", "value1");
            expect(stateManager.getPendingCount()).toBe(0);
        });
    });
});
