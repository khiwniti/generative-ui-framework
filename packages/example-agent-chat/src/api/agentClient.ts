import { Message, FormSchema } from '../types';

/**
 * Agent API client for backend communication
 */

export interface AgentResponse {
  response: string;
  actions?: AgentAction[];
  session_id: string;
  timestamp: string;
}

export interface AgentAction {
  action: string;
  parameters: Record<string, unknown>;
  result?: unknown;
}

export interface SendMessageRequest {
  message: string;
  session_id: string;
  context?: Record<string, unknown>;
}

export interface SessionHistoryResponse {
  session_id: string;
  messages: Array<{
    role: 'user' | 'assistant' | 'system';
    content: string;
    timestamp: string;
  }>;
  created_at: string;
  updated_at: string;
}

/**
 * Agent API client configuration
 */
class AgentClient {
  private baseUrl: string;
  private wsUrl: string;
  private ws: WebSocket | null = null;
  private reconnectAttempts = 0;
  private maxReconnectAttempts = 5;
  private reconnectDelay = 1000;

  constructor() {
    // Use environment variables with fallback to localhost
    this.baseUrl = import.meta.env.VITE_BACKEND_URL || 'http://localhost:8000';
    this.wsUrl = import.meta.env.VITE_WS_URL || 'ws://localhost:8000';
  }

  /**
   * Send a message to the agent
   */
  async sendMessage(
    message: string,
    sessionId: string,
    context?: Record<string, unknown>
  ): Promise<AgentResponse> {
    try {
      const response = await fetch(`${this.baseUrl}/chat/message`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          message,
          session_id: sessionId,
          context,
        } as SendMessageRequest),
      });

      if (!response.ok) {
        const error = await response.json();
        throw new Error(error.detail || 'Failed to send message');
      }

      return response.json();
    } catch (error) {
      console.error('Error sending message:', error);
      throw error;
    }
  }

  /**
   * Get session history
   */
  async getSessionHistory(sessionId: string): Promise<SessionHistoryResponse> {
    try {
      const response = await fetch(`${this.baseUrl}/chat/session/${sessionId}`, {
        method: 'GET',
        headers: {
          'Content-Type': 'application/json',
        },
      });

      if (!response.ok) {
        const error = await response.json();
        throw new Error(error.detail || 'Failed to get session history');
      }

      return response.json();
    } catch (error) {
      console.error('Error getting session history:', error);
      throw error;
    }
  }

  /**
   * Delete a session
   */
  async deleteSession(sessionId: string): Promise<void> {
    try {
      const response = await fetch(`${this.baseUrl}/chat/session/${sessionId}`, {
        method: 'DELETE',
      });

      if (!response.ok) {
        const error = await response.json();
        throw new Error(error.detail || 'Failed to delete session');
      }
    } catch (error) {
      console.error('Error deleting session:', error);
      throw error;
    }
  }

  /**
   * Connect to WebSocket for streaming responses
   */
  connectWebSocket(
    sessionId: string,
    onMessage: (message: string) => void,
    onError?: (error: Event) => void,
    onClose?: (event: CloseEvent) => void
  ): void {
    const url = `${this.wsUrl}/chat/stream?session_id=${sessionId}`;

    try {
      this.ws = new WebSocket(url);

      this.ws.onopen = () => {
        console.log('WebSocket connected');
        this.reconnectAttempts = 0;
      };

      this.ws.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);
          if (data.chunk) {
            onMessage(data.chunk);
          }
        } catch (error) {
          console.error('Error parsing WebSocket message:', error);
        }
      };

      this.ws.onerror = (event) => {
        console.error('WebSocket error:', event);
        if (onError) onError(event);
      };

      this.ws.onclose = (event) => {
        console.log('WebSocket closed:', event);
        if (onClose) onClose(event);

        // Attempt reconnection with exponential backoff
        if (this.reconnectAttempts < this.maxReconnectAttempts) {
          const delay = this.reconnectDelay * Math.pow(2, this.reconnectAttempts);
          console.log(`Reconnecting in ${delay}ms...`);
          setTimeout(() => {
            this.reconnectAttempts++;
            this.connectWebSocket(sessionId, onMessage, onError, onClose);
          }, delay);
        }
      };
    } catch (error) {
      console.error('Error connecting WebSocket:', error);
    }
  }

  /**
   * Send a message via WebSocket
   */
  sendWebSocketMessage(message: string): void {
    if (this.ws && this.ws.readyState === WebSocket.OPEN) {
      this.ws.send(JSON.stringify({ message }));
    } else {
      console.error('WebSocket is not connected');
    }
  }

  /**
   * Close WebSocket connection
   */
  closeWebSocket(): void {
    if (this.ws) {
      this.ws.close();
      this.ws = null;
    }
  }

  /**
   * Check if WebSocket is connected
   */
  isWebSocketConnected(): boolean {
    return this.ws !== null && this.ws.readyState === WebSocket.OPEN;
  }
}

// Export singleton instance
export const agentClient = new AgentClient();
