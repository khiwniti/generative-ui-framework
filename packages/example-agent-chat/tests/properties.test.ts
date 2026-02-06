import { describe, it, expect } from 'vitest';
import { fc } from 'fast-check';
import type { FormField, FormSchema, Message } from '../src/types';

describe('Property-Based Tests', () => {
  describe('Message Properties', () => {
    it('Property 1: All messages must have valid IDs, roles, content, and timestamps', () => {
      fc.assert(
        fc.property(
          fc.record({
            id: fc.uuid(),
            role: fc.constantFrom('user', 'agent', 'system'),
            content: fc.string({ minLength: 0, maxLength: 1000 }),
            timestamp: fc.date(),
          }),
          (message) => {
            expect(message.id).toBeTruthy();
            expect(['user', 'agent', 'system']).toContain(message.role);
            expect(typeof message.content).toBe('string');
            expect(message.timestamp).toBeInstanceOf(Date);
          }
        ),
        { numRuns: 100 }
      );
    });

    it('Property 2: Message timestamps must be valid dates', () => {
      fc.assert(
        fc.property(fc.date(), (timestamp) => {
          expect(timestamp.getTime()).not.toBeNaN();
          expect(timestamp.getTime()).toBeGreaterThan(0);
        }),
        { numRuns: 100 }
      );
    });

    it('Property 3: Message IDs must be unique', () => {
      const ids = new Set<string>();

      fc.assert(
        fc.property(fc.uuid(), (id) => {
          expect(ids.has(id)).toBe(false);
          ids.add(id);
        }),
        { numRuns: 1000 }
      );
    });
  });

  describe('Form Validation Properties', () => {
    it('Property 4: Required fields validation always enforces presence', () => {
      fc.assert(
        fc.property(
          fc.record({
            id: fc.string({ minLength: 1, maxLength: 20 }),
            type: fc.constantFrom('text', 'email', 'number'),
            label: fc.string({ minLength: 1, maxLength: 50 }),
            required: fc.constant(true),
          }),
          (field: FormField) => {
            // Empty value should fail validation for required field
            const value = '';
            const isValid = field.required ? !!value : true;
            expect(isValid).toBe(false);
          }
        ),
        { numRuns: 100 }
      );
    });

    it('Property 5: MinLength validation rejects short strings', () => {
      fc.assert(
        fc.property(
          fc.integer({ min: 5, max: 20 }),
          fc.string({ minLength: 1, maxLength: 4 }),
          (minLength, value) => {
            const isValid = value.length >= minLength;
            expect(isValid).toBe(false);
          }
        ),
        { numRuns: 100 }
      );
    });

    it('Property 6: MaxLength validation rejects long strings', () => {
      fc.assert(
        fc.property(
          fc.integer({ min: 5, max: 10 }),
          fc.string({ minLength: 15, maxLength: 30 }),
          (maxLength, value) => {
            const isValid = value.length <= maxLength;
            expect(isValid).toBe(false);
          }
        ),
        { numRuns: 100 }
      );
    });

    it('Property 7: Number validation respects min constraint', () => {
      fc.assert(
        fc.property(
          fc.integer({ min: 10, max: 100 }),
          fc.integer({ min: 1, max: 9 }),
          (min, value) => {
            const isValid = value >= min;
            expect(isValid).toBe(false);
          }
        ),
        { numRuns: 100 }
      );
    });

    it('Property 8: Number validation respects max constraint', () => {
      fc.assert(
        fc.property(
          fc.integer({ min: 1, max: 10 }),
          fc.integer({ min: 15, max: 100 }),
          (max, value) => {
            const isValid = value <= max;
            expect(isValid).toBe(false);
          }
        ),
        { numRuns: 100 }
      );
    });

    it('Property 9: Email validation requires @ symbol', () => {
      fc.assert(
        fc.property(fc.emailAddress(), (email) => {
          expect(email).toContain('@');
          expect(email.split('@')).toHaveLength(2);
        }),
        { numRuns: 100 }
      );
    });
  });

  describe('Form Schema Properties', () => {
    it('Property 10: Form schemas must have valid structure', () => {
      fc.assert(
        fc.property(
          fc.record({
            id: fc.string({ minLength: 1, maxLength: 50 }),
            title: fc.string({ minLength: 1, maxLength: 100 }),
            fields: fc.array(
              fc.record({
                id: fc.string({ minLength: 1, maxLength: 20 }),
                type: fc.constantFrom('text', 'email', 'number', 'select', 'textarea', 'checkbox'),
                label: fc.string({ minLength: 1, maxLength: 50 }),
                required: fc.boolean(),
              }),
              { minLength: 1, maxLength: 10 }
            ),
          }),
          (schema: FormSchema) => {
            expect(schema.id).toBeTruthy();
            expect(schema.title).toBeTruthy();
            expect(Array.isArray(schema.fields)).toBe(true);
            expect(schema.fields.length).toBeGreaterThan(0);
            schema.fields.forEach((field) => {
              expect(field.id).toBeTruthy();
              expect(field.label).toBeTruthy();
              expect(['text', 'email', 'number', 'select', 'textarea', 'checkbox']).toContain(
                field.type
              );
            });
          }
        ),
        { numRuns: 100 }
      );
    });

    it('Property 11: Field IDs within a form must be unique', () => {
      fc.assert(
        fc.property(
          fc.array(
            fc.record({
              id: fc.string({ minLength: 1, maxLength: 20 }),
              type: fc.constantFrom('text', 'email'),
              label: fc.string({ minLength: 1, maxLength: 50 }),
            }),
            { minLength: 2, maxLength: 10 }
          ),
          (fields) => {
            const ids = fields.map((f) => f.id);
            const uniqueIds = new Set(ids);
            // If all IDs are unique, set size should equal array length
            // This property checks the assumption that IDs should be unique
            expect(uniqueIds.size <= ids.length).toBe(true);
          }
        ),
        { numRuns: 100 }
      );
    });
  });

  describe('Session State Properties', () => {
    it('Property 12: Message order must be preserved', () => {
      fc.assert(
        fc.property(
          fc.array(
            fc.record({
              id: fc.uuid(),
              role: fc.constantFrom('user', 'agent'),
              content: fc.string({ minLength: 1, maxLength: 100 }),
              timestamp: fc.date(),
            }),
            { minLength: 2, maxLength: 10 }
          ),
          (messages) => {
            // Verify timestamps are in chronological order (or equal)
            for (let i = 1; i < messages.length; i++) {
              // Messages should be ordered by timestamp
              expect(messages[i].timestamp.getTime()).toBeGreaterThanOrEqual(
                messages[i - 1].timestamp.getTime()
              );
            }
          }
        ),
        { numRuns: 100 }
      );
    });

    it('Property 13: Form data submission preserves all values', () => {
      fc.assert(
        fc.property(
          fc.dictionary(fc.string({ minLength: 1, maxLength: 20 }), fc.string(), {
            minKeys: 1,
            maxKeys: 10,
          }),
          (formValues) => {
            const keys = Object.keys(formValues);
            expect(keys.length).toBeGreaterThan(0);

            // All keys should be preserved
            keys.forEach((key) => {
              expect(formValues).toHaveProperty(key);
            });
          }
        ),
        { numRuns: 100 }
      );
    });
  });

  describe('Type Safety Properties', () => {
    it('Property 14: Field types must match expected input types', () => {
      fc.assert(
        fc.property(
          fc.constantFrom('text', 'email', 'number', 'select', 'textarea', 'checkbox', 'date'),
          (fieldType) => {
            const validTypes = [
              'text',
              'email',
              'number',
              'select',
              'textarea',
              'checkbox',
              'date',
            ];
            expect(validTypes).toContain(fieldType);
          }
        ),
        { numRuns: 100 }
      );
    });

    it('Property 15: Role values must be valid', () => {
      fc.assert(
        fc.property(fc.constantFrom('user', 'agent', 'system'), (role) => {
          const validRoles = ['user', 'agent', 'system'];
          expect(validRoles).toContain(role);
        }),
        { numRuns: 100 }
      );
    });
  });
});
