/**
 * Tests for useComponentState
 */

import { describe, it, expect, vi, beforeEach } from "vitest";
import { renderHook, act } from "@testing-library/react";
import { useComponentState } from "../src/components/useComponentState";
import { GenerativeUIProvider } from "../src/components/GenerativeUIProvider";
import { StateManager } from "../src/state/StateManager";
import React from "react";

// Mock StateManager
vi.mock("../src/state/StateManager", () => {
    return {
        StateManager: vi.fn().mockImplementation(() => {
            const state = new Map();
            const listeners = new Map();
            return {
                get: vi.fn((key) => state.get(key)),
                set: vi.fn((key, val) => {
                    state.set(key, val);
                    if (listeners.has(key)) {
                        listeners.get(key).forEach(l => l(key, val));
                    }
                }),
                subscribe: vi.fn((key, callback) => {
                    if (!listeners.has(key)) listeners.set(key, new Set());
                    listeners.get(key).add(callback);
                    return () => listeners.get(key).delete(callback);
                }),
            };
        })
    };
});

describe("useComponentState", () => {
    let mockStateManager: any;

    beforeEach(() => {
        mockStateManager = new StateManager();
    });

    const wrapper = ({ children }: { children: React.ReactNode }) => (
        <GenerativeUIProvider config={{ stateManager: mockStateManager }}>
            {children}
        </GenerativeUIProvider>
    );

    it("should initialize with default value", () => {
        const { result } = renderHook(
            () => useComponentState("inst-1", "val", { defaultValue: "hello" }),
            { wrapper }
        );

        const [state] = result.current;
        expect(state).toBe("hello");
    });

    it("should update state locally and in StateManager", async () => {
        const { result } = renderHook(
            () => useComponentState("inst-1", "val", { defaultValue: "init" }),
            { wrapper }
        );

        await act(async () => {
            const [, setState] = result.current;
            await setState("new-val");
        });

        const [state] = result.current;
        expect(state).toBe("new-val");
        expect(mockStateManager.set).toHaveBeenCalledWith("comp:inst-1:val", "new-val");
    });

    it("should sync with StateManager updates", async () => {
        const { result } = renderHook(
            () => useComponentState("inst-1", "val", { defaultValue: "init" }),
            { wrapper }
        );

        // Find the subscription callback
        const subscribeCalls = mockStateManager.subscribe.mock.calls;
        const callback = subscribeCalls.find(call => call[0] === "comp:inst-1:val")[1];

        await act(async () => {
            callback("comp:inst-1:val", "remote-val");
        });

        expect(result.current[0]).toBe("remote-val");
    });
});
