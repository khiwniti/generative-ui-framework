import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { DynamicForm } from '../src/components/DynamicForm';
import type { FormSchema } from '../src/types';

describe('DynamicForm Component', () => {
  const basicFormSchema: FormSchema = {
    id: 'test-form',
    title: 'Test Form',
    description: 'A test form',
    fields: [
      {
        id: 'name',
        type: 'text',
        label: 'Name',
        placeholder: 'Enter name',
        required: true,
      },
      {
        id: 'email',
        type: 'email',
        label: 'Email',
        required: true,
      },
    ],
    submitLabel: 'Submit',
  };

  it('should render form title and description', () => {
    const onSubmit = vi.fn();
    render(<DynamicForm schema={basicFormSchema} onSubmit={onSubmit} />);

    expect(screen.getByText('Test Form')).toBeInTheDocument();
    expect(screen.getByText('A test form')).toBeInTheDocument();
  });

  it('should render all fields', () => {
    const onSubmit = vi.fn();
    render(<DynamicForm schema={basicFormSchema} onSubmit={onSubmit} />);

    expect(screen.getByLabelText(/Name/)).toBeInTheDocument();
    expect(screen.getByLabelText(/Email/)).toBeInTheDocument();
  });

  it('should render submit button with custom label', () => {
    const onSubmit = vi.fn();
    render(<DynamicForm schema={basicFormSchema} onSubmit={onSubmit} />);

    expect(screen.getByText('Submit')).toBeInTheDocument();
  });

  it('should render cancel button when onCancel provided', () => {
    const onSubmit = vi.fn();
    const onCancel = vi.fn();
    render(<DynamicForm schema={basicFormSchema} onSubmit={onSubmit} onCancel={onCancel} />);

    expect(screen.getByText('Cancel')).toBeInTheDocument();
  });

  it('should handle text input', async () => {
    const user = userEvent.setup();
    const onSubmit = vi.fn();
    render(<DynamicForm schema={basicFormSchema} onSubmit={onSubmit} />);

    const nameInput = screen.getByLabelText(/Name/) as HTMLInputElement;
    await user.type(nameInput, 'John Doe');

    expect(nameInput.value).toBe('John Doe');
  });

  it('should validate required fields', async () => {
    const user = userEvent.setup();
    const onSubmit = vi.fn();
    render(<DynamicForm schema={basicFormSchema} onSubmit={onSubmit} />);

    const submitButton = screen.getByText('Submit');
    await user.click(submitButton);

    expect(screen.getByText(/Name is required/)).toBeInTheDocument();
    expect(screen.getByText(/Email is required/)).toBeInTheDocument();
    expect(onSubmit).not.toHaveBeenCalled();
  });

  it('should submit form with valid data', async () => {
    const user = userEvent.setup();
    const onSubmit = vi.fn();
    render(<DynamicForm schema={basicFormSchema} onSubmit={onSubmit} />);

    const nameInput = screen.getByLabelText(/Name/);
    const emailInput = screen.getByLabelText(/Email/);

    await user.type(nameInput, 'John Doe');
    await user.type(emailInput, 'john@example.com');

    const submitButton = screen.getByText('Submit');
    await user.click(submitButton);

    expect(onSubmit).toHaveBeenCalledWith({
      name: 'John Doe',
      email: 'john@example.com',
    });
  });

  it('should handle textarea field', async () => {
    const user = userEvent.setup();
    const schema: FormSchema = {
      id: 'textarea-form',
      title: 'Textarea Form',
      fields: [
        {
          id: 'message',
          type: 'textarea',
          label: 'Message',
          placeholder: 'Enter message',
        },
      ],
    };

    const onSubmit = vi.fn();
    render(<DynamicForm schema={schema} onSubmit={onSubmit} />);

    const textarea = screen.getByLabelText(/Message/);
    await user.type(textarea, 'This is a long message');

    expect(textarea).toHaveValue('This is a long message');
  });

  it('should handle select field', async () => {
    const user = userEvent.setup();
    const schema: FormSchema = {
      id: 'select-form',
      title: 'Select Form',
      fields: [
        {
          id: 'country',
          type: 'select',
          label: 'Country',
          options: [
            { label: 'USA', value: 'us' },
            { label: 'Canada', value: 'ca' },
          ],
        },
      ],
    };

    const onSubmit = vi.fn();
    render(<DynamicForm schema={schema} onSubmit={onSubmit} />);

    const select = screen.getByLabelText(/Country/) as HTMLSelectElement;
    await user.selectOptions(select, 'ca');

    expect(select.value).toBe('ca');
  });

  it('should handle checkbox field', async () => {
    const user = userEvent.setup();
    const schema: FormSchema = {
      id: 'checkbox-form',
      title: 'Checkbox Form',
      fields: [
        {
          id: 'agree',
          type: 'checkbox',
          label: 'I agree to terms',
        },
      ],
    };

    const onSubmit = vi.fn();
    render(<DynamicForm schema={schema} onSubmit={onSubmit} />);

    const checkbox = screen.getByRole('checkbox') as HTMLInputElement;
    await user.click(checkbox);

    expect(checkbox.checked).toBe(true);
  });

  it('should handle number field', async () => {
    const user = userEvent.setup();
    const schema: FormSchema = {
      id: 'number-form',
      title: 'Number Form',
      fields: [
        {
          id: 'age',
          type: 'number',
          label: 'Age',
        },
      ],
    };

    const onSubmit = vi.fn();
    render(<DynamicForm schema={schema} onSubmit={onSubmit} />);

    const numberInput = screen.getByLabelText(/Age/);
    await user.type(numberInput, '25');

    expect(numberInput).toHaveValue(25);
  });

  it('should validate minLength', async () => {
    const user = userEvent.setup();
    const schema: FormSchema = {
      id: 'validation-form',
      title: 'Validation Form',
      fields: [
        {
          id: 'username',
          type: 'text',
          label: 'Username',
          required: true,
          validation: {
            minLength: 3,
          },
        },
      ],
    };

    const onSubmit = vi.fn();
    render(<DynamicForm schema={schema} onSubmit={onSubmit} />);

    const input = screen.getByLabelText(/Username/);
    await user.type(input, 'ab');

    const submitButton = screen.getByRole('button', { name: /submit/i });
    await user.click(submitButton);

    expect(screen.getByText(/must be at least 3 characters/)).toBeInTheDocument();
    expect(onSubmit).not.toHaveBeenCalled();
  });

  it('should validate maxLength', async () => {
    const user = userEvent.setup();
    const schema: FormSchema = {
      id: 'validation-form',
      title: 'Validation Form',
      fields: [
        {
          id: 'code',
          type: 'text',
          label: 'Code',
          required: true,
          validation: {
            maxLength: 5,
          },
        },
      ],
    };

    const onSubmit = vi.fn();
    render(<DynamicForm schema={schema} onSubmit={onSubmit} />);

    const input = screen.getByLabelText(/Code/);
    await user.type(input, 'ABCDEF');

    const submitButton = screen.getByRole('button', { name: /submit/i });
    await user.click(submitButton);

    expect(screen.getByText(/must be at most 5 characters/)).toBeInTheDocument();
    expect(onSubmit).not.toHaveBeenCalled();
  });

  it('should clear error when user starts typing', async () => {
    const user = userEvent.setup();
    const onSubmit = vi.fn();
    render(<DynamicForm schema={basicFormSchema} onSubmit={onSubmit} />);

    // Submit to trigger validation
    const submitButton = screen.getByText('Submit');
    await user.click(submitButton);

    expect(screen.getByText(/Name is required/)).toBeInTheDocument();

    // Start typing
    const nameInput = screen.getByLabelText(/Name/);
    await user.type(nameInput, 'J');

    await waitFor(() => {
      expect(screen.queryByText(/Name is required/)).not.toBeInTheDocument();
    });
  });

  it('should call onCancel when cancel button clicked', async () => {
    const user = userEvent.setup();
    const onSubmit = vi.fn();
    const onCancel = vi.fn();
    render(<DynamicForm schema={basicFormSchema} onSubmit={onSubmit} onCancel={onCancel} />);

    const cancelButton = screen.getByText('Cancel');
    await user.click(cancelButton);

    expect(onCancel).toHaveBeenCalled();
    expect(onSubmit).not.toHaveBeenCalled();
  });

  it('should handle date field', async () => {
    const user = userEvent.setup();
    const schema: FormSchema = {
      id: 'date-form',
      title: 'Date Form',
      fields: [
        {
          id: 'birthdate',
          type: 'date',
          label: 'Birthdate',
        },
      ],
    };

    const onSubmit = vi.fn();
    render(<DynamicForm schema={schema} onSubmit={onSubmit} />);

    const dateInput = screen.getByLabelText(/Birthdate/);
    await user.type(dateInput, '2000-01-01');

    expect(dateInput).toHaveValue('2000-01-01');
  });
});
