import React, { useState, useRef, useEffect } from 'react';
import { useAgentChat } from '../hooks/useAgentChat';
import { Message } from './Message';
import { DynamicForm } from './DynamicForm';

interface AgentChatProps {
  sessionId?: string;
  onFormSubmit?: (formId: string, values: Record<string, unknown>) => void;
}

export const AgentChat: React.FC<AgentChatProps> = ({
  sessionId = crypto.randomUUID(),
  onFormSubmit,
}) => {
  const { session, sendMessage, submitForm, clearForm } = useAgentChat(sessionId);
  const [inputValue, setInputValue] = useState('');
  const messagesEndRef = useRef<HTMLDivElement>(null);

  // Auto-scroll to bottom when new messages arrive
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [session.messages, session.currentForm]);

  const handleSend = () => {
    if (inputValue.trim()) {
      sendMessage(inputValue);
      setInputValue('');
    }
  };

  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  const handleFormSubmit = (values: Record<string, unknown>) => {
    submitForm(values);
    if (onFormSubmit && session.currentForm) {
      onFormSubmit(session.currentForm.id, values);
    }
  };

  return (
    <div
      style={{
        display: 'flex',
        flexDirection: 'column',
        height: '600px',
        maxWidth: '800px',
        margin: '0 auto',
        border: '1px solid #dee2e6',
        borderRadius: '8px',
        overflow: 'hidden',
        backgroundColor: '#ffffff',
      }}
    >
      {/* Header */}
      <div
        style={{
          padding: '16px',
          backgroundColor: '#007bff',
          color: '#ffffff',
          borderBottom: '1px solid #dee2e6',
        }}
      >
        <h2 style={{ margin: 0, fontSize: '18px', fontWeight: 600 }}>Agent Chat</h2>
        <div style={{ fontSize: '12px', opacity: 0.9, marginTop: '4px' }}>
          Session: {sessionId.slice(0, 8)}...
        </div>
      </div>

      {/* Messages Area */}
      <div
        style={{
          flex: 1,
          overflowY: 'auto',
          padding: '16px',
          backgroundColor: '#f8f9fa',
        }}
      >
        {session.messages.length === 0 && (
          <div
            style={{
              textAlign: 'center',
              color: '#6c757d',
              marginTop: '40px',
              fontSize: '14px',
            }}
          >
            Start a conversation with the agent...
          </div>
        )}

        {session.messages.map((message) => (
          <Message key={message.id} message={message} />
        ))}

        {/* Current Form */}
        {session.currentForm && (
          <DynamicForm
            schema={session.currentForm}
            onSubmit={handleFormSubmit}
            onCancel={clearForm}
          />
        )}

        {/* Typing Indicator */}
        {session.isAgentTyping && (
          <div style={{ display: 'flex', justifyContent: 'flex-start', marginBottom: '12px' }}>
            <div
              style={{
                padding: '12px 16px',
                borderRadius: '12px',
                backgroundColor: '#e9ecef',
                fontSize: '14px',
              }}
            >
              <div style={{ display: 'flex', gap: '4px', alignItems: 'center' }}>
                <span>Agent is typing</span>
                <span className="typing-dots">
                  <span style={{ animation: 'blink 1.4s infinite' }}>.</span>
                  <span style={{ animation: 'blink 1.4s infinite 0.2s' }}>.</span>
                  <span style={{ animation: 'blink 1.4s infinite 0.4s' }}>.</span>
                </span>
              </div>
            </div>
          </div>
        )}

        <div ref={messagesEndRef} />
      </div>

      {/* Input Area */}
      <div
        style={{
          padding: '16px',
          borderTop: '1px solid #dee2e6',
          backgroundColor: '#ffffff',
        }}
      >
        <div style={{ display: 'flex', gap: '8px' }}>
          <input
            type="text"
            value={inputValue}
            onChange={(e) => setInputValue(e.target.value)}
            onKeyPress={handleKeyPress}
            placeholder="Type your message..."
            disabled={session.isAgentTyping}
            style={{
              flex: 1,
              padding: '10px 12px',
              borderRadius: '4px',
              border: '1px solid #ced4da',
              fontSize: '14px',
              outline: 'none',
            }}
          />
          <button
            onClick={handleSend}
            disabled={!inputValue.trim() || session.isAgentTyping}
            style={{
              padding: '10px 20px',
              backgroundColor: inputValue.trim() && !session.isAgentTyping ? '#007bff' : '#6c757d',
              color: '#ffffff',
              border: 'none',
              borderRadius: '4px',
              fontSize: '14px',
              fontWeight: 500,
              cursor: inputValue.trim() && !session.isAgentTyping ? 'pointer' : 'not-allowed',
            }}
          >
            Send
          </button>
        </div>
      </div>

      <style>{`
        @keyframes blink {
          0%, 20% { opacity: 0; }
          50% { opacity: 1; }
          100% { opacity: 0; }
        }
      `}</style>
    </div>
  );
};
