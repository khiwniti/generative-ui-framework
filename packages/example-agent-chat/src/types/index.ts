/**
 * Message types for agent chat
 */
export interface Message {
  id: string;
  role: 'user' | 'agent' | 'system';
  content: string;
  timestamp: Date;
  metadata?: Record<string, unknown>;
}

/**
 * Form field definition for dynamic forms
 */
export interface FormField {
  id: string;
  type: 'text' | 'email' | 'number' | 'select' | 'textarea' | 'checkbox' | 'date';
  label: string;
  placeholder?: string;
  required?: boolean;
  options?: Array<{ label: string; value: string }>;
  validation?: {
    pattern?: string;
    min?: number;
    max?: number;
    minLength?: number;
    maxLength?: number;
  };
}

/**
 * Form schema for agent-generated forms
 */
export interface FormSchema {
  id: string;
  title: string;
  description?: string;
  fields: FormField[];
  submitLabel?: string;
}

/**
 * Form submission data
 */
export interface FormData {
  formId: string;
  values: Record<string, unknown>;
  timestamp: Date;
}

/**
 * Agent action types
 */
export type AgentAction =
  | { type: 'message'; content: string }
  | { type: 'form'; schema: FormSchema }
  | { type: 'form_prefill'; formId: string; values: Record<string, unknown> }
  | { type: 'form_submit'; data: FormData }
  | { type: 'typing'; isTyping: boolean };

/**
 * Chat session state
 */
export interface ChatSession {
  id: string;
  messages: Message[];
  currentForm?: FormSchema;
  formData: Record<string, FormData>;
  isAgentTyping: boolean;
}
