/**
 * Component mapping system - maps component IDs to React components
 */

import { ReactElement, ReactNode } from "react";

export type ComponentRenderer = (
    props: Record<string, unknown>,
    children?: ReactNode
) => ReactElement;

export interface ComponentMap {
    [componentId: string]: ComponentRenderer;
}

export const defaultComponentMap: ComponentMap = {};
