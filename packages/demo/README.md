# Generative UI Demo

AI-powered form filling agent chat prototype built with the Generative UI Framework.

## Quick Start

### 1. Start the backend server

```bash
cd packages/server
source .venv/bin/activate
uvicorn src.main:app --reload --host 0.0.0.0 --port 8000
```

> Without `NVIDIA_API_KEY` set, the server runs in stub mode (echoes prompts back).
> Set `NVIDIA_API_KEY` in `.env` for real NIM component generation.

### 2. Start the demo frontend

```bash
cd packages/demo
pnpm dev
```

Open http://localhost:3000

## What You'll See

**Left Panel (Chat):**
- AI agent chat interface with message bubbles
- Tool call badges showing component creation actions
- Suggestion chips for quick prompts
- Typing indicator when agent is thinking

**Right Panel (Live Preview):**
- Generated UI components rendered in real-time
- Each tool call result displayed as a card
- Component type and arguments shown

**Bottom-Right (Human Interlude):**
- Control indicator pill showing "AI Driving" or "Human Control"
- "Take Control" button to pause AI and manually edit
- "Return to AI" button to hand control back

## Architecture

This demo uses all four phases of the Generative UI Framework:

| Phase | Feature | Used |
|-------|---------|------|
| 1 | NIM Pipeline + Chat API | `useChat` hook, `POST /api/chat` |
| 2 | Shared State System | `GenerativeUIProvider`, WebSocket sync |
| 3 | Human Interlude | `ControlIndicator`, takeover/handoff |
| 4 | Security | Auth middleware, audit logging, rate limiting |

## Dependencies

All from the monorepo -- no external UI libraries:
- `@generative-ui/client` -- React SDK (from `packages/client`)
- Vite + React 18 for bundling
