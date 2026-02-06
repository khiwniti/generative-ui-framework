/**
 * Tests for GenerativeUIProvider
 */

import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import React from "react";
import {
    GenerativeUIProvider,
    useGenerativeUI,
    useComponentRegistry,
} from "../src/components/GenerativeUIProvider";

// Test component that uses the hooks
const TestComponent: React.FC = () => {
    const { registry, componentMap } = useGenerativeUI();
    const componentRegistry = useComponentRegistry();

    return (
        <div>
            <div>Registry: {registry ? "present" : "absent"}</div>
            <div>ComponentMap: {componentMap ? "present" : "absent"}</div>
            <div>Hook Registry: {componentRegistry ? "present" : "absent"}</div>
        </div>
    );
};

describe("GenerativeUIProvider", () => {
    it("should provide context to children", () => {
        render(
            <GenerativeUIProvider>
                <TestComponent />
            </GenerativeUIProvider>
        );

        expect(screen.getByText("Registry: present")).toBeInTheDocument();
        expect(screen.getByText("ComponentMap: present")).toBeInTheDocument();
        expect(screen.getByText("Hook Registry: present")).toBeInTheDocument();
    });

    it("should throw error when hooks used outside provider", () => {
        // Suppress console.error for this test
        const consoleError = vi.spyOn(console, "error").mockImplementation(() => { });

        expect(() => {
            render(<TestComponent />);
        }).toThrow("useGenerativeUI must be used within a GenerativeUIProvider");

        consoleError.mockRestore();
    });

    it("should accept custom configuration", () => {
        const config = {
            apiUrl: "http://custom-api.com",
            enableCache: false,
        };

        render(
            <GenerativeUIProvider config={config}>
                <TestComponent />
            </GenerativeUIProvider>
        );

        expect(screen.getByText("Registry: present")).toBeInTheDocument();
    });

    it("should initialize with default component map", () => {
        const CheckComponentMap: React.FC = () => {
            const { componentMap } = useGenerativeUI();
            const hasButton = "button" in componentMap;
            const hasInput = "input" in componentMap;

            return (
                <div>
                    <div>Has button: {hasButton ? "yes" : "no"}</div>
                    <div>Has input: {hasInput ? "yes" : "no"}</div>
                </div>
            );
        };

        render(
            <GenerativeUIProvider>
                <CheckComponentMap />
            </GenerativeUIProvider>
        );

        expect(screen.getByText("Has button: yes")).toBeInTheDocument();
        expect(screen.getByText("Has input: yes")).toBeInTheDocument();
    });
});
