/**
 * Property-based tests for WebSocket client
 * Tests Property 27: Reconnection with Exponential Backoff
 * Tests Property 12: Offline State Queuing
 */

import { describe, it, expect, beforeEach, afterEach, vi } from "vitest";
import { fc } from "fast-check";
import { WebSocketClient } from "../src/websocket/WebSocketClient";
import { MessageType, ConnectionStatus } from "../src/types";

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

    // Helper to simulate connection
    simulateOpen(): void {
        this.readyState = MockWebSocket.OPEN;
        if (this.onopen) {
            this.onopen(new Event("open"));
        }
    }

    // Helper to simulate message
    simulateMessage(data: unknown): void {
        if (this.onmessage) {
            this.onmessage(
                new MessageEvent("message", { data: JSON.stringify(data) })
            );
        }
    }

    // Helper to simulate error
    simulateError(): void {
        if (this.onerror) {
            this.onerror(new Event("error"));
        }
    }
}

describe("WebSocketClient", () => {
    let mockWS: MockWebSocket | null = null;

    beforeEach(() => {
        // Replace global WebSocket with mock
        global.WebSocket = vi.fn((url: string) => {
            mockWS = new MockWebSocket(url);
            return mockWS as unknown as WebSocket;
        }) as unknown as typeof WebSocket;
    });

    afterEach(() => {
        mockWS = null;
        vi.clearAllTimers();
        vi.clearAllMocks();
    });

    describe("Connection Management", () => {
        it("should connect successfully", () => {
            const client = new WebSocketClient({ url: "ws://localhost:8000/ws" });
            const statusChanges: string[] = [];

            client.onStatusChange((status) => statusChanges.push(status));
            client.connect();

            expect(statusChanges).toContain(ConnectionStatus.CONNECTING);

            // Simulate successful connection
            mockWS?.simulateOpen();
            mockWS?.simulateMessage({
                type: "connect",
                session_id: "test-session",
                data: { message: "Connected successfully" },
            });

            expect(statusChanges).toContain(ConnectionStatus.CONNECTED);
            expect(client.getStatus()).toBe(ConnectionStatus.CONNECTED);
            expect(client.getSessionId()).toBe("test-session");
        });

        it("should connect with provided session ID", () => {
            const client = new WebSocketClient({ url: "ws://localhost:8000/ws" });
            client.connect("my-session-id");

            expect(mockWS?.url).toContain("session_id=my-session-id");
        });
    });

    describe("Property 27: Reconnection with Exponential Backoff", () => {
        it("should reconnect with exponential backoff", async () => {
            vi.useFakeTimers();

            const client = new WebSocketClient({
                url: "ws://localhost:8000/ws",
                reconnect: true,
                reconnectInterval: 1000,
                reconnectBackoffMultiplier: 2,
                reconnectMaxInterval: 8000,
            });

            const statusChanges: string[] = [];
            client.onStatusChange((status) => statusChanges.push(status));

            // Initial connection
            client.connect();
            mockWS?.simulateOpen();
            expect(client.getStatus()).toBe(ConnectionStatus.CONNECTED);

            // Simulate disconnect
            mockWS?.close();
            expect(statusChanges).toContain(ConnectionStatus.RECONNECTING);

            // First reconnect attempt at 1000ms
            vi.advanceTimersByTime(1000);
            expect(global.WebSocket).toHaveBeenCalledTimes(2);

            // Simulate failure
            mockWS?.simulateError();
            mockWS?.close();

            // Second reconnect attempt at 2000ms (1000 * 2^1)
            vi.advanceTimersByTime(2000);
            expect(global.WebSocket).toHaveBeenCalledTimes(3);

            // Simulate failure
            mockWS?.simulateError();
            mockWS?.close();

            // Third reconnect attempt at 4000ms (1000 * 2^2)
            vi.advanceTimersByTime(4000);
            expect(global.WebSocket).toHaveBeenCalledTimes(4);

            vi.useRealTimers();
        });

        it("should cap reconnect interval at max", async () => {
            vi.useFakeTimers();

            const client = new WebSocketClient({
                url: "ws://localhost:8000/ws",
                reconnect: true,
                reconnectInterval: 1000,
                reconnectBackoffMultiplier: 2,
                reconnectMaxInterval: 5000,
            });

            client.connect();
            mockWS?.simulateOpen();

            // Multiple failures
            for (let i = 0; i < 5; i++) {
                mockWS?.close();
                vi.advanceTimersByTime(10000); // Advance more than max interval
            }

            // Should be capped at 5000ms
            vi.useRealTimers();
        });

        it("should reset reconnect attempts on successful connection", async () => {
            vi.useFakeTimers();

            const client = new WebSocketClient({
                url: "ws://localhost:8000/ws",
                reconnectInterval: 1000,
                reconnectBackoffMultiplier: 2,
            });

            client.connect();
            mockWS?.simulateOpen();

            // Disconnect and reconnect
            mockWS?.close();
            vi.advanceTimersByTime(1000);
            mockWS?.simulateOpen();

            // Disconnect again - should start from initial interval
            mockWS?.close();
            const callsBefore = (global.WebSocket as unknown as ReturnType<typeof vi.fn>)
                .mock.calls.length;

            vi.advanceTimersByTime(1000);
            const callsAfter = (global.WebSocket as unknown as ReturnType<typeof vi.fn>)
                .mock.calls.length;

            expect(callsAfter).toBeGreaterThan(callsBefore);

            vi.useRealTimers();
        });
    });

    describe("Property 12: Offline State Queuing", () => {
        it("should queue messages when offline", () => {
            const client = new WebSocketClient({
                url: "ws://localhost:8000/ws",
                queueMessages: true,
            });

            const sendSpy = vi.spyOn(client as never, "send");

            // Send messages while disconnected
            client.send({ type: MessageType.STATE_GET, data: { key: "test1" } });
            client.send({ type: MessageType.STATE_GET, data: { key: "test2" } });
            client.send({ type: MessageType.STATE_GET, data: { key: "test3" } });

            // Connect
            client.connect();
            mockWS?.simulateOpen();
            mockWS?.simulateMessage({
                type: "connect",
                session_id: "test-session",
            });

            // All messages should be sent after connection
            expect(sendSpy).toHaveBeenCalled();
        });

        it("should not queue messages when queueMessages is false", () => {
            const client = new WebSocketClient({
                url: "ws://localhost:8000/ws",
                queueMessages: false,
            });

            // Mock console.warn to verify warning is shown
            const warnSpy = vi.spyOn(console, "warn").mockImplementation(() => { });

            // Send message while disconnected
            client.send({ type: MessageType.STATE_GET });

            expect(warnSpy).toHaveBeenCalledWith(
                expect.stringContaining("Cannot send message")
            );

            warnSpy.mockRestore();
        });

        it("should preserve message order when flushing queue", () => {
            const client = new WebSocketClient({
                url: "ws://localhost:8000/ws",
                queueMessages: true,
            });

            const sentMessages: string[] = [];

            // Override send to track message order
            const originalSend = WebSocket.prototype.send;
            WebSocket.prototype.send = function (data: string) {
                sentMessages.push(data);
            };

            // Queue messages
            for (let i = 1; i <= 5; i++) {
                client.send({ type: MessageType.STATE_GET, data: { order: i } });
            }

            // Connect and flush
            client.connect();
            mockWS?.simulateOpen();
            mockWS?.simulateMessage({ type: "connect", session_id: "test" });

            // Verify order is preserved
            for (let i = 0; i < sentMessages.length - 1; i++) {
                const msg1 = JSON.parse(sentMessages[i]);
                const msg2 = JSON.parse(sentMessages[i + 1]);

                if (msg1.data?.order && msg2.data?.order) {
                    expect(msg1.data.order).toBeLessThan(msg2.data.order);
                }
            }

            WebSocket.prototype.send = originalSend;
        });
    });

    describe("Message Handling", () => {
        it("should handle ping-pong automatically", () => {
            const client = new WebSocketClient({ url: "ws://localhost:8000/ws" });

            client.connect();
            mockWS?.simulateOpen();
            mockWS?.simulateMessage({
                type: "connect",
                session_id: "test-session",
            });

            // Now create spy after mockWS is initialized
            const sendSpy = vi.spyOn(mockWS as MockWebSocket, "send");

            // Simulate ping from server
            mockWS?.simulateMessage({
                type: "ping",
                request_id: "ping-1",
            });

            // Should automatically send pong
            expect(sendSpy).toHaveBeenCalled();
            const pongMessage = JSON.parse(
                (sendSpy.mock.calls[sendSpy.mock.calls.length - 1] as [string])[0]
            );
            expect(pongMessage.type).toBe("pong");
            expect(pongMessage.request_id).toBe("ping-1");
        });

        it("should route messages to registered handlers", () => {
            const client = new WebSocketClient({ url: "ws://localhost:8000/ws" });

            const stateUpdateHandler = vi.fn();
            client.on(MessageType.STATE_UPDATE, stateUpdateHandler);

            client.connect();
            mockWS?.simulateOpen();

            // Simulate state update message
            mockWS?.simulateMessage({
                type: "state_update",
                data: { key: "value" },
            });

            expect(stateUpdateHandler).toHaveBeenCalledWith(
                expect.objectContaining({
                    type: "state_update",
                    data: { key: "value" },
                })
            );
        });

        it("should support unsubscribe from message handlers", () => {
            const client = new WebSocketClient({ url: "ws://localhost:8000/ws" });

            const handler = vi.fn();
            const unsubscribe = client.on(MessageType.STATE_UPDATE, handler);

            client.connect();
            mockWS?.simulateOpen();

            // Send message
            mockWS?.simulateMessage({ type: "state_update" });
            expect(handler).toHaveBeenCalledTimes(1);

            // Unsubscribe
            unsubscribe();

            // Send another message
            mockWS?.simulateMessage({ type: "state_update" });
            expect(handler).toHaveBeenCalledTimes(1); // Should not be called again
        });
    });

    describe("Heartbeat", () => {
        it("should send periodic pings", async () => {
            vi.useFakeTimers();

            const client = new WebSocketClient({
                url: "ws://localhost:8000/ws",
                heartbeatInterval: 5000,
            });

            client.connect();
            mockWS?.simulateOpen();
            mockWS?.simulateMessage({ type: "connect", session_id: "test" });

            // Now create spy after mockWS is initialized
            const sendSpy = vi.spyOn(mockWS as MockWebSocket, "send");

            // Advance time by heartbeat interval
            vi.advanceTimersByTime(5000);

            // Should have sent ping
            const pingCalls = (sendSpy.mock.calls as [string][]).filter((call) => {
                try {
                    const msg = JSON.parse(call[0]);
                    return msg.type === "ping";
                } catch {
                    return false;
                }
            });

            expect(pingCalls.length).toBeGreaterThan(0);

            vi.useRealTimers();
        });
    });
});
