/**
 * ControlIndicator -- Human Interlude UI widget
 *
 * Shows current control state ("AI Driving" / "Human Control")
 * with buttons to take control or return control to the AI.
 *
 * Listens for HUMAN_INTERLUDE_START and HUMAN_INTERLUDE_END
 * broadcast events from the server.
 */

import { useState, useEffect, useCallback } from "react";
import { useGenerativeUI } from "./GenerativeUIProvider";
import { MessageType } from "../types";

export type ControlMode = "agent" | "human" | "loading";

export interface ControlIndicatorProps {
  /** Custom class name for the container */
  className?: string;
  /** Override button labels */
  labels?: {
    agentControl?: string;
    humanControl?: string;
    takeControl?: string;
    returnToAI?: string;
  };
}

/**
 * ControlIndicator overlay widget.
 * Renders a small status pill with a takeover/return button.
 */
export function ControlIndicator({
  className,
  labels,
}: ControlIndicatorProps) {
  const { wsClient } = useGenerativeUI();
  const [mode, setMode] = useState<ControlMode>("agent");
  const [busy, setBusy] = useState(false);

  // Listen for interlude broadcast events
  useEffect(() => {
    if (!wsClient) return;

    const handleStart = () => setMode("human");
    const handleEnd = () => setMode("agent");

    const unsubStart = wsClient.on(MessageType.HUMAN_INTERLUDE_START, handleStart);
    const unsubEnd = wsClient.on(MessageType.HUMAN_INTERLUDE_END, handleEnd);

    return () => {
      unsubStart();
      unsubEnd();
    };
  }, [wsClient]);

  const handleTakeControl = useCallback(async () => {
    if (!wsClient || busy) return;
    setBusy(true);
    try {
      wsClient.send({
        type: MessageType.CONTROL_TAKEOVER,
        data: { reason: "User requested manual control" },
      });
    } finally {
      setBusy(false);
    }
  }, [wsClient, busy]);

  const handleReturnToAI = useCallback(async () => {
    if (!wsClient || busy) return;
    setBusy(true);
    try {
      wsClient.send({
        type: MessageType.CONTROL_RETURN,
      });
    } finally {
      setBusy(false);
    }
  }, [wsClient, busy]);

  if (!wsClient) return null;

  const isHuman = mode === "human";

  return (
    <div
      className={`generative-control-indicator ${isHuman ? "human" : "agent"} ${className ?? ""}`}
      style={{
        position: "fixed",
        bottom: 16,
        right: 16,
        display: "flex",
        alignItems: "center",
        gap: 8,
        padding: "6px 14px",
        borderRadius: 20,
        fontSize: 13,
        fontWeight: 500,
        background: isHuman ? "#fef3c7" : "#ecfdf5",
        color: isHuman ? "#92400e" : "#065f46",
        border: `1px solid ${isHuman ? "#f59e0b" : "#10b981"}`,
        zIndex: 9999,
        boxShadow: "0 2px 8px rgba(0,0,0,0.1)",
      }}
    >
      {/* Status indicator dot */}
      <span
        style={{
          width: 8,
          height: 8,
          borderRadius: "50%",
          background: isHuman ? "#f59e0b" : "#10b981",
          flexShrink: 0,
        }}
      />
      <span>
        {isHuman
          ? labels?.humanControl ?? "Human Control"
          : labels?.agentControl ?? "AI Driving"}
      </span>

      {/* Action button */}
      <button
        onClick={isHuman ? handleReturnToAI : handleTakeControl}
        disabled={busy}
        style={{
          marginLeft: 4,
          padding: "2px 10px",
          borderRadius: 12,
          border: `1px solid ${isHuman ? "#f59e0b" : "#10b981"}`,
          background: isHuman ? "#fbbf24" : "#34d399",
          color: "#fff",
          fontSize: 12,
          fontWeight: 600,
          cursor: busy ? "wait" : "pointer",
          opacity: busy ? 0.6 : 1,
        }}
      >
        {busy
          ? "..."
          : isHuman
            ? labels?.returnToAI ?? "Return to AI"
            : labels?.takeControl ?? "Take Control"}
      </button>
    </div>
  );
}
