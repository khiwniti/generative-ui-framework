/**
 * Tests for DynamicComponent
 */

import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import React from "react";
import { DynamicComponent } from "../src/components/DynamicComponent";
import { GenerativeUIProvider } from "../src/components/GenerativeUIProvider";
import { ComponentInstance, ComponentType } from "../src/types/components";
import { ComponentRegistry } from "../src/components/ComponentRegistry";

// Mock ComponentRegistry.getComponent
vi.spyOn(ComponentRegistry.prototype, 'getComponent').mockImplementation(async (id, version) => {
    if (id === 'button' || id === 'container') {
        return {
            id,
            type: ComponentType.BUTTON,
            name: id.charAt(0).toUpperCase() + id.slice(1),
            version: version || "1.0.0",
            tags: [],
            props_schema: {},
            default_props: {},
            metadata: {},
            examples: [],
        };
    }
    return null;
});

describe("DynamicComponent", () => {
    const mockInstance: ComponentInstance = {
        instance_id: "test-1",
        component_id: "button",
        version: "1.0.0",
        props: {
            label: "Click me",
            variant: "primary",
        },
        children: [],
        state: {},
    };

    beforeEach(() => {
        vi.clearAllMocks();
    });

    it("should render a component from instance", async () => {
        render(
            <GenerativeUIProvider>
                <DynamicComponent instance={mockInstance} />
            </GenerativeUIProvider>
        );

        await waitFor(() => {
            expect(screen.getByText("Click me")).toBeInTheDocument();
        });
    });

    it("should show loading state initially", () => {
        render(
            <GenerativeUIProvider>
                <DynamicComponent instance={mockInstance} />
            </GenerativeUIProvider>
        );

        // Loading indicator should be present
        const loading = document.querySelector(".animate-pulse");
        expect(loading).toBeInTheDocument();
    });

    it("should render children recursively", async () => {
        const instanceWithChildren: ComponentInstance = {
            ...mockInstance,
            component_id: "container",
            props: { layout: "flex" },
            children: [
                {
                    instance_id: "child-1",
                    component_id: "button",
                    version: "1.0.0",
                    props: { label: "Child Button" },
                    children: [],
                    state: {},
                },
            ],
        };

        render(
            <GenerativeUIProvider>
                <DynamicComponent instance={instanceWithChildren} />
            </GenerativeUIProvider>
        );

        await waitFor(() => {
            expect(screen.getByText("Child Button")).toBeInTheDocument();
        });
    });

    it("should handle errors gracefully", async () => {
        const invalidInstance: ComponentInstance = {
            instance_id: "invalid-1",
            component_id: "nonexistent",
            version: "1.0.0",
            props: {},
            children: [],
            state: {},
        };

        render(
            <GenerativeUIProvider>
                <DynamicComponent instance={invalidInstance} />
            </GenerativeUIProvider>
        );

        await waitFor(() => {
            expect(
                screen.getByText(/Component nonexistent not found/)
            ).toBeInTheDocument();
        });
    });

    it("should call onError callback when error occurs", async () => {
        const onError = vi.fn();
        const invalidInstance: ComponentInstance = {
            instance_id: "invalid-1",
            component_id: "nonexistent",
            version: "1.0.0",
            props: {},
            children: [],
            state: {},
        };

        render(
            <GenerativeUIProvider>
                <DynamicComponent instance={invalidInstance} onError={onError} />
            </GenerativeUIProvider>
        );

        await waitFor(() => {
            expect(onError).toHaveBeenCalled();
        });
    });
});
