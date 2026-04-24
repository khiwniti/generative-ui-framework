/**
 * useAgent Hook
 *
 * Core hook for connecting to and interacting with AI agents.
 * Based on CopilotKit's proven patterns for real-time agent communication.
 *
 * @example
 * ```tsx
 * function ChatComponent() {
 *   const { run, visibleMessages, isRunning } = useAgent({ agentId: 'demo' });
 *
 *   return (
 *     <div>
 *       {visibleMessages.map(msg => (
 *         <div key={msg.id}>{msg.content}</div>
 *       ))}
 *       <button onClick={() => run('Create a button')}>
 *         {isRunning ? 'Processing...' : 'Send'}
 *       </button>
 *     </div>
 *   );
 * }
 * ```
 */

import { useEffect, useReducer, useCallback, useMemo, useRef } from 'react';
import {
  AgentClient,
  createAgentClient,
  AgentConfig,
  Message,
  ToolCall,
  AgentConnectionState,
} from '../../protocol';

// ============================================================================
// Types
// ============================================================================

/**
 * Configuration for useAgent hook
 */
export interface UseAgentProps {
  /** Agent identifier */
  agentId: string;
  /** Optional session ID for conversation persistence */
  sessionId?: string;
  /** Backend URL (defaults to window.location.origin) */
  baseUrl?: string;
  /** Authentication token */
  authToken?: string;
  /** Whether to auto-connect on mount */
  autoConnect?: boolean;
  /** Whether to auto-reconnect on disconnect */
  autoReconnect?: boolean;
  /** Callback when connection state changes */
  onConnectionChange?: (state: AgentConnectionState) => void;
  /** Callback when a new message is received */
  onMessage?: (message: Message) => void;
  /** Callback when a tool is called */
  onToolCall?: (toolCall: ToolCall) => void;
  /** Callback when an error occurs */
  onError?: (error: Error) => void;
}

/**
 * Return type for useAgent hook
 */
export interface UseAgentReturn {
  /** The agent client instance */
  agent: AgentClient;
  /** Connection state */
  connectionState: AgentConnectionState;
  /** Whether connected to agent */
  isConnected: boolean;
  /** Whether agent is currently processing */
  isRunning: boolean;
  /** User and assistant messages only */
  visibleMessages: Message[];
  /** All messages including tool and system */
  allMessages: Message[];
  /** Current tool calls in progress */
  toolCalls: ToolCall[];
  /** Shared state synchronized with agent */
  sharedState: Record<string, unknown>;
  /** Current error if any */
  error: string | undefined;
  /** Connect to the agent */
  connect: () => Promise<void>;
  /** Disconnect from the agent */
  disconnect: () => void;
  /** Send a message to the agent */
  run: (message: string) => Promise<void>;
  /** Update shared state */
  setState: (update: Record<string, unknown>) => Promise<void>;
  /** Reset the conversation */
  reset: () => void;
}

// ============================================================================
// Hook Implementation
// ============================================================================

/**
 * Core hook for agent interaction
 */
export function useAgent(props: UseAgentProps): UseAgentReturn {
  const {
    agentId,
    sessionId,
    baseUrl = typeof window !== 'undefined' ? window.location.origin : 'http://localhost:8000',
    authToken,
    autoConnect = true,
    autoReconnect = true,
    onConnectionChange,
    onMessage,
    onToolCall,
    onError,
  } = props;

  // Force update mechanism (CopilotKit pattern)
  const [, forceUpdate] = useReducer((x) => x + 1, 0);

  // Stable references
  const callbacksRef = useRef({ onConnectionChange, onMessage, onToolCall, onError });
  callbacksRef.current = { onConnectionChange, onMessage, onToolCall, onError };

  // Create agent client
  const agent = useMemo(() => {
    const config: AgentConfig = {
      agentId,
      baseUrl,
      sessionId,
      authToken,
      reconnect: {
        enabled: autoReconnect,
        maxAttempts: 5,
        baseDelay: 1000,
        maxDelay: 32000,
      },
    };
    return createAgentClient(config);
  }, [agentId, baseUrl, sessionId, authToken, autoReconnect]);

  // Set up callbacks and subscriptions
  useEffect(() => {
    agent.setCallbacks({
      onStateChange: () => forceUpdate(),
      onConnectionChange: (state) => {
        forceUpdate();
        callbacksRef.current.onConnectionChange?.(state);
      },
      onMessage: (message) => {
        forceUpdate();
        callbacksRef.current.onMessage?.(message);
      },
      onToolCall: (toolCall) => {
        forceUpdate();
        callbacksRef.current.onToolCall?.(toolCall);
      },
      onError: (error) => {
        forceUpdate();
        callbacksRef.current.onError?.(error);
      },
    });

    // Auto-connect if enabled
    if (autoConnect) {
      agent.connect().catch(error => {
        console.error('Failed to connect to agent:', error);
        callbacksRef.current.onError?.(error);
      });
    }

    // Cleanup on unmount
    return () => {
      agent.disconnect();
    };
  }, [agent, autoConnect]);

  // Memoized callbacks
  const connect = useCallback(async () => {
    await agent.connect();
  }, [agent]);

  const disconnect = useCallback(() => {
    agent.disconnect();
  }, [agent]);

  const run = useCallback(async (message: string) => {
    await agent.run(message);
  }, [agent]);

  const setState = useCallback(async (update: Record<string, unknown>) => {
    await agent.setState(update);
  }, [agent]);

  const reset = useCallback(() => {
    // Disconnect and reconnect to reset state
    agent.disconnect();
    setTimeout(() => {
      agent.connect().catch(console.error);
    }, 100);
  }, [agent]);

  // Get current state
  const currentState = agent.currentState;
  const toolCalls = useMemo(
    () => Array.from(currentState.toolCalls.values()),
    [currentState.toolCalls]
  );

  return {
    agent,
    connectionState: currentState.connectionState,
    isConnected: currentState.connectionState === 'connected',
    isRunning: currentState.isRunning,
    visibleMessages: agent.visibleMessages,
    allMessages: agent.allMessages,
    toolCalls,
    sharedState: agent.sharedState,
    error: currentState.error,
    connect,
    disconnect,
    run,
    setState,
    reset,
  };
}

export default useAgent;
