"""
OpenAI Adapter

Direct OpenAI-compatible API adapter for the generative UI system.
Works with OpenAI, Azure OpenAI, or any OpenAI-compatible endpoint.
"""

from typing import List, Dict, Any, Optional, AsyncIterator, Tuple
import json
import re

from .base import AgentAdapter, adapter_registry
from ..models.agent import Message, AgentResponse, ToolCall
from ..models.message import MessageRole, MessageType
from ..core.ui_action_registry import UIActionRegistry
from ..core.agent_session_manager import AgentSessionManager
from ..services.llm_service import LLMService


class OpenAIAdapter(AgentAdapter):
    """
    Direct OpenAI-compatible API adapter.
    
    Features:
    - Function/tool calling
    - Streaming support
    - Conversation history
    - Automatic tool execution
    - Simple and fast
    """
    
    def __init__(
        self,
        llm_service: LLMService,
        ui_actions: UIActionRegistry,
        session_manager: AgentSessionManager,
        **kwargs
    ):
        super().__init__(llm_service, ui_actions, session_manager, **kwargs)
        
        # OpenAI-specific configuration
        self.model = kwargs.get("model", llm_service.model)
        self.temperature = kwargs.get("temperature", 0.7)
        self.max_tokens = kwargs.get("max_tokens", 1000)
        
    async def send_message(
        self,
        session_id: str,
        message: str,
        context: Optional[Dict[str, Any]] = None
    ) -> AgentResponse:
        """
        Send message to OpenAI with tool calling.
        
        Process:
        1. Get conversation history
        2. Call LLM with tools
        3. Execute any tool calls
        4. Get final response
        5. Save to session
        """
        # Get conversation history
        history = await self.get_history(session_id)
        
        # Build messages
        messages = [
            {"role": "system", "content": self._build_system_prompt()}
        ]
        
        # Add history
        for msg in history[-10:]:  # Last 10 for context window
            messages.append({
                "role": msg.role.value if hasattr(msg.role, "value") else str(msg.role),
                "content": msg.content
            })
            
        # Add current message
        messages.append({"role": "user", "content": message})
        
        # Get tools from UI actions
        tools = [
            {"type": "function", "function": {"name": a.name, "description": a.description, "parameters": a.schema}}
            for a in self.ui_actions.actions.values()
        ]
        
        # Call LLM with tools
        try:
            response = await self.llm_service.complete_with_tools(
                messages=messages,
                tools=tools,
                model=self.model,
                temperature=self.temperature,
                max_tokens=self.max_tokens
            )
            
            # Extract response
            assistant_message = response.get("message", {})
            content = assistant_message.get("content", "") or ""
            tool_calls_data = assistant_message.get("tool_calls", [])

            # Fallback: extract embedded JSON tool calls from text
            content, extra_tool_calls = self._extract_embedded_tool_calls(content)
            tool_calls_data = list(tool_calls_data) + extra_tool_calls
            
            # Execute tool calls
            tool_calls = []
            for tool_call in tool_calls_data:
                function = tool_call.get("function", {})
                tool_name = function.get("name", "")
                arguments_str = function.get("arguments", "{}")
                
                # Parse arguments
                try:
                    arguments = json.loads(arguments_str)
                except json.JSONDecodeError:
                    arguments = {}
                    
                # Execute tool
                try:
                    result = await self.execute_tool(tool_name, arguments, session_id)
                    tool_calls.append(ToolCall(
                        name=tool_name,
                        arguments=arguments,
                        result=result
                    ))
                except Exception as e:
                    tool_calls.append(ToolCall(
                        name=tool_name,
                        arguments=arguments,
                        result={"error": str(e)}
                    ))
                    
            # If tools were called but no content, get follow-up response
            if tool_calls and not content:
                # Add tool results to messages
                messages.append({
                    "role": "assistant",
                    "content": None,
                    "tool_calls": tool_calls_data
                })
                
                for tool_call in tool_calls:
                    messages.append({
                        "role": "tool",
                        "tool_call_id": tool_call.name,  # Simplified
                        "content": json.dumps(tool_call.result)
                    })
                    
                # Get final response
                follow_up = await self.llm_service.complete(
                    messages=messages,
                    model=self.model,
                    temperature=self.temperature,
                    max_tokens=self.max_tokens
                )
                content = follow_up.get("content", "")
                
            # Save messages to session
            await self.session_manager.add_message(
                session_id,
                Message(type=MessageType.AGENT_RESPONSE, role=MessageRole.USER, content=message)
            )
            await self.session_manager.add_message(
                session_id,
                Message(type=MessageType.AGENT_RESPONSE, role=MessageRole.ASSISTANT, content=content)
            )
            
            return AgentResponse(
                message=content,
                tool_calls=tool_calls,
                session_id=session_id
            )
            
        except Exception as e:
            error_msg = f"OpenAI execution failed: {str(e)}"
            return AgentResponse(
                message=error_msg,
                tool_calls=[],
                session_id=session_id,
                error=error_msg
            )
            
    async def stream_message(
        self,
        session_id: str,
        message: str,
        context: Optional[Dict[str, Any]] = None
    ) -> AsyncIterator[str]:
        """
        Stream response with tool call support.

        Emits newline-delimited JSON events:
          {"type":"text","chunk":"..."}
          {"type":"tool","name":"...","result":{...}}
        """
        try:
            response = await self.send_message(session_id, message, context)

            # Stream text word by word for progressive feel
            words = (response.message or "").split(" ")
            for i, word in enumerate(words):
                chunk = word if i == 0 else " " + word
                yield json.dumps({"type": "text", "chunk": chunk})

            # Emit tool call results
            for tc in response.tool_calls:
                yield json.dumps({
                    "type": "tool",
                    "name": tc.name,
                    "arguments": tc.arguments,
                    "result": tc.result,
                })

        except Exception as e:
            yield json.dumps({"type": "error", "message": str(e)})
            
    def _extract_embedded_tool_calls(self, content: str) -> Tuple[str, List[Dict]]:
        """Parse JSON tool call blocks embedded in model text output as a fallback."""
        tool_calls = []
        clean = content

        # Match {"type":"function","name":"...","parameters":{...}} blocks
        json_pattern = re.compile(
            r'\{[^{}]*"(?:type)"\s*:\s*"function"[^{}]*"(?:name)"\s*:\s*"(\w+)"[^{}]*"(?:parameters)"\s*:\s*(\{[^}]*\})[^{}]*\}',
            re.DOTALL,
        )
        for m in json_pattern.finditer(content):
            try:
                args = json.loads(m.group(2))
                tool_calls.append({
                    "function": {"name": m.group(1), "arguments": json.dumps(args)}
                })
                clean = clean.replace(m.group(0), "")
            except json.JSONDecodeError:
                pass

        # Strip Python-style tool call notation: tool_name("arg", {...})
        known_tools = "|".join(re.escape(k) for k in self.ui_actions.actions.keys())
        if known_tools:
            clean = re.sub(rf'\b(?:{known_tools})\s*\([^)]*\)', '', clean)

        # Strip leftover markdown fences, backticks, and tidy whitespace
        clean = re.sub(r"```[a-z]*", "", clean)
        clean = re.sub(r"`", "", clean)
        clean = re.sub(r"\n{3,}", "\n\n", clean).strip()

        return clean, tool_calls

    @classmethod
    def register(cls):
        """Register this adapter in the global registry."""
        adapter_registry.register("openai", cls)


# Auto-register on import
OpenAIAdapter.register()
