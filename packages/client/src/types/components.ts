/**
 * Component type definitions
 */

export enum ComponentType {
    BUTTON = "button",
    INPUT = "input",
    CARD = "card",
    TEXT = "text",
    CONTAINER = "container",
    FORM = "form",
    SELECT = "select",
    CHECKBOX = "checkbox",
    RADIO = "radio",
    CUSTOM = "custom",
}

export interface ComponentDefinition {
    id: string;
    type: ComponentType;
    name: string;
    version: string;
    description?: string;
    category?: string;
    tags: string[];
    props_schema: Record<string, unknown>;
    default_props: Record<string, unknown>;
    metadata: Record<string, unknown>;
    examples: Array<{
        name: string;
        props: Record<string, unknown>;
    }>;
}

export interface ComponentInstance {
    instance_id: string;
    component_id: string;
    version: string;
    props: Record<string, unknown>;
    children: ComponentInstance[];
    state: Record<string, unknown>;
}

export interface ComponentFilter {
    type?: ComponentType;
    category?: string;
    tags?: string[];
    search?: string;
}

export interface ComponentValidationResult {
    valid: boolean;
    errors: string[];
}
