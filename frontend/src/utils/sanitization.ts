/**
 * Sanitization utilities for XSS prevention
 */

/**
 * Sanitize HTML string to prevent XSS attacks
 */
export function sanitizeHTML(html: string): string {
  const div = document.createElement('div');
  div.textContent = html;
  return div.innerHTML;
}

/**
 * Sanitize component props recursively
 */
export function sanitizeProps(props: Record<string, any>): Record<string, any> {
  const sanitized: Record<string, any> = {};

  for (const [key, value] of Object.entries(props)) {
    if (typeof value === 'string') {
      sanitized[key] = sanitizeHTML(value);
    } else if (Array.isArray(value)) {
      sanitized[key] = value.map((item) =>
        typeof item === 'string' ? sanitizeHTML(item) : item
      );
    } else if (typeof value === 'object' && value !== null) {
      sanitized[key] = sanitizeProps(value);
    } else {
      sanitized[key] = value;
    }
  }

  return sanitized;
}

/**
 * Validate event handler is safe (non-executable)
 */
export function isValidEventHandler(handler: string): boolean {
  const dangerousPatterns = [
    'eval(',
    'Function(',
    '__proto__',
    'constructor',
    'prototype',
    'import(',
    'require(',
  ];

  const handlerLower = handler.toLowerCase();
  return !dangerousPatterns.some((pattern) =>
    handlerLower.includes(pattern.toLowerCase())
  );
}

/**
 * Remove dangerous attributes from HTML attributes object
 */
export function sanitizeAttributes(
  attributes: Record<string, any>
): Record<string, any> {
  const dangerousAttributes = new Set([
    'onerror',
    'onload',
    'onclick',
    'onmouseover',
    'onfocus',
    'onblur',
  ]);

  const sanitized: Record<string, any> = {};

  for (const [key, value] of Object.entries(attributes)) {
    if (!dangerousAttributes.has(key.toLowerCase())) {
      sanitized[key] = value;
    }
  }

  return sanitized;
}
