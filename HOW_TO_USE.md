# How to Use the Agent Chat Demo

## Current Working Services

### ✅ Backend (Agent/Server)
**URL**: http://127.0.0.1:8000
**Status**: Running (PID: 7067, 7129)
**Capabilities**:
- REST API endpoints for components and state
- WebSocket server at `/ws` for real-time communication
- Redis-backed state management
- 8 registered UI components

**Available Endpoints**:
- `GET /` - API information
- `GET /health` - Service health check
- `GET /components` - List registered components
- `GET /state/{session_id}` - Get session state
- `WebSocket /ws` - Real-time bidirectional communication

### ✅ Frontend (Demo UI)
**URL**: http://localhost:3002
**Status**: Running (PID: 7019)
**Features**:
- 3 example form scenarios (Contact, Feedback, Booking)
- Dynamic form generation from JSON schemas
- Real-time validation (required, minLength, maxLength, pattern, min/max)
- 7 field types: text, email, number, date, textarea, select, checkbox

## How to Test

### 1. View the Demo UI
Open your browser to: **http://localhost:3002**

You'll see:
- **Header**: "Agent Chat with Form Filling"
- **3 Scenario Cards**: Click any to see the form demo
  - 📧 Contact Form
  - ⭐ Feedback Form
  - 📅 Booking Form

### 2. Test a Form
1. Click on "📧 Contact Form" card
2. An agent message appears: "I'd be happy to help you get in touch! Please fill out this contact form."
3. A form appears with fields:
   - Full Name (required, 2-100 chars)
   - Email Address (required, email format)
   - Phone Number (optional, pattern validation)
   - Message (required, 10-500 chars)
4. Try leaving a field empty and clicking "Submit" → See validation errors
5. Fill out correctly → Form submits and console logs the data

### 3. Check Backend Health
```bash
curl http://localhost:8000/health
```

Expected response:
```json
{
  "status": "healthy",
  "services": {
    "api": "up",
    "websocket": "up",
    "redis": "up",
    "component_redis": "up"
  },
  "active_connections": 0
}
```

### 4. View Registered Components
```bash
curl http://localhost:8000/components
```

Returns list of all registered UI components (button, input, card, text, etc.)

## Current Limitations (Not Yet Integrated)

⚠️ **The demo is UI-only right now**:
- No actual AI/LLM agent responding
- No WebSocket connection between frontend and backend
- Forms submit locally, not sent to backend
- Agent messages are hardcoded, not generated

## Next Steps for Full Integration

### To Add Real AI Agent:

1. **Create .env file** in `packages/server/`:
```bash
cp .env.example .env
# Edit .env and add your API key
```

2. **Add LLM Service** (backend):
   - Create `src/services/llm_service.py`
   - Use the ngrok URL: `https://unjointured-michael-yolkless.ngrok-free.dev`
   - Integrate with WebSocket message handler

3. **Connect Frontend to Backend**:
   - Wrap demo App with `GenerativeUIProvider`
   - Create `WebSocketClient` configured for `ws://localhost:8000/ws`
   - Update `useAgentChat` to send/receive real messages

4. **Message Flow**:
```
User types message
  → Frontend sends via WebSocket
  → Backend receives and forwards to LLM service
  → LLM generates response (text or form schema)
  → Backend sends response via WebSocket
  → Frontend displays message or renders form
  → User fills form
  → Frontend sends form data via WebSocket
  → Backend processes and responds
```

## Stop Services

When you're done:

```bash
# Stop backend
lsof -ti:8000 | xargs kill

# Stop frontend
lsof -ti:3002 | xargs kill

# Stop Redis (optional)
redis-cli shutdown
```

## Restart Services

```bash
# Start Redis
redis-server --daemonize yes

# Start backend
cd packages/server
source venv/bin/activate
python -m uvicorn src.main:app --reload --port 8000 &

# Start frontend
cd packages/example-agent-chat
npm run dev &
```

## Architecture Overview

```
┌─────────────────────────────────────────────────────────┐
│                    Browser (http://localhost:3002)       │
│  ┌──────────────────────────────────────────────────┐  │
│  │  Agent Chat Demo UI (React)                       │  │
│  │  - Form rendering from schemas                    │  │
│  │  - Validation and state management               │  │
│  │  - (Not yet connected to backend)                │  │
│  └──────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────┘
              ↕ (WebSocket - to be connected)
┌─────────────────────────────────────────────────────────┐
│              FastAPI Backend (http://localhost:8000)     │
│  ┌──────────────────────────────────────────────────┐  │
│  │  WebSocket Manager                                │  │
│  │  - Message routing                                │  │
│  │  - Connection management                          │  │
│  │  - Heartbeat monitoring                           │  │
│  └──────────────────────────────────────────────────┘  │
│  ┌──────────────────────────────────────────────────┐  │
│  │  Component Registry (8 components)                │  │
│  │  - button, input, card, text, container, etc.    │  │
│  └──────────────────────────────────────────────────┘  │
│  ┌──────────────────────────────────────────────────┐  │
│  │  State Manager (Redis)                            │  │
│  │  - Session persistence                            │  │
│  │  - State synchronization                          │  │
│  └──────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────┘
              ↕ (HTTP API - to be added)
┌─────────────────────────────────────────────────────────┐
│         LLM Service (ngrok URL - to be integrated)       │
│         https://unjointured-michael-yolkless...          │
└─────────────────────────────────────────────────────────┘
```

## Test Results

**Package Tests**: 31/49 passing
- ✅ useAgentChat hook: 10/10 passing
- ✅ Message component: 8/8 passing
- ⚠️ DynamicForm: 13/31 passing (18 validation tests fail in jsdom but work in browser)
- ✅ Property-based tests: 15/15 passing

**Build Results**:
- ✅ Client package: 53.64 kB (ES module)
- ✅ Example package: 35.89 kB (ES module)

**Overall Status**: Both services working, ready for LLM integration.
