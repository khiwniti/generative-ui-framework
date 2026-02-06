import asyncio
import uuid
import json
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional, Dict, Any

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mock state
components = {}

class ComponentInstance(BaseModel):
    instance_id: str
    component_id: str
    props: Dict[str, Any]
    children: Optional[List['ComponentInstance']] = None
    version: str = "1.0.0"

ComponentInstance.update_forward_refs()

# Sample form for AI response
def create_support_form():
    return ComponentInstance(
        instance_id=str(uuid.uuid4()),
        component_id="card",
        props={
            "title": "Customer Support Request",
            "subtitle": "Please fill out the details below",
            "variant": "elevated"
        },
        children=[
            ComponentInstance(
                instance_id=str(uuid.uuid4()),
                component_id="container",
                props={"layout": "flex", "direction": "column", "gap": "medium"},
                children=[
                    ComponentInstance(
                        instance_id=str(uuid.uuid4()),
                        component_id="input",
                        props={"label": "Subject", "placeholder": "What do you need help with?", "required": True}
                    ),
                    ComponentInstance(
                        instance_id=str(uuid.uuid4()),
                        component_id="select",
                        props={
                            "label": "Priority",
                            "options": [
                                {"label": "Low", "value": "low"},
                                {"label": "Medium", "value": "medium"},
                                {"label": "High", "value": "high"}
                            ]
                        }
                    ),
                    ComponentInstance(
                        instance_id=str(uuid.uuid4()),
                        component_id="button",
                        props={"children": "Submit Request", "variant": "primary", "className": "w-full"}
                    )
                ]
            )
        ]
    )

@app.websocket("/ws/demo-session")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    print("Demo WebSocket connected")
    
    try:
        # Initial greeting
        await websocket.send_json({
            "type": "CHAT_MESSAGE",
            "data": {"text": "Hello! I'm your GenUI Assistant. How can I help you today?"}
        })
        
        while True:
            data = await websocket.receive_json()
            msg_type = data.get("type")
            
            if msg_type == "CHAT_MESSAGE":
                user_text = data.get("data", {}).get("text", "").lower()
                
                # Simple logic for demo
                if "help" in user_text or "support" in user_text or "order" in user_text:
                    await websocket.send_json({
                        "type": "CHAT_MESSAGE",
                        "data": {"text": "I can certainly help with that. Please fill out this support form:"}
                    })
                    
                    form = create_support_form()
                    await websocket.send_json({
                        "type": "UI_INJECTION",
                        "data": {"instance": form.dict()}
                    })
                else:
                    await websocket.send_json({
                        "type": "CHAT_MESSAGE",
                        "data": {"text": f"You said: {user_text}. Try saying 'help' to see a generative form!"}
                    })
            
            elif msg_type == "STATE_UPDATE":
                # Acknowledge state change
                print(f"State update received: {data}")
                await websocket.send_json({
                    "type": "STATE_UPDATE_CONFIRM",
                    "data": data.get("data")
                })

    except WebSocketDisconnect:
        print("Demo WebSocket disconnected")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
