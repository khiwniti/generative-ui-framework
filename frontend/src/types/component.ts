/**
 * Component schema and metadata types
 */

export interface ComponentMetadata {
  generatedBy?: string;
  timestamp?: number;
  version?: string;
  tags?: string[];
}

export interface ComponentSchema {
  id?: string;
  type: string;
  props: Record<string, any>;
  children?: ComponentSchema[];
  metadata?: ComponentMetadata;
  events?: Record<string, string>;
}

export interface ComponentDefinition {
  type: string;
  displayName: string;
  description: string;
  schema: JSONSchema;
  category: string;
  tags: string[];
  version: string;
  examples: Array<Record<string, any>>;
  deprecated?: boolean;
}

export interface JSONSchema {
  type: string;
  properties?: Record<string, any>;
  required?: string[];
  [key: string]: any;
}
