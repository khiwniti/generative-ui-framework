import { useState, useCallback, useEffect } from 'react';
import { Message, FormSchema, FormData, ChatSession } from '../types';
import { agentClient, AgentAction } from '../api/agentClient';

/**
 * Custom hook for managing agent chat session
 */
export function useAgentChat(sessionId: string) {
  const [session, setSession] = useState<ChatSession>({
    id: sessionId,
    messages: [],
    formData: {},
    isAgentTyping: false,
  });
  const [error, setError] = useState<string | null>(null);
  const [isConnected, setIsConnected] = useState(false);

  // Load session history on mount
  useEffect(() => {
    const loadHistory = async () => {
      try {
        const history = await agentClient.getSessionHistory(sessionId);
        const messages: Message[] = history.messages.map((msg) => ({
          id: crypto.randomUUID(),
          role: msg.role === 'assistant' ? 'agent' : msg.role,
          content: msg.content,
          timestamp: new Date(msg.timestamp),
        }));
        setSession((prev) => ({ ...prev, messages }));
        setIsConnected(true);
      } catch (err) {
        console.warn('No existing session history, starting fresh');
        setIsConnected(true);
      }
    };
    loadHistory();
  }, [sessionId]);

  const addMessage = useCallback((message: Omit<Message, 'id' | 'timestamp'>) => {
    const newMessage: Message = {
      ...message,
      id: crypto.randomUUID(),
      timestamp: new Date(),
    };

    setSession((prev) => ({
      ...prev,
      messages: [...prev.messages, newMessage],
    }));

    return newMessage;
  }, []);

  const processAgentActions = useCallback((actions: AgentAction[]) => {
    actions.forEach((action) => {
      switch (action.action) {
        case 'create_component':
          // Show form if component is a form
          if (action.parameters.type === 'form') {
            const schema = action.parameters.props as FormSchema;
            setSession((prev) => ({ ...prev, currentForm: schema }));
            addMessage({
              role: 'system',
              content: `Form displayed: ${schema.title || 'Untitled Form'}`,
            });
          }
          break;
        case 'show_notification':
          addMessage({
            role: 'system',
            content: action.parameters.message as string,
          });
          break;
        default:
          console.log('Unhandled action:', action);
      }
    });
  }, [addMessage]);

  const sendMessage = useCallback(
    async (content: string) => {
      // Clear any previous errors
      setError(null);

      // Add user message
      addMessage({ role: 'user', content });

      // Set agent typing indicator
      setSession((prev) => ({ ...prev, isAgentTyping: true }));

      try {
        // Send message to agent backend
        const response = await agentClient.sendMessage(content, sessionId, {
          formData: session.formData,
        });

        // Add agent response
        addMessage({ role: 'agent', content: response.response });

        // Process any actions returned by agent
        if (response.actions && response.actions.length > 0) {
          processAgentActions(response.actions);
        }
      } catch (err) {
        const errorMessage = err instanceof Error ? err.message : 'Failed to send message';
        setError(errorMessage);
        addMessage({
          role: 'system',
          content: `Error: ${errorMessage}. Please try again.`,
        });
      } finally {
        setSession((prev) => ({ ...prev, isAgentTyping: false }));
      }
    },
    [addMessage, sessionId, session.formData, processAgentActions]
  );

  const showForm = useCallback((schema: FormSchema) => {
    setSession((prev) => ({
      ...prev,
      currentForm: schema,
    }));

    // Add system message indicating form was shown
    addMessage({
      role: 'system',
      content: `Form displayed: ${schema.title}`,
    });
  }, [addMessage]);

  const submitForm = useCallback(
    (values: Record<string, unknown>) => {
      if (!session.currentForm) return;

      const formData: FormData = {
        formId: session.currentForm.id,
        values,
        timestamp: new Date(),
      };

      setSession((prev) => ({
        ...prev,
        formData: {
          ...prev.formData,
          [formData.formId]: formData,
        },
        currentForm: undefined,
      }));

      // Add user message indicating form was submitted
      addMessage({
        role: 'user',
        content: `Submitted form: ${session.currentForm.title}`,
        metadata: { formData },
      });

      // Trigger agent response to form submission
      setSession((prev) => ({ ...prev, isAgentTyping: true }));
      setTimeout(() => {
        setSession((prev) => ({ ...prev, isAgentTyping: false }));
      }, 1000);
    },
    [session.currentForm, addMessage]
  );

  const clearForm = useCallback(() => {
    setSession((prev) => ({
      ...prev,
      currentForm: undefined,
    }));
  }, []);

  const clearSession = useCallback(() => {
    setSession({
      id: sessionId,
      messages: [],
      formData: {},
      isAgentTyping: false,
    });
  }, [sessionId]);

  return {
    session,
    sendMessage,
    showForm,
    submitForm,
    clearForm,
    clearSession,
    addMessage,
    error,
    isConnected,
  };
}
