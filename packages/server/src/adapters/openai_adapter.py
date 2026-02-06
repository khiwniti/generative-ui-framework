"""
OpenAI Adapter

Direct OpenAI-compatible API adapter for the generative UI system.
Works with OpenAI, Azure OpenAI, or any OpenAI-compatible endpoint.
"""

from typing import List, Dict, Any, Optional, AsyncIterator
import json

from .base import AgentAdapter, adapter_registry
from ..models.agent import Message, AgentResponse, ToolCall, MessageRole
from ..services.llm_service import LLMService
from ..services.ui_action_registry import UIActionRegistry
from ..services.agent_session_manager import AgentSessionManager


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
        self.model = kwargs.get("model", "gpt-4")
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
                "role": msg.role.value,
                "content": msg.content
            })
            
        # Add current message
        messages.append({"role": "user", "content": message})
        
        # Get tools from UI actions
        tools = [action.to_openai_function() for action in self.ui_actions.get_actions()]
        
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
            content = assistant_message.get("content", "")
            tool_calls_data = assistant_message.get("tool_calls", [])
            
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
                Message(role=MessageRole.USER, content=message)
            )
            await self.session_manager.add_message(
                session_id,
                Message(role=MessageRole.ASSISTANT, content=content)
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
        Stream OpenAI response in real-time.
        
        Yields response chunks as they're generated.
        """
        # Get conversation history
        history = await self.get_history(session_id)
        
        # Build messages
        messages = [
            {"role": "system", "content": self._build_system_prompt()}
        ]
        
        for msg in history[-10:]:
            messages.append({
                "role": msg.role.value,
                "content": msg.content
            })
            
        messages.append({"role": "user", "content": message})
        
        # Stream response
        full_response = ""
        try:
            async for chunk in self.llm_service.stream(
                messages=messages,
                model=self.model,
                temperature=self.temperature,
                max_tokens=self.max_tokens
            ):
                full_response += chunk
                yield chunk
                
            # Save to session
            await self.session_manager.add_message(
                session_id,
                Message(role=MessageRole.USER, content=message)
            )
            await self.session_manager.add_message(
                session_id,
                Message(role=MessageRole.ASSISTANT, content=full_response)
            )
            
        except Exception as e:
            yield f"\n\nError: {str(e)}"
            
    @classmethod
    def register(cls):
        """Register this adapter in the global registry."""
        adapter_registry.register("openai", cls)


# Auto-register on import
OpenAIAdapter.register()
