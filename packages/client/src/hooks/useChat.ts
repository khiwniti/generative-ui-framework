/**
 * useChat hook for interacting with AI agents in the Generative UI framework.
 *
 * Provides:
 * - sendMessage() to send prompts to the AI agent
 * - messages list (user + assistant)
 * - isGenerating state
 * - Tool call tracking
 * - Session history management
 */

import { useCallback, useEffect, useRef, useState } from "react";

// -- Types -------------------------------------------------------------------

export interface ChatMessage {
  role: "user" | "assistant" | "system";
  content: string;
  toolCalls?: ToolCall[];
  timestamp: number;
}

export interface ToolCall {
  name: string;
  arguments: Record<string, unknown>;
  result?: unknown;
}

export interface UseChatOptions {
  sessionId: string;
  baseUrl?: string;
}

export interface UseChatReturn {
  messages: ChatMessage[];
  isGenerating: boolean;
  error: string | null;
  sendMessage: (content: string) => Promise<void>;
  clearHistory: () => Promise<void>;
  sessionId: string;
}

// -- Hook --------------------------------------------------------------------

export function useChat({ sessionId, baseUrl }: UseChatOptions): UseChatReturn {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [isGenerating, setIsGenerating] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Prevent duplicate sends from React strict mode double-invoke
  const abortRef = useRef<AbortController | null>(null);

  const base = baseUrl ?? "";

  /**
   * Send a message to the AI agent.
   */
  const sendMessage = useCallback(
    async (content: string): Promise<void> => {
      if (!content.trim()) return;

      // Abort any in-flight request
      if (abortRef.current) {
        abortRef.current.abort();
      }
      const controller = new AbortController();
      abortRef.current = controller;

      // Optimistically add user message
      const userMsg: ChatMessage = {
        role: "user",
        content,
        timestamp: Date.now(),
      };
      setMessages((prev) => [...prev, userMsg]);
      setIsGenerating(true);
      setError(null);

      // Placeholder assistant message for streaming
      const assistantPlaceholder: ChatMessage = {
        role: "assistant",
        content: "",
        timestamp: Date.now(),
      };
      setMessages((prev) => [...prev, assistantPlaceholder]);

      try {
        const resp = await fetch(`${base}/api/chat/stream`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ session_id: sessionId, message: content }),
          signal: controller.signal,
        });

        if (!resp.ok) {
          const text = await resp.text();
          throw new Error(`Chat error ${resp.status}: ${text}`);
        }

        const reader = resp.body!.getReader();
        const decoder = new TextDecoder();
        let accText = "";
        const accTools: ToolCall[] = [];

        while (true) {
          const { done, value } = await reader.read();
          if (done) break;

          const chunk = decoder.decode(value, { stream: true });
          for (const line of chunk.split("\n")) {
            if (!line.startsWith("data: ")) continue;
            const raw = line.slice(6).trim();
            if (!raw || raw === "[DONE]") continue;

            try {
              const event = JSON.parse(raw);
              if (event.type === "text") {
                accText += event.chunk;
              } else if (event.type === "tool") {
                accTools.push({
                  name: event.name,
                  arguments: event.arguments ?? {},
                  result: event.result,
                });
              } else if (event.type === "error") {
                throw new Error(event.message);
              }
            } catch (parseErr) {
              // Legacy plain-text chunk fallback
              if (typeof raw === "string" && !raw.startsWith("{")) {
                accText += raw;
              }
            }

            setMessages((prev) => [
              ...prev.slice(0, -1),
              {
                role: "assistant",
                content: accText,
                toolCalls: accTools.length ? [...accTools] : undefined,
                timestamp: Date.now(),
              },
            ]);
          }
        }
      } catch (err: unknown) {
        if (err instanceof DOMException && err.name === "AbortError") return;
        const msg = err instanceof Error ? err.message : String(err);
        setError(msg);
        // Remove both optimistic messages on failure
        setMessages((prev) => prev.slice(0, -2));
      } finally {
        setIsGenerating(false);
      }
    },
    [base, sessionId],
  );

  /**
   * Clear conversation history on the server.
   */
  const clearHistory = useCallback(async (): Promise<void> => {
    try {
      await fetch(`${base}/api/chat/${sessionId}/history`, {
        method: "DELETE",
      });
      setMessages([]);
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : String(err);
      setError(msg);
    }
  }, [base, sessionId]);

  /**
   * Load existing conversation history on mount.
   */
  useEffect(() => {
    let cancelled = false;

    fetch(`${base}/api/chat/${sessionId}/history`)
      .then((r) => (r.ok ? r.json() : null))
      .then((data) => {
        if (cancelled) return;
        if (data?.messages?.length) {
          setMessages(
            data.messages.map((m: { role: string; content: string }) => ({
              role: m.role as ChatMessage["role"],
              content: m.content,
              timestamp: Date.now(),
            })),
          );
        }
      })
      .catch(() => {
        // History unavailable -- start fresh
      });

    return () => {
      cancelled = true;
    };
  }, [base, sessionId]);

  // Cleanup abort controller on unmount
  useEffect(() => {
    return () => {
      abortRef.current?.abort();
    };
  }, []);

  return {
    messages,
    isGenerating,
    error,
    sendMessage,
    clearHistory,
    sessionId,
  };
}
