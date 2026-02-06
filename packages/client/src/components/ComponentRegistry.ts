/**
 * Client-side component registry
 */

import type {
    ComponentDefinition,
    ComponentFilter,
    ComponentInstance,
    ComponentValidationResult,
} from "../types/components";

export interface ComponentRegistryOptions {
    /**
     * Base URL for the component API
     */
    apiUrl?: string;

    /**
     * Enable component caching
     */
    enableCache?: boolean;
}

export class ComponentRegistry {
    private cache: Map<string, ComponentDefinition> = new Map();
    private options: Required<ComponentRegistryOptions>;

    constructor(options: ComponentRegistryOptions = {}) {
        this.options = {
            apiUrl: options.apiUrl ?? "http://localhost:8000/api/components",
            enableCache: options.enableCache ?? true,
        };
    }

    /**
     * Get a component definition
     */
    async getComponent(
        componentId: string,
        version: string = "latest"
    ): Promise<ComponentDefinition | null> {
        const cacheKey = `${componentId}:${version}`;

        // Check cache
        if (this.options.enableCache && this.cache.has(cacheKey)) {
            return this.cache.get(cacheKey)!;
        }

        try {
            const url = `${this.options.apiUrl}/${componentId}?version=${version}`;
            const response = await fetch(url);

            if (!response.ok) {
                if (response.status === 404) {
                    return null;
                }
                throw new Error(`Failed to fetch component: ${response.statusText}`);
            }

            const component: ComponentDefinition = await response.json();

            // Cache it
            if (this.options.enableCache) {
                this.cache.set(cacheKey, component);
            }

            return component;
        } catch (error) {
            console.error(`Error fetching component ${componentId}:`, error);
            return null;
        }
    }

    /**
     * List all components with optional filtering
     */
    async listComponents(
        filter?: ComponentFilter
    ): Promise<ComponentDefinition[]> {
        try {
            const params = new URLSearchParams();

            if (filter) {
                if (filter.type) params.append("type", filter.type);
                if (filter.category) params.append("category", filter.category);
                if (filter.search) params.append("search", filter.search);
            }

            const url = `${this.options.apiUrl}?${params.toString()}`;
            const response = await fetch(url);

            if (!response.ok) {
                throw new Error(`Failed to list components: ${response.statusText}`);
            }

            const components: ComponentDefinition[] = await response.json();

            // Cache them
            if (this.options.enableCache) {
                components.forEach((comp) => {
                    const cacheKey = `${comp.id}:${comp.version}`;
                    this.cache.set(cacheKey, comp);
                });
            }

            return components;
        } catch (error) {
            console.error("Error listing components:", error);
            return [];
        }
    }

    /**
     * Get all versions of a component
     */
    async getVersions(componentId: string): Promise<string[]> {
        try {
            const url = `${this.options.apiUrl}/${componentId}/versions`;
            const response = await fetch(url);

            if (!response.ok) {
                throw new Error(
                    `Failed to fetch component versions: ${response.statusText}`
                );
            }

            const versions: string[] = await response.json();
            return versions;
        } catch (error) {
            console.error(`Error fetching versions for ${componentId}:`, error);
            return [];
        }
    }

    /**
     * Validate component props
     */
    async validateProps(
        componentId: string,
        props: Record<string, unknown>,
        version: string = "latest"
    ): Promise<ComponentValidationResult> {
        try {
            const url = `${this.options.apiUrl}/${componentId}/validate?version=${version}`;
            const response = await fetch(url, {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                },
                body: JSON.stringify(props),
            });

            if (!response.ok) {
                throw new Error(`Failed to validate props: ${response.statusText}`);
            }

            const result: ComponentValidationResult = await response.json();
            return result;
        } catch (error) {
            console.error(`Error validating props for ${componentId}:`, error);
            return {
                valid: false,
                errors: [`Validation request failed: ${error}`],
            };
        }
    }

    /**
     * Create a component instance
     */
    async createInstance(
        componentId: string,
        props: Record<string, unknown>,
        version: string = "latest"
    ): Promise<ComponentInstance | null> {
        try {
            const url = `${this.options.apiUrl}/${componentId}/instance?version=${version}`;
            const response = await fetch(url, {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                },
                body: JSON.stringify(props),
            });

            if (!response.ok) {
                throw new Error(
                    `Failed to create component instance: ${response.statusText}`
                );
            }

            const instance: ComponentInstance = await response.json();
            return instance;
        } catch (error) {
            console.error(`Error creating instance for ${componentId}:`, error);
            return null;
        }
    }

    /**
     * Register a custom component
     */
    async registerComponent(
        definition: ComponentDefinition
    ): Promise<boolean> {
        try {
            const response = await fetch(this.options.apiUrl, {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                },
                body: JSON.stringify(definition),
            });

            if (!response.ok) {
                throw new Error(
                    `Failed to register component: ${response.statusText}`
                );
            }

            // Add to cache
            if (this.options.enableCache) {
                const cacheKey = `${definition.id}:${definition.version}`;
                this.cache.set(cacheKey, definition);
            }

            return true;
        } catch (error) {
            console.error(`Error registering component ${definition.id}:`, error);
            return false;
        }
    }

    /**
     * Clear the component cache
     */
    clearCache(): void {
        this.cache.clear();
    }

    /**
     * Get cached component count
     */
    getCacheSize(): number {
        return this.cache.size;
    }
}
