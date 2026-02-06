/**
 * DynamicComponent - Renders components dynamically from ComponentInstance
 */

import React, { useEffect, useState, ReactNode } from "react";
import { useGenerativeUI } from "./GenerativeUIProvider";
import { ComponentInstance, ComponentDefinition } from "../types/components";
import { ErrorBoundary } from "./ErrorBoundary";

export interface DynamicComponentProps {
    instance: ComponentInstance;
    onError?: (error: Error) => void;
}

export const DynamicComponent: React.FC<DynamicComponentProps> = ({
    instance,
    onError,
}) => {
    const { registry, componentMap } = useGenerativeUI();
    const [component, setComponent] = useState<ComponentDefinition | null>(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState<Error | null>(null);

    // Fetch component definition
    useEffect(() => {
        let mounted = true;

        const fetchComponent = async () => {
            try {
                setLoading(true);
                const def = await registry.getComponent(
                    instance.component_id,
                    instance.version
                );

                if (!mounted) return;

                if (!def) {
                    throw new Error(
                        `Component ${instance.component_id} not found`
                    );
                }

                setComponent(def);
                setError(null);
            } catch (err) {
                if (!mounted) return;

                const error =
                    err instanceof Error ? err : new Error(String(err));
                setError(error);
                onError?.(error);
            } finally {
                if (mounted) {
                    setLoading(false);
                }
            }
        };

        fetchComponent();

        return () => {
            mounted = false;
        };
    }, [instance.component_id, instance.version, registry, onError]);

    // Loading state
    if (loading) {
        return (
            <div className="animate-pulse">
                <div className="h-8 bg-gray-200 rounded"></div>
            </div>
        );
    }

    // Error state
    if (error || !component) {
        return (
            <div className="p-4 bg-red-50 border border-red-200 rounded-md">
                <p className="text-red-600 text-sm">
                    {error?.message || "Failed to load component"}
                </p>
            </div>
        );
    }

    // Validate props against schema
    if (component.props_schema && Object.keys(component.props_schema).length > 0) {
        // In a production app, you'd validate here
        // For now, we trust the backend validation
    }

    // Get renderer from component map
    const renderer = componentMap[instance.component_id];

    if (!renderer) {
        return (
            <div className="p-4 bg-yellow-50 border border-yellow-200 rounded-md">
                <p className="text-yellow-600 text-sm">
                    No renderer found for component: {instance.component_id}
                </p>
            </div>
        );
    }

    // Render children recursively
    const children: ReactNode[] = instance.children?.map((child) => (
        <DynamicComponent
            key={child.instance_id}
            instance={child}
            onError={onError}
        />
    ));

    // Render component with error boundary
    return (
        <ErrorBoundary onError={onError}>
            {renderer(instance.props, children)}
        </ErrorBoundary>
    );
};

export default DynamicComponent;
