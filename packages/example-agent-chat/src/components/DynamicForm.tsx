import React, { useState } from 'react';
import { FormSchema, FormField } from '../types';

interface DynamicFormProps {
  schema: FormSchema;
  onSubmit: (values: Record<string, unknown>) => void;
  onCancel?: () => void;
}

export const DynamicForm: React.FC<DynamicFormProps> = ({ schema, onSubmit, onCancel }) => {
  const [values, setValues] = useState<Record<string, unknown>>({});
  const [errors, setErrors] = useState<Record<string, string>>({});

  const handleChange = (fieldId: string, value: unknown) => {
    setValues((prev) => ({ ...prev, [fieldId]: value }));
    // Clear error when user starts typing
    if (errors[fieldId]) {
      setErrors((prev) => {
        const newErrors = { ...prev };
        delete newErrors[fieldId];
        return newErrors;
      });
    }
  };

  const validateField = (field: FormField, value: unknown): string | null => {
    if (field.required && !value) {
      return `${field.label} is required`;
    }

    if (field.validation && typeof value === 'string') {
      const { pattern, minLength, maxLength } = field.validation;

      if (pattern && !new RegExp(pattern).test(value)) {
        return `${field.label} format is invalid`;
      }

      if (minLength && value.length < minLength) {
        return `${field.label} must be at least ${minLength} characters`;
      }

      if (maxLength && value.length > maxLength) {
        return `${field.label} must be at most ${maxLength} characters`;
      }
    }

    if (field.validation && typeof value === 'number') {
      const { min, max } = field.validation;

      if (min !== undefined && value < min) {
        return `${field.label} must be at least ${min}`;
      }

      if (max !== undefined && value > max) {
        return `${field.label} must be at most ${max}`;
      }
    }

    return null;
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();

    // Validate all fields
    const newErrors: Record<string, string> = {};
    schema.fields.forEach((field) => {
      const error = validateField(field, values[field.id]);
      if (error) {
        newErrors[field.id] = error;
      }
    });

    if (Object.keys(newErrors).length > 0) {
      setErrors(newErrors);
      return;
    }

    onSubmit(values);
  };

  const renderField = (field: FormField) => {
    const value = values[field.id];
    const error = errors[field.id];

    const commonStyles: React.CSSProperties = {
      width: '100%',
      padding: '8px 12px',
      borderRadius: '4px',
      border: error ? '2px solid #dc3545' : '1px solid #ced4da',
      fontSize: '14px',
      outline: 'none',
    };

    switch (field.type) {
      case 'text':
      case 'email':
      case 'number':
      case 'date':
        return (
          <input
            id={field.id}
            type={field.type}
            value={(value as string | number) || ''}
            onChange={(e) =>
              handleChange(
                field.id,
                field.type === 'number' ? parseFloat(e.target.value) : e.target.value
              )
            }
            placeholder={field.placeholder}
            required={field.required}
            style={commonStyles}
          />
        );

      case 'textarea':
        return (
          <textarea
            id={field.id}
            value={(value as string) || ''}
            onChange={(e) => handleChange(field.id, e.target.value)}
            placeholder={field.placeholder}
            required={field.required}
            rows={4}
            style={{ ...commonStyles, resize: 'vertical' }}
          />
        );

      case 'select':
        return (
          <select
            id={field.id}
            value={(value as string) || ''}
            onChange={(e) => handleChange(field.id, e.target.value)}
            required={field.required}
            style={commonStyles}
          >
            <option value="">Select...</option>
            {field.options?.map((option) => (
              <option key={option.value} value={option.value}>
                {option.label}
              </option>
            ))}
          </select>
        );

      case 'checkbox':
        return (
          <label style={{ display: 'flex', alignItems: 'center', cursor: 'pointer' }}>
            <input
              id={field.id}
              type="checkbox"
              checked={(value as boolean) || false}
              onChange={(e) => handleChange(field.id, e.target.checked)}
              style={{ marginRight: '8px', width: 'auto' }}
            />
            <span>{field.label}</span>
          </label>
        );

      default:
        return null;
    }
  };

  return (
    <div
      style={{
        backgroundColor: '#ffffff',
        border: '1px solid #dee2e6',
        borderRadius: '8px',
        padding: '20px',
        marginBottom: '16px',
      }}
    >
      <h3 style={{ marginTop: 0, marginBottom: '8px', fontSize: '18px' }}>{schema.title}</h3>
      {schema.description && (
        <p style={{ marginTop: 0, marginBottom: '16px', fontSize: '14px', color: '#6c757d' }}>
          {schema.description}
        </p>
      )}

      <form onSubmit={handleSubmit}>
        {schema.fields.map((field) => (
          <div key={field.id} style={{ marginBottom: '16px' }}>
            {field.type !== 'checkbox' && (
              <label
                htmlFor={field.id}
                style={{
                  display: 'block',
                  marginBottom: '4px',
                  fontSize: '14px',
                  fontWeight: 500,
                }}
              >
                {field.label}
                {field.required && <span style={{ color: '#dc3545' }}> *</span>}
              </label>
            )}
            {renderField(field)}
            {errors[field.id] && (
              <div style={{ color: '#dc3545', fontSize: '12px', marginTop: '4px' }}>
                {errors[field.id]}
              </div>
            )}
          </div>
        ))}

        <div style={{ display: 'flex', gap: '8px', marginTop: '20px' }}>
          <button
            type="submit"
            style={{
              flex: 1,
              padding: '10px 16px',
              backgroundColor: '#007bff',
              color: '#ffffff',
              border: 'none',
              borderRadius: '4px',
              fontSize: '14px',
              fontWeight: 500,
              cursor: 'pointer',
            }}
          >
            {schema.submitLabel || 'Submit'}
          </button>
          {onCancel && (
            <button
              type="button"
              onClick={onCancel}
              style={{
                flex: 1,
                padding: '10px 16px',
                backgroundColor: '#6c757d',
                color: '#ffffff',
                border: 'none',
                borderRadius: '4px',
                fontSize: '14px',
                fontWeight: 500,
                cursor: 'pointer',
              }}
            >
              Cancel
            </button>
          )}
        </div>
      </form>
    </div>
  );
};
