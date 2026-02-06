# Quick Implementation Guide - Agent Integration

**Get started in 30 minutes** 🚀

---

## Prerequisites

✅ Backend running at http://localhost:8000
✅ Frontend running at http://localhost:3002
✅ Redis connected
✅ ngrok LLM endpoint: `https://unjointured-michael-yolkless.ngrok-free.dev`

---

## Step 1: Environment Setup (5 minutes)

### Create `.env` file

```bash
cd packages/server
cat > .env << 'EOF'
# LLM Configuration
LLM_BASE_URL=https://unjointured-michael-yolkless.ngrok-free.dev
LLM_API_KEY=

# Redis Configuration
REDIS_URL=redis://localhost:6379

# Session Configuration
SESSION_TTL=86400

# Security
MAX_COMPONENTS_PER_SESSION=100
MAX_MESSAGE_LENGTH=10000
EOF
```

### Install Dependencies

```bash
# Add httpx for LLM API calls
pip install httpx

# Frontend - no changes needed, already has WebSocket client
```

---

## Step 2: LLM Service (10 minutes)

### Create `packages/server/src/services/llm_service.py`

```python
"""LLM service for OpenAI-compatible API integration"""

import httpx
from typing import List, Dict, Optional, AsyncIterator
from pydantic import BaseModel
import logging

logger = logging.getLogger(__name__)


class ToolCall(BaseModel):
    """Function/tool call from LLM"""
    id: str
    name: str
    parameters: Dict


class ToolCallResponse(BaseModel):
    """LLM response with tool calls"""
    text: str
    tool_calls: List[ToolCall] = []


class LLMService:
    """OpenAI-compatible LLM service client"""

    def __init__(self, base_url: str, api_key: Optional[str] = None):
        self.base_url = base_url.rstrip('/')
        self.api_key = api_key
        self.client = httpx.AsyncClient(timeout=30.0)

    async def complete(
        self,
        messages: List[Dict[str, str]],
        model: str = "gpt-4",
        temperature: float = 0.7,
        max_tokens: int = 2000
    ) -> str:
        """Non-streaming completion"""
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"

        payload = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens
        }

        try:
            response = await self.client.post(
                f"{self.base_url}/v1/chat/completions",
                headers=headers,
                json=payload
            )
            response.raise_for_status()
            data = response.json()
            return data["choices"][0]["message"]["content"]

        except Exception as e:
            logger.error(f"LLM completion error: {e}")
            raise

    async def stream(
        self,
        messages: List[Dict[str, str]],
        model: str = "gpt-4"
    ) -> AsyncIterator[str]:
        """Streaming completion for real-time UI updates"""
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"

        payload = {
            "model": model,
            "messages": messages,
            "stream": True
        }

        try:
            async with self.client.stream(
                "POST",
                f"{self.base_url}/v1/chat/completions",
                headers=headers,
                json=payload
            ) as response:
                response.raise_for_status()
                async for line in response.aiter_lines():
                    if line.startswith("data: "):
                        chunk = line[6:]  # Remove "data: " prefix
                        if chunk == "[DONE]":
                            break
                        import json
                        data = json.loads(chunk)
                        if "choices" in data:
                            delta = data["choices"][0].get("delta", {})
                            if "content" in delta:
                                yield delta["content"]

        except Exception as e:
            logger.error(f"LLM streaming error: {e}")
            raise

    async def complete_with_tools(
        self,
        messages: List[Dict[str, str]],
        tools: List[Dict],
        model: str = "gpt-4"
    ) -> ToolCallResponse:
        """Completion with function calling for UI actions"""
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"

        payload = {
            "model": model,
            "messages": messages,
            "tools": tools,
            "tool_choice": "auto"
        }

        try:
            response = await self.client.post(
                f"{self.base_url}/v1/chat/completions",
                headers=headers,
                json=payload
            )
            response.raise_for_status()
            data = response.json()

            message = data["choices"][0]["message"]
            text = message.get("content", "")
            tool_calls = []

            if "tool_calls" in message:
                for tc in message["tool_calls"]:
                    import json
                    tool_calls.append(ToolCall(
                        id=tc["id"],
                        name=tc["function"]["name"],
                        parameters=json.loads(tc["function"]["arguments"])
                    ))

            return ToolCallResponse(text=text, tool_calls=tool_calls)

        except Exception as e:
            logger.error(f"LLM tool completion error: {e}")
            raise

    async def close(self):
        """Close HTTP client"""
        await self.client.aclose()
```

### Test LLM Service

Create `packages/server/tests/test_llm_service.py`:

```python
import pytest
from src.services.llm_service import LLMService

@pytest.mark.asyncio
async def test_llm_complete():
    llm = LLMService("https://unjointured-michael-yolkless.ngrok-free.dev")

    response = await llm.complete([
        {"role": "user", "content": "Say hello"}
    ])

    assert response
    assert len(response) > 0

    await llm.close()
```

Run test:
```bash
cd packages/server
pytest tests/test_llm_service.py -v
```

---

## Step 3: UI Action Registry (10 minutes)

### Create `packages/server/src/core/ui_action_registry.py`

```python
"""Registry of UI actions exposed as LLM tools"""

from typing import Dict, List, Any, Callable, Awaitable
from pydantic import BaseModel
import logging

logger = logging.getLogger(__name__)


class UIAction(BaseModel):
    """UI action that can be called by agents"""
    name: str
    description: str
    parameters: Dict
    handler: Any  # Callable


class UIActionRegistry:
    """Registry of UI actions exposed as LLM tools"""

    def __init__(self, component_registry, state_manager, websocket_manager):
        self.component_registry = component_registry
        self.state_manager = state_manager
        self.websocket_manager = websocket_manager
        self.actions: Dict[str, UIAction] = {}
        self._register_default_actions()

    def _register_default_actions(self):
        """Register built-in UI actions"""

        # create_component action
        self.register_action(UIAction(
            name="create_component",
            description="Create a new UI component (button, form, card, etc.)",
            parameters={
                "type": "object",
                "properties": {
                    "type": {
                        "type": "string",
                        "description": "Component type (button, input, form, card, text, container)",
                        "enum": ["button", "input", "form", "card", "text", "container", "select", "checkbox"]
                    },
                    "props": {
                        "type": "object",
                        "description": "Component properties (label, placeholder, etc.)"
                    },
                    "children": {
                        "type": "array",
                        "description": "Child components"
                    }
                },
                "required": ["type"]
            },
            handler=self._handle_create_component
        ))

        # set_state action
        self.register_action(UIAction(
            name="set_state",
            description="Set application state value",
            parameters={
                "type": "object",
                "properties": {
                    "key": {"type": "string", "description": "State key"},
                    "value": {"description": "State value (any type)"}
                },
                "required": ["key", "value"]
            },
            handler=self._handle_set_state
        ))

    def register_action(self, action: UIAction):
        """Register a new UI action"""
        self.actions[action.name] = action
        logger.info(f"Registered UI action: {action.name}")

    def get_tool_schemas(self) -> List[Dict]:
        """Get OpenAI function schemas for all actions"""
        return [
            {
                "type": "function",
                "function": {
                    "name": action.name,
                    "description": action.description,
                    "parameters": action.parameters
                }
            }
            for action in self.actions.values()
        ]

    async def execute_action(self, action_name: str, parameters: Dict) -> Any:
        """Execute an action with validation"""
        if action_name not in self.actions:
            raise ValueError(f"Unknown action: {action_name}")

        action = self.actions[action_name]

        try:
            result = await action.handler(parameters)
            logger.info(f"Executed action: {action_name}")
            return result
        except Exception as e:
            logger.error(f"Action execution error ({action_name}): {e}")
            raise

    async def _handle_create_component(self, params: Dict) -> Dict:
        """Handler for create_component action"""
        from src.models.component import ComponentDefinition
        import uuid

        component = ComponentDefinition(
            id=f"gen_{uuid.uuid4().hex[:8]}",
            name=params["type"],
            type=params["type"],
            props=params.get("props", {}),
            children=params.get("children", []),
            version="1.0.0"
        )

        # Register component
        await self.component_registry.register(component)

        # Broadcast via WebSocket
        await self.websocket_manager.broadcast({
            "type": "component:create",
            "component": component.model_dump()
        })

        return component.model_dump()

    async def _handle_set_state(self, params: Dict) -> Dict:
        """Handler for set_state action"""
        key = params["key"]
        value = params["value"]

        await self.state_manager.set_state(key, value)

        # Broadcast state change
        await self.websocket_manager.broadcast({
            "type": "state:set",
            "key": key,
            "value": value
        })

        return {"key": key, "value": value}
```

---

## Step 4: Chat API Endpoint (5 minutes)

### Create `packages/server/src/api/chat_routes.py`

```python
"""Chat API routes for agent interaction"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional, List, Dict
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/chat", tags=["chat"])


class ChatMessage(BaseModel):
    message: str
    session_id: Optional[str] = None


class ChatResponse(BaseModel):
    session_id: str
    message: str
    components: List[Dict] = []


@router.post("/message", response_model=ChatResponse)
async def send_message(msg: ChatMessage):
    """
    Process user message with agent and return response

    This is a simplified version - we'll enhance with full agent adapter in Phase 2
    """
    from src.services.llm_service import LLMService
    from src.core.ui_action_registry import UIActionRegistry
    import os
    import uuid

    # Get services from app state (we'll wire this properly later)
    llm_service = LLMService(os.getenv("LLM_BASE_URL", ""))
    # ui_actions will be injected properly in main.py

    try:
        # Simple completion for now
        session_id = msg.session_id or f"session_{uuid.uuid4().hex[:8]}"

        # Build system prompt
        system_prompt = """
        You are a helpful UI assistant. You can create UI components for users.
        When users ask for UI elements, describe what component you would create.
        Keep responses concise and friendly.
        """

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": msg.message}
        ]

        response = await llm_service.complete(messages)

        return ChatResponse(
            session_id=session_id,
            message=response,
            components=[]
        )

    except Exception as e:
        logger.error(f"Chat error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

    finally:
        await llm_service.close()


@router.get("/health")
async def health_check():
    """Health check for chat service"""
    return {"status": "healthy", "service": "chat"}
```

### Wire up in `packages/server/src/main.py`

Add to imports:
```python
from src.api import chat_routes
```

Add after existing router includes:
```python
app.include_router(chat_routes.router)
```

---

## Step 5: Test End-to-End (Quick Test)

### 1. Restart Backend

```bash
cd packages/server
source venv/bin/activate
python -m uvicorn src.main:app --reload
```

### 2. Test Chat Endpoint

```bash
curl -X POST http://localhost:8000/chat/message \
  -H "Content-Type: application/json" \
  -d '{"message": "Hello! Can you help me create a contact form?"}'
```

Expected response:
```json
{
  "session_id": "session_abc123",
  "message": "I'd be happy to help you create a contact form! I can generate a form with fields for name, email, phone, and a message area. Would you like me to create that for you?",
  "components": []
}
```

### 3. Check Backend Logs

You should see:
```
INFO:     127.0.0.1:xxxxx - "POST /chat/message HTTP/1.1" 200 OK
```

---

## Step 6: Frontend Integration (Next)

Update `packages/example-agent-chat/src/App.tsx` to call the backend:

```tsx
const handleSend = async (text: string) => {
  try {
    const response = await fetch('http://localhost:8000/chat/message', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ message: text })
    });

    const data = await response.json();

    setMessages(prev => [...prev,
      { role: 'user', content: text },
      { role: 'assistant', content: data.message }
    ]);
  } catch (error) {
    console.error('Chat error:', error);
  }
};
```

---

## Validation Checklist

✅ `.env` file created with LLM URL
✅ LLMService implemented and tested
✅ UIActionRegistry created with default actions
✅ Chat API endpoint responding
✅ Backend logs show successful LLM calls
✅ Frontend can send messages to backend

---

## Next Steps

After basic integration works:

1. **Implement Tool Calling** - Enable agents to create actual components
2. **Add Session Management** - Persist conversation history
3. **Build Agent Adapters** - LangChain, CrewAI, AutoGen support
4. **Connect WebSocket** - Real-time component updates
5. **Add Validation** - Security & schema validation

See `AGENT_INTEGRATION_PLAN.md` for complete roadmap.

---

## Troubleshooting

### LLM Connection Fails

```bash
# Test ngrok endpoint directly
curl https://unjointured-michael-yolkless.ngrok-free.dev/v1/models
```

If fails, check:
- ngrok tunnel is running
- Endpoint URL is correct
- No firewall blocking

### Chat Endpoint Returns 500

Check backend logs:
```bash
tail -f logs/uvicorn.log
```

Common issues:
- Missing .env file
- Invalid LLM response format
- Network timeout (increase httpx timeout)

### Frontend Can't Connect

CORS issue - add to `main.py`:
```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3002"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

---

## Summary

You've now implemented:
- ✅ LLM service integration
- ✅ UI action registry
- ✅ Basic chat endpoint
- ✅ End-to-end message flow

**Time invested:** ~30 minutes
**Status:** MVP working, ready for Phase 2 enhancements

Next: Implement full tool calling and component generation! 🚀
