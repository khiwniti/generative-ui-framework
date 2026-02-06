import { describe, it, expect } from 'vitest';
import { renderHook, act } from '@testing-library/react';
import { useAgentChat } from '../src/hooks/useAgentChat';

describe('useAgentChat', () => {
  it('should initialize with empty session', () => {
    const { result } = renderHook(() => useAgentChat('test-session'));

    expect(result.current.session.id).toBe('test-session');
    expect(result.current.session.messages).toEqual([]);
    expect(result.current.session.formData).toEqual({});
    expect(result.current.session.isAgentTyping).toBe(false);
    expect(result.current.session.currentForm).toBeUndefined();
  });

  it('should add user message', () => {
    const { result } = renderHook(() => useAgentChat('test-session'));

    act(() => {
      result.current.addMessage({ role: 'user', content: 'Hello' });
    });

    expect(result.current.session.messages).toHaveLength(1);
    expect(result.current.session.messages[0].role).toBe('user');
    expect(result.current.session.messages[0].content).toBe('Hello');
    expect(result.current.session.messages[0].id).toBeTruthy();
    expect(result.current.session.messages[0].timestamp).toBeInstanceOf(Date);
  });

  it('should add agent message', () => {
    const { result } = renderHook(() => useAgentChat('test-session'));

    act(() => {
      result.current.addMessage({ role: 'agent', content: 'Hi there!' });
    });

    expect(result.current.session.messages).toHaveLength(1);
    expect(result.current.session.messages[0].role).toBe('agent');
    expect(result.current.session.messages[0].content).toBe('Hi there!');
  });

  it('should show form', () => {
    const { result } = renderHook(() => useAgentChat('test-session'));

    const formSchema = {
      id: 'test-form',
      title: 'Test Form',
      fields: [
        {
          id: 'name',
          type: 'text' as const,
          label: 'Name',
          required: true,
        },
      ],
    };

    act(() => {
      result.current.showForm(formSchema);
    });

    expect(result.current.session.currentForm).toEqual(formSchema);
    expect(result.current.session.messages).toHaveLength(1);
    expect(result.current.session.messages[0].role).toBe('system');
    expect(result.current.session.messages[0].content).toContain('Test Form');
  });

  it('should submit form and clear it', () => {
    const { result } = renderHook(() => useAgentChat('test-session'));

    const formSchema = {
      id: 'test-form',
      title: 'Test Form',
      fields: [],
    };

    act(() => {
      result.current.showForm(formSchema);
    });

    const formValues = { name: 'John Doe', email: 'john@example.com' };

    act(() => {
      result.current.submitForm(formValues);
    });

    expect(result.current.session.currentForm).toBeUndefined();
    expect(result.current.session.formData['test-form']).toBeDefined();
    expect(result.current.session.formData['test-form'].values).toEqual(formValues);
    expect(result.current.session.messages.some((m) => m.role === 'user')).toBe(true);
  });

  it('should clear form without submitting', () => {
    const { result } = renderHook(() => useAgentChat('test-session'));

    const formSchema = {
      id: 'test-form',
      title: 'Test Form',
      fields: [],
    };

    act(() => {
      result.current.showForm(formSchema);
    });

    act(() => {
      result.current.clearForm();
    });

    expect(result.current.session.currentForm).toBeUndefined();
    expect(result.current.session.formData).toEqual({});
  });

  it('should clear entire session', () => {
    const { result } = renderHook(() => useAgentChat('test-session'));

    act(() => {
      result.current.addMessage({ role: 'user', content: 'Hello' });
      result.current.showForm({
        id: 'test-form',
        title: 'Test Form',
        fields: [],
      });
    });

    act(() => {
      result.current.clearSession();
    });

    expect(result.current.session.messages).toEqual([]);
    expect(result.current.session.formData).toEqual({});
    expect(result.current.session.currentForm).toBeUndefined();
  });

  it('should handle multiple messages in sequence', () => {
    const { result } = renderHook(() => useAgentChat('test-session'));

    act(() => {
      result.current.addMessage({ role: 'user', content: 'Message 1' });
      result.current.addMessage({ role: 'agent', content: 'Response 1' });
      result.current.addMessage({ role: 'user', content: 'Message 2' });
    });

    expect(result.current.session.messages).toHaveLength(3);
    expect(result.current.session.messages[0].content).toBe('Message 1');
    expect(result.current.session.messages[1].content).toBe('Response 1');
    expect(result.current.session.messages[2].content).toBe('Message 2');
  });

  it('should preserve message order', () => {
    const { result } = renderHook(() => useAgentChat('test-session'));

    const messages = ['First', 'Second', 'Third', 'Fourth'];

    act(() => {
      messages.forEach((content) => {
        result.current.addMessage({ role: 'user', content });
      });
    });

    expect(result.current.session.messages).toHaveLength(4);
    result.current.session.messages.forEach((message, index) => {
      expect(message.content).toBe(messages[index]);
    });
  });

  it('should handle message metadata', () => {
    const { result } = renderHook(() => useAgentChat('test-session'));

    const metadata = { source: 'test', confidence: 0.95 };

    act(() => {
      result.current.addMessage({
        role: 'agent',
        content: 'Response with metadata',
        metadata,
      });
    });

    expect(result.current.session.messages[0].metadata).toEqual(metadata);
  });
});
