/**
 * Validation utilities for schema and input validation
 */

import { z } from 'zod';
import type { ComponentSchema } from '../types/component';

/**
 * Validate component schema
 */
export function validateComponentSchema(schema: any): schema is ComponentSchema {
  const ComponentSchemaValidator = z.object({
    id: z.string().uuid().optional(),
    type: z.string().min(1),
    props: z.record(z.any()),
    children: z.array(z.any()).optional(),
    metadata: z
      .object({
        generatedBy: z.string().optional(),
        timestamp: z.number().optional(),
        version: z.string().optional(),
        tags: z.array(z.string()).optional(),
      })
      .optional(),
    events: z.record(z.string()).optional(),
  });

  try {
    ComponentSchemaValidator.parse(schema);
    return true;
  } catch {
    return false;
  }
}

/**
 * Validate UUID format
 */
export function isValidUUID(id: string): boolean {
  const uuidPattern =
    /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;
  return uuidPattern.test(id);
}

/**
 * Validate URL path format
 */
export function isValidPath(path: string): boolean {
  return /^\/[a-zA-Z0-9/_-]*$/.test(path);
}

/**
 * Validate state key format
 */
export function isValidStateKey(key: string): boolean {
  return key.length > 0 && key.length <= 256 && !/[\x00-\x1F]/.test(key);
}

/**
 * Check if value is serializable (for state)
 */
export function isSerializable(value: any): boolean {
  try {
    JSON.stringify(value);
    return true;
  } catch {
    return false;
  }
}
