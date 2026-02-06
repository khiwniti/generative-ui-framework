/**
 * Tests for client-side ComponentRegistry
 */

import { describe, it, expect, beforeEach, vi } from "vitest";
import { ComponentRegistry } from "../src/components/ComponentRegistry";
import { ComponentType } from "../src/types/components";
import type { ComponentDefinition } from "../src/types/components";

// Mock fetch
global.fetch = vi.fn();

describe("ComponentRegistry", () => {
    let registry: ComponentRegistry;

    beforeEach(() => {
        registry = new ComponentRegistry({
            apiUrl: "http://localhost:8000/api/components",
        });
        vi.clearAllMocks();
    });

    describe("Component Fetching", () => {
        it("should fetch a component by ID", async () => {
            const mockComponent: ComponentDefinition = {
                id: "button",
                type: ComponentType.BUTTON,
                name: "Button",
                version: "1.0.0",
                tags: [],
                props_schema: {},
                default_props: {},
                metadata: {},
                examples: [],
            };

            (global.fetch as ReturnType<typeof vi.fn>).mockResolvedValueOnce({
                ok: true,
                json: async () => mockComponent,
            });

            const component = await registry.getComponent("button");

            expect(component).toEqual(mockComponent);
            expect(global.fetch).toHaveBeenCalledWith(
                "http://localhost:8000/api/components/button?version=latest"
            );
        });

        it("should return null for nonexistent component", async () => {
            (global.fetch as ReturnType<typeof vi.fn>).mockResolvedValueOnce({
                ok: false,
                status: 404,
            });

            const component = await registry.getComponent("nonexistent");

            expect(component).toBeNull();
        });

        it("should cache fetched components", async () => {
            const mockComponent: ComponentDefinition = {
                id: "button",
                type: ComponentType.BUTTON,
                name: "Button",
                version: "1.0.0",
                tags: [],
                props_schema: {},
                default_props: {},
                metadata: {},
                examples: [],
            };

            (global.fetch as ReturnType<typeof vi.fn>).mockResolvedValueOnce({
                ok: true,
                json: async () => mockComponent,
            });

            // First call
            await registry.getComponent("button");

            // Second call should use cache
            const cached = await registry.getComponent("button");

            expect(cached).toEqual(mockComponent);
            expect(global.fetch).toHaveBeenCalledTimes(1); // Only called once
        });

        it("should fetch specific version", async () => {
            const mockComponent: ComponentDefinition = {
                id: "button",
                type: ComponentType.BUTTON,
                name: "Button",
                version: "2.0.0",
                tags: [],
                props_schema: {},
                default_props: {},
                metadata: {},
                examples: [],
            };

            (global.fetch as ReturnType<typeof vi.fn>).mockResolvedValueOnce({
                ok: true,
                json: async () => mockComponent,
            });

            await registry.getComponent("button", "2.0.0");

            expect(global.fetch).toHaveBeenCalledWith(
                "http://localhost:8000/api/components/button?version=2.0.0"
            );
        });
    });

    describe("Component Listing", () => {
        it("should list all components", async () => {
            const mockComponents: ComponentDefinition[] = [
                {
                    id: "button",
                    type: ComponentType.BUTTON,
                    name: "Button",
                    version: "1.0.0",
                    tags: [],
                    props_schema: {},
                    default_props: {},
                    metadata: {},
                    examples: [],
                },
                {
                    id: "input",
                    type: ComponentType.INPUT,
                    name: "Input",
                    version: "1.0.0",
                    tags: [],
                    props_schema: {},
                    default_props: {},
                    metadata: {},
                    examples: [],
                },
            ];

            (global.fetch as ReturnType<typeof vi.fn>).mockResolvedValueOnce({
                ok: true,
                json: async () => mockComponents,
            });

            const components = await registry.listComponents();

            expect(components).toEqual(mockComponents);
            expect(global.fetch).toHaveBeenCalledWith(
                "http://localhost:8000/api/components?"
            );
        });

        it("should filter by type", async () => {
            (global.fetch as ReturnType<typeof vi.fn>).mockResolvedValueOnce({
                ok: true,
                json: async () => [],
            });

            await registry.listComponents({ type: ComponentType.BUTTON });

            expect(global.fetch).toHaveBeenCalledWith(
                "http://localhost:8000/api/components?type=button"
            );
        });

        it("should filter by category", async () => {
            (global.fetch as ReturnType<typeof vi.fn>).mockResolvedValueOnce({
                ok: true,
                json: async () => [],
            });

            await registry.listComponents({ category: "input" });

            expect(global.fetch).toHaveBeenCalledWith(
                "http://localhost:8000/api/components?category=input"
            );
        });

        it("should search components", async () => {
            (global.fetch as ReturnType<typeof vi.fn>).mockResolvedValueOnce({
                ok: true,
                json: async () => [],
            });

            await registry.listComponents({ search: "button" });

            expect(global.fetch).toHaveBeenCalledWith(
                "http://localhost:8000/api/components?search=button"
            );
        });
    });

    describe("Version Management", () => {
        it("should get component versions", async () => {
            const mockVersions = ["1.0.0", "2.0.0", "3.0.0"];

            (global.fetch as ReturnType<typeof vi.fn>).mockResolvedValueOnce({
                ok: true,
                json: async () => mockVersions,
            });

            const versions = await registry.getVersions("button");

            expect(versions).toEqual(mockVersions);
            expect(global.fetch).toHaveBeenCalledWith(
                "http://localhost:8000/api/components/button/versions"
            );
        });
    });

    describe("Props Validation", () => {
        it("should validate valid props", async () => {
            (global.fetch as ReturnType<typeof vi.fn>).mockResolvedValueOnce({
                ok: true,
                json: async () => ({ valid: true, errors: [] }),
            });

            const result = await registry.validateProps("button", {
                label: "Click me",
            });

            expect(result.valid).toBe(true);
            expect(result.errors).toHaveLength(0);
        });

        it("should return validation errors for invalid props", async () => {
            (global.fetch as ReturnType<typeof vi.fn>).mockResolvedValueOnce({
                ok: true,
                json: async () => ({
                    valid: false,
                    errors: ["Missing required field: label"],
                }),
            });

            const result = await registry.validateProps("button", {});

            expect(result.valid).toBe(false);
            expect(result.errors.length).toBeGreaterThan(0);
        });
    });

    describe("Instance Creation", () => {
        it("should create component instance", async () => {
            const mockInstance = {
                instance_id: "123",
                component_id: "button",
                version: "1.0.0",
                props: { label: "Click me" },
                children: [],
                state: {},
            };

            (global.fetch as ReturnType<typeof vi.fn>).mockResolvedValueOnce({
                ok: true,
                json: async () => mockInstance,
            });

            const instance = await registry.createInstance("button", {
                label: "Click me",
            });

            expect(instance).toEqual(mockInstance);
            expect(global.fetch).toHaveBeenCalledWith(
                "http://localhost:8000/api/components/button/instance?version=latest",
                expect.objectContaining({
                    method: "POST",
                    body: JSON.stringify({ label: "Click me" }),
                })
            );
        });

        it("should return null on instance creation failure", async () => {
            (global.fetch as ReturnType<typeof vi.fn>).mockResolvedValueOnce({
                ok: false,
                statusText: "Bad Request",
            });

            const instance = await registry.createInstance("button", {});

            expect(instance).toBeNull();
        });
    });

    describe("Component Registration", () => {
        it("should register a new component", async () => {
            const newComponent: ComponentDefinition = {
                id: "custom-button",
                type: ComponentType.CUSTOM,
                name: "Custom Button",
                version: "1.0.0",
                tags: [],
                props_schema: {},
                default_props: {},
                metadata: {},
                examples: [],
            };

            (global.fetch as ReturnType<typeof vi.fn>).mockResolvedValueOnce({
                ok: true,
                json: async () => newComponent,
            });

            const success = await registry.registerComponent(newComponent);

            expect(success).toBe(true);
            expect(global.fetch).toHaveBeenCalledWith(
                "http://localhost:8000/api/components",
                expect.objectContaining({
                    method: "POST",
                    body: JSON.stringify(newComponent),
                })
            );
        });
    });

    describe("Cache Management", () => {
        it("should clear cache", async () => {
            const mockComponent: ComponentDefinition = {
                id: "button",
                type: ComponentType.BUTTON,
                name: "Button",
                version: "1.0.0",
                tags: [],
                props_schema: {},
                default_props: {},
                metadata: {},
                examples: [],
            };

            (global.fetch as ReturnType<typeof vi.fn>).mockResolvedValue({
                ok: true,
                json: async () => mockComponent,
            });

            // Fetch to populate cache
            await registry.getComponent("button");
            expect(registry.getCacheSize()).toBe(1);

            // Clear cache
            registry.clearCache();
            expect(registry.getCacheSize()).toBe(0);

            // Next fetch should call API again
            await registry.getComponent("button");
            expect(global.fetch).toHaveBeenCalledTimes(2);
        });

        it("should report cache size", async () => {
            const mockComponents = [
                {
                    id: "button",
                    type: ComponentType.BUTTON,
                    name: "Button",
                    version: "1.0.0",
                    tags: [],
                    props_schema: {},
                    default_props: {},
                    metadata: {},
                    examples: [],
                },
                {
                    id: "input",
                    type: ComponentType.INPUT,
                    name: "Input",
                    version: "1.0.0",
                    tags: [],
                    props_schema: {},
                    default_props: {},
                    metadata: {},
                    examples: [],
                },
            ];

            (global.fetch as ReturnType<typeof vi.fn>).mockResolvedValueOnce({
                ok: true,
                json: async () => mockComponents,
            });

            await registry.listComponents();

            expect(registry.getCacheSize()).toBe(2);
        });
    });
});
