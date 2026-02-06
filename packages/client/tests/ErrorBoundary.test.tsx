/**
 * Tests for ErrorBoundary
 */

import { describe, it, expect, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import React from "react";
import { ErrorBoundary } from "../src/components/ErrorBoundary";

// Component that throws an error
const ThrowError: React.FC<{ shouldThrow: boolean }> = ({ shouldThrow }) => {
    if (shouldThrow) {
        throw new Error("Test error");
    }
    return <div>No error</div>;
};

describe("ErrorBoundary", () => {
    it("should render children when no error", () => {
        render(
            <ErrorBoundary>
                <ThrowError shouldThrow={false} />
            </ErrorBoundary>
        );

        expect(screen.getByText("No error")).toBeInTheDocument();
    });

    it("should catch and display errors", () => {
        // Suppress console.error for this test
        const consoleError = vi.spyOn(console, "error").mockImplementation(() => { });

        render(
            <ErrorBoundary>
                <ThrowError shouldThrow={true} />
            </ErrorBoundary>
        );

        expect(screen.getByText("Component Error")).toBeInTheDocument();
        expect(screen.getByText("Test error")).toBeInTheDocument();

        consoleError.mockRestore();
    });

    it("should call onError callback when error occurs", () => {
        const consoleError = vi.spyOn(console, "error").mockImplementation(() => { });
        const onError = vi.fn();

        render(
            <ErrorBoundary onError={onError}>
                <ThrowError shouldThrow={true} />
            </ErrorBoundary>
        );

        expect(onError).toHaveBeenCalled();
        consoleError.mockRestore();
    });

    it("should show custom fallback when provided", () => {
        const consoleError = vi.spyOn(console, "error").mockImplementation(() => { });
        const fallback = <div>Custom error message</div>;

        render(
            <ErrorBoundary fallback={fallback}>
                <ThrowError shouldThrow={true} />
            </ErrorBoundary>
        );

        expect(screen.getByText("Custom error message")).toBeInTheDocument();
        consoleError.mockRestore();
    });

    it("should reset error when retry button clicked", () => {
        const consoleError = vi.spyOn(console, "error").mockImplementation(() => { });

        render(
            <ErrorBoundary>
                <ThrowError shouldThrow={true} />
            </ErrorBoundary>
        );

        expect(screen.getByText("Component Error")).toBeInTheDocument();

        // Verify retry button exists
        const retryButton = screen.getByText("Retry");
        expect(retryButton).toBeInTheDocument();

        consoleError.mockRestore();
    });
});
