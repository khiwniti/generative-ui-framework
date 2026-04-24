import React, { memo } from 'react';
import { Message as MessageType } from '../types';

interface MessageProps {
  message: MessageType;
}

export const Message: React.FC<MessageProps> = memo(({ message }) => {
  const isUser = message.role === 'user';
  const isSystem = message.role === 'system';

  return (
    <div
      style={{
        display: 'flex',
        justifyContent: isUser ? 'flex-end' : 'flex-start',
        marginBottom: '12px',
      }}
    >
      <div
        style={{
          maxWidth: '70%',
          padding: '12px 16px',
          borderRadius: '12px',
          backgroundColor: isSystem
            ? '#f0f0f0'
            : isUser
            ? '#007bff'
            : '#e9ecef',
          color: isUser ? '#ffffff' : '#000000',
          fontSize: isSystem ? '12px' : '14px',
          fontStyle: isSystem ? 'italic' : 'normal',
        }}
      >
        <div style={{ fontWeight: 500, marginBottom: '4px', fontSize: '12px', opacity: 0.7 }}>
          {message.role.charAt(0).toUpperCase() + message.role.slice(1)}
        </div>
        <div>{message.content}</div>
        <div style={{ fontSize: '10px', marginTop: '4px', opacity: 0.6 }}>
          {message.timestamp.toLocaleTimeString()}
        </div>
      </div>
    </div>
  );
});
