/**
 * useComponentState - Hook for managing instance-scoped state
 */

import { useState, useEffect, useCallback } from "react";
import { useGenerativeUI } from "./GenerativeUIProvider";

export interface ComponentStateOptions<T> {
    defaultValue?: T;
    syncWithServer?: boolean;
    syncKey?: string;
}

/**
 * Hook to manage state for a specific component instance
 * @param instanceId The unique ID of the component instance
 * @param localKey Relative key within the component (e.g. 'value', 'isOpen')
 * @param options Configuration options
 */
export function useComponentState<T>(
    instanceId: string,
    localKey: string,
    options: ComponentStateOptions<T> = {}
) {
    const { stateManager } = useGenerativeUI();
    const globalKey = `comp:${instanceId}:${localKey}`;

    // Initial local state
    const [state, setState] = useState<T>(() => {
        if (stateManager) {
            const val = stateManager.get<T>(globalKey);
            if (val !== undefined) return val;
        }
        return options.defaultValue as T;
    });

    // Handle updates from state manager
    useEffect(() => {
        if (!stateManager) return;

        const unsubscribe = stateManager.subscribe(globalKey, (_key, newValue) => {
            if (newValue !== undefined) {
                setState(newValue as T);
            }
        });

        return () => unsubscribe();
    }, [stateManager, globalKey]);

    // Update state
    const updateState = useCallback(async (newValue: T) => {
        setState(newValue);

        if (stateManager && options.syncWithServer !== false) {
            await stateManager.set(globalKey, newValue);
        }
    }, [stateManager, globalKey, options.syncWithServer]);

    return [state, updateState] as const;
}
