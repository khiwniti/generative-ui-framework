# Quickstart Guide: Generative UI Framework

**Version**: 1.0.0
**Last Updated**: 2026-02-05

Get started with the Generative UI Framework in 5 minutes.

---

## Prerequisites

- **Frontend**: Node.js 18+, npm or yarn
- **Backend**: Python 3.11+, pip
- **Optional**: Redis 7+ (for production), Docker (recommended)

---

## Installation

### Frontend SDK

```bash
# Install via npm
npm install @generative-ui/react @generative-ui/core

# Or yarn
yarn add @generative-ui/react @generative-ui/core
```

### Backend Services

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install framework
pip install generative-ui-framework

# Install AI framework adapters (choose one or more)
pip install generative-ui-langchain  # For LangChain
pip install generative-ui-crewai     # For CrewAI
pip install generative-ui-autogen    # For AutoGen
```

---

## Quick Setup

### 1. Backend Setup

Create `server.py`:

```python
from fastapi import FastAPI
from generative_ui import GenerativeUIBackend
from generative_ui.adapters import LangChainAdapter

# Initialize FastAPI app
app = FastAPI()

# Initialize Generative UI
backend = GenerativeUIBackend(
    app=app,
    redis_url="redis://localhost:6379",  # Or None for in-memory
)

# Register AI framework adapter
langchain_adapter = LangChainAdapter(
    state_manager=backend.state_manager,
    component_engine=backend.component_engine,
    navigation_controller=backend.navigation_controller,
)
backend.register_adapter("langchain", langchain_adapter)

# Register default components
backend.register_default_components()

# Start server
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
```

Run the server:
```bash
python server.py
```

### 2. Frontend Setup

Create `App.tsx`:

```typescript
import React from 'react';
import {
  GenerativeUIProvider,
  DynamicComponent,
  useGenerativeUI,
} from '@generative-ui/react';

function App() {
  return (
    <GenerativeUIProvider
      config={{
        backendUrl: 'ws://localhost:8000',
        reconnectAttempts: 5,
        debug: true,
      }}
    >
      <Dashboard />
    </GenerativeUIProvider>
  );
}

function Dashboard() {
  const { createComponent, state, isConnected } = useGenerativeUI();

  const handleGenerateButton = async () => {
    const componentId = await createComponent({
      type: 'button',
      props: {
        label: 'AI Generated Button',
        variant: 'primary',
      },
    });
    console.log('Created component:', componentId);
  };

  return (
    <div>
      <h1>Generative UI Dashboard</h1>
      <p>Status: {isConnected ? '✅ Connected' : '❌ Disconnected'}</p>

      <button onClick={handleGenerateButton}>
        Generate Component
      </button>

      {/* Render dynamic components */}
      <div id="dynamic-container">
        {Object.keys(state.components || {}).map((id) => (
          <DynamicComponent
            key={id}
            componentId={id}
            schema={state.components[id]}
          />
        ))}
      </div>
    </div>
  );
}

export default App;
```

---

## AI Agent Integration

### LangChain Example

```python
from langchain.agents import initialize_agent, AgentType
from langchain.llms import OpenAI
from generative_ui.adapters import LangChainAdapter

# Get UI tools from adapter
ui_tools = langchain_adapter.get_tools()

# Initialize agent with UI tools
agent = initialize_agent(
    tools=ui_tools,
    llm=OpenAI(temperature=0.7),
    agent=AgentType.ZERO_SHOT_REACT_DESCRIPTION,
    verbose=True,
)

# Agent can now control UI
response = agent.run(
    "Create a login form with email and password fields"
)
```

### CrewAI Example

```python
from crewai import Agent, Task, Crew
from generative_ui.adapters import CrewAIAdapter

# Get UI tools
ui_tools = crewai_adapter.get_tools()

# Create specialized agent
ui_designer = Agent(
    role='UI Designer',
    goal='Create beautiful and functional user interfaces',
    backstory='Expert in UX/UI design and frontend development',
    tools=ui_tools,
    verbose=True,
)

# Define task
task = Task(
    description='Design a dashboard with charts and metrics',
    agent=ui_designer,
)

# Execute
crew = Crew(agents=[ui_designer], tasks=[task])
result = crew.kickoff()
```

---

## Basic Concepts

### 1. Component Generation

AI agents generate components using natural language:

```python
# Agent receives: "Create a button labeled 'Submit' in primary color"
# Framework generates:
{
  "type": "button",
  "props": {
    "label": "Submit",
    "variant": "primary"
  }
}
```

### 2. State Synchronization

State changes propagate automatically:

```typescript
// Frontend sets state
const { setState } = useGenerativeUI();
setState('user.name', 'Alice');

// Backend receives state change
// All connected clients updated within <100ms
```

### 3. Real-Time Communication

WebSocket provides bidirectional updates:

```
Client → create_component → Server → Validate → Broadcast → All Clients
```

---

## Configuration

### Backend Configuration

```python
backend = GenerativeUIBackend(
    app=app,
    redis_url="redis://localhost:6379",  # None for in-memory
    session_timeout=3600,                 # 1 hour
    rate_limit=100,                       # Requests per minute
    debug=True,                           # Enable debug logging
)
```

### Frontend Configuration

```typescript
<GenerativeUIProvider
  config={{
    backendUrl: 'ws://localhost:8000',
    apiKey: process.env.REACT_APP_API_KEY,  // Optional
    reconnectAttempts: 5,
    reconnectDelay: 1000,  // ms
    debug: true,
  }}
  theme={{
    colors: {
      primary: '#007bff',
      secondary: '#6c757d',
      // ... custom theme
    },
  }}
>
```

---

## Custom Components

### Register Custom Component (Backend)

```python
from generative_ui.registry import ComponentDefinition

backend.component_registry.register(
    ComponentDefinition(
        type="custom-card",
        display_name="Custom Card",
        description="A custom card component",
        category="layout",
        tags=["custom", "card"],
        version="1.0.0",
        schema={
            "type": "object",
            "properties": {
                "title": {"type": "string"},
                "content": {"type": "string"},
            },
            "required": ["title"],
        },
    )
)
```

### Implement Custom Component (Frontend)

```typescript
import { ComponentRegistryClient } from '@generative-ui/react';

// Register custom component implementation
ComponentRegistryClient.register({
  type: 'custom-card',
  component: ({ title, content }) => (
    <div className="custom-card">
      <h3>{title}</h3>
      <p>{content}</p>
    </div>
  ),
});
```

---

## Testing

### Property-Based Testing (Frontend)

```typescript
import fc from 'fast-check';
import { instantiateComponent } from '@generative-ui/core';

test('component IDs are unique', () => {
  fc.assert(
    fc.property(
      fc.array(componentSchemaArbitrary(), { maxLength: 100 }),
      (schemas) => {
        const ids = schemas.map(instantiateComponent);
        return new Set(ids).size === ids.length;
      }
    ),
    { numRuns: 100 }
  );
});
```

### Property-Based Testing (Backend)

```python
from hypothesis import given, strategies as st
from generative_ui.core import StateManager

@given(st.lists(st.tuples(st.text(), st.integers()), min_size=1))
def test_state_changes_logged(state_changes):
    """All state changes appear in transaction log"""
    manager = StateManager()

    for key, value in state_changes:
        manager.set(key, value, session_id="test")

    log = manager.get_transaction_log()
    assert len(log) == len(state_changes)
```

---

## Debugging

### Enable Debug Mode

**Backend**:
```python
backend = GenerativeUIBackend(debug=True)
```

**Frontend**:
```typescript
config={{ debug: true }}
```

### View Logs

**Backend**:
```bash
# Logs to stdout with structured format
[2026-02-05 10:30:00] INFO: Component created: cmp-abc123
[2026-02-05 10:30:01] DEBUG: State changed: user.name = Alice
```

**Frontend (Browser Console)**:
```javascript
// Enable verbose logging
localStorage.setItem('generative-ui:debug', 'true');
```

### DevTools Extension

Install browser extension (Chrome/Firefox):
```bash
# Coming soon - Phase 2
```

---

## Production Deployment

### Backend (Docker)

```dockerfile
FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

CMD ["uvicorn", "server:app", "--host", "0.0.0.0", "--port", "8000"]
```

### Frontend (Build)

```bash
npm run build
# Deploy build/ directory to CDN or static host
```

### Environment Variables

```bash
# Backend
REDIS_URL=redis://redis:6379
OPENAI_API_KEY=sk-...
SESSION_TIMEOUT=3600

# Frontend
REACT_APP_BACKEND_URL=wss://api.example.com
REACT_APP_API_KEY=...
```

---

## Next Steps

1. **Read Documentation**: [Full API Reference](../contracts/)
2. **Explore Examples**: See `examples/` directory
3. **Join Community**: [Discord](https://discord.gg/generative-ui) | [GitHub](https://github.com/org/generative-ui-framework)
4. **Contribute**: [Contributing Guide](../../CONTRIBUTING.md)

---

## Common Issues

### Connection Failed

**Problem**: `CONNECTION_FAILED` error
**Solution**:
1. Check backend is running: `curl http://localhost:8000/api/v1/health`
2. Verify WebSocket URL matches backend
3. Check firewall/network settings

### Component Not Found

**Problem**: `COMPONENT_NOT_FOUND` error
**Solution**:
1. List available types: `GET /api/v1/registry/components`
2. Register custom component if needed
3. Verify component type spelling

### State Not Syncing

**Problem**: State changes not propagating
**Solution**:
1. Check WebSocket connection status
2. Enable debug mode to see message flow
3. Verify Redis is running (production)

---

## Support

- **Documentation**: https://docs.generative-ui.dev
- **Issues**: https://github.com/org/generative-ui-framework/issues
- **Discord**: https://discord.gg/generative-ui
- **Email**: support@generative-ui.dev

---

**Happy Building! 🚀**
