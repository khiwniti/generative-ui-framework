import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import { Message } from '../src/components/Message';
import type { Message as MessageType } from '../src/types';

describe('Message Component', () => {
  it('should render user message', () => {
    const message: MessageType = {
      id: '1',
      role: 'user',
      content: 'Hello from user',
      timestamp: new Date('2024-01-01T12:00:00'),
    };

    render(<Message message={message} />);

    expect(screen.getByText('Hello from user')).toBeInTheDocument();
    expect(screen.getByText('User')).toBeInTheDocument();
  });

  it('should render agent message', () => {
    const message: MessageType = {
      id: '2',
      role: 'agent',
      content: 'Hello from agent',
      timestamp: new Date('2024-01-01T12:00:00'),
    };

    render(<Message message={message} />);

    expect(screen.getByText('Hello from agent')).toBeInTheDocument();
    expect(screen.getByText('Agent')).toBeInTheDocument();
  });

  it('should render system message', () => {
    const message: MessageType = {
      id: '3',
      role: 'system',
      content: 'System notification',
      timestamp: new Date('2024-01-01T12:00:00'),
    };

    render(<Message message={message} />);

    expect(screen.getByText('System notification')).toBeInTheDocument();
    expect(screen.getByText('System')).toBeInTheDocument();
  });

  it('should display timestamp', () => {
    const message: MessageType = {
      id: '4',
      role: 'user',
      content: 'Test message',
      timestamp: new Date('2024-01-01T12:00:00'),
    };

    render(<Message message={message} />);

    const timestamp = screen.getByText(/12:00/);
    expect(timestamp).toBeInTheDocument();
  });

  it('should apply different styles for user and agent messages', () => {
    const userMessage: MessageType = {
      id: '5',
      role: 'user',
      content: 'User message',
      timestamp: new Date(),
    };

    const agentMessage: MessageType = {
      id: '6',
      role: 'agent',
      content: 'Agent message',
      timestamp: new Date(),
    };

    const { rerender } = render(<Message message={userMessage} />);
    const userElement = screen.getByText('User message').parentElement;

    rerender(<Message message={agentMessage} />);
    const agentElement = screen.getByText('Agent message').parentElement;

    // User and agent messages should have different background colors
    expect(userElement?.style.backgroundColor).not.toBe(agentElement?.style.backgroundColor);
  });

  it('should handle empty content', () => {
    const message: MessageType = {
      id: '7',
      role: 'agent',
      content: '',
      timestamp: new Date(),
    };

    render(<Message message={message} />);

    expect(screen.getByText('Agent')).toBeInTheDocument();
  });

  it('should handle long content', () => {
    const longContent = 'A'.repeat(500);
    const message: MessageType = {
      id: '8',
      role: 'user',
      content: longContent,
      timestamp: new Date(),
    };

    render(<Message message={message} />);

    expect(screen.getByText(longContent)).toBeInTheDocument();
  });

  it('should handle special characters in content', () => {
    const message: MessageType = {
      id: '9',
      role: 'agent',
      content: '<script>alert("xss")</script>',
      timestamp: new Date(),
    };

    render(<Message message={message} />);

    expect(screen.getByText('<script>alert("xss")</script>')).toBeInTheDocument();
  });
});
