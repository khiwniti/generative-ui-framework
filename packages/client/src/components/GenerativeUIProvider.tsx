/**
 * GenerativeUI Provider - Context for component registry and configuration
 */

import React, { createContext, useContext, ReactNode, useMemo } from "react";
import { ComponentRegistry } from "./ComponentRegistry";
import { WebSocketClient } from "../websocket/WebSocketClient";
import { StateManager } from "../state/StateManager";
import { ComponentMap, defaultComponentMap } from "./ComponentMap";
import * as DefaultComponents from "./defaults";
import { ThemeManager } from "../theme/ThemeManager";
import { Theme, defaultTheme } from "../theme/types";

export interface GenerativeUIConfig {
    apiUrl?: string;
    enableCache?: boolean;
    wsClient?: WebSocketClient;
    stateManager?: StateManager;
    componentMap?: ComponentMap;
    theme?: Theme;
}

interface GenerativeUIContextValue {
    registry: ComponentRegistry;
    wsClient?: WebSocketClient;
    stateManager?: StateManager;
    componentMap: ComponentMap;
    themeManager: ThemeManager;
    apiUrl: string;
}

const GenerativeUIContext = createContext<GenerativeUIContextValue | null>(
    null
);

export interface GenerativeUIProviderProps {
    children: ReactNode;
    config?: GenerativeUIConfig;
}

export const GenerativeUIProvider: React.FC<GenerativeUIProviderProps> = ({
    children,
    config = {},
}) => {
    const value = useMemo(() => {
        // Initialize state manager if not provided
        const stateManager = config.stateManager;

        // Initialize component registry
        const registry = new ComponentRegistry({
            apiUrl: config.apiUrl,
            enableCache: config.enableCache,
        });

        // Initialize theme manager
        const themeManager = new ThemeManager(config.theme || defaultTheme, stateManager);

        // Build component map with defaults
        const componentMap: ComponentMap = {
            ...defaultComponentMap,
            button: (props, _children) => (
                <DefaultComponents.Button {...(props as any)} />
            ),
            input: (props) => <DefaultComponents.Input {...(props as any)} />,
            card: (props, children) => (
                <DefaultComponents.Card {...(props as any)}>
                    {children}
                </DefaultComponents.Card>
            ),
            text: (props) => (
                <DefaultComponents.Text {...(props as any)} />
            ),
            container: (props, children) => (
                <DefaultComponents.Container {...(props as any)}>
                    {children}
                </DefaultComponents.Container>
            ),
            form: (props, children) => (
                <DefaultComponents.Form {...(props as any)}>
                    {children}
                </DefaultComponents.Form>
            ),
            select: (props) => <DefaultComponents.Select {...(props as any)} />,
            checkbox: (props) => (
                <DefaultComponents.Checkbox {...(props as any)} />
            ),
            ...config.componentMap,
        };

        return {
            registry,
            wsClient: config.wsClient,
            stateManager,
            componentMap,
            themeManager,
            apiUrl: config.apiUrl ?? "http://localhost:8000",
        };
    }, [config]);

    return (
        <GenerativeUIContext.Provider value={value}>
            {children}
        </GenerativeUIContext.Provider>
    );
};

/**
 * Hook to access the GenerativeUI context
 */
export const useGenerativeUI = () => {
    const context = useContext(GenerativeUIContext);
    if (!context) {
        throw new Error(
            "useGenerativeUI must be used within a GenerativeUIProvider"
        );
    }
    return context;
};

export const useComponentRegistry = () => useGenerativeUI().registry;
export const useTheme = () => useGenerativeUI().themeManager;

/**
 * Hook to access the component registry
 */
export default GenerativeUIProvider;
