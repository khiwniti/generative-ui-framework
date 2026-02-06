"""
LangChain Adapter

Integrates LangChain framework with the generative UI system.
Supports LangChain agents, tools, chains, and memory.
"""

from typing import List, Dict, Any, Optional, AsyncIterator
import asyncio

try:
    from langchain.agents import AgentExecutor, create_openai_tools_agent
    from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
    from langchain_core.tools import Tool, StructuredTool
    from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
    from langchain_openai import ChatOpenAI
    from langchain.memory import ConversationBufferMemory
    LANGCHAIN_AVAILABLE = True
except ImportError:
    LANGCHAIN_AVAILABLE = False

from .base import AgentAdapter, adapter_registry
from ..models.agent import Message, AgentResponse, ToolCall, MessageRole
from ..services.llm_service import LLMService
from ..services.ui_action_registry import UIActionRegistry
from ..services.agent_session_manager import AgentSessionManager


class LangChainAdapter(AgentAdapter):
    """
    LangChain framework adapter with full tool and chain integration.
    
    Features:
    - Automatic UI action → LangChain tool conversion
    - Conversation memory and history
    - Streaming support
    - Chain composition
    - Custom prompts
    """
    
    def __init__(
        self,
        llm_service: LLMService,
        ui_actions: UIActionRegistry,
        session_manager: AgentSessionManager,
        **kwargs
    ):
        if not LANGCHAIN_AVAILABLE:
            raise ImportError(
                "LangChain not installed. Install with: "
                "pip install langchain langchain-openai langchain-core"
            )
            
        super().__init__(llm_service, ui_actions, session_manager, **kwargs)
        
        # LangChain-specific configuration
        self.model_name = kwargs.get("model_name", "gpt-4")
        self.temperature = kwargs.get("temperature", 0.7)
        self.max_tokens = kwargs.get("max_tokens", 1000)
        
        # Build LangChain components
        self.llm = self._create_langchain_llm()
        self.tools = self._create_langchain_tools()
        self.agent = self._create_agent()
        
    def _create_langchain_llm(self) -> ChatOpenAI:
        """Create LangChain LLM with our LLMService backend."""
        return ChatOpenAI(
            base_url=self.llm_service.base_url,
            api_key=self.llm_service.api_key,
            model=self.model_name,
            temperature=self.temperature,
            max_tokens=self.max_tokens,
        )
        
    def _create_langchain_tools(self) -> List[Tool]:
        """Convert UI actions to LangChain tools."""
        tools = []
        
        for action in self.ui_actions.get_actions():
            # Create async wrapper for action
            async def tool_func(
                _action=action,
                **kwargs
            ) -> Dict[str, Any]:
                """Execute UI action."""
                session_id = kwargs.pop("session_id", "default")
                result = await _action.handler(kwargs, session_id=session_id)
                return {"result": result, "status": "success"}
            
            # Create LangChain tool
            tool = StructuredTool.from_function(
                func=tool_func,
                name=action.name,
                description=action.description,
                args_schema=action.parameters,
                coroutine=tool_func  # Enable async
            )
            tools.append(tool)
            
        return tools
        
    def _create_agent(self) -> AgentExecutor:
        """Create LangChain agent with tools."""
        # Create prompt template
        prompt = ChatPromptTemplate.from_messages([
            ("system", self._build_system_prompt()),
            MessagesPlaceholder(variable_name="chat_history"),
            ("human", "{input}"),
            MessagesPlaceholder(variable_name="agent_scratchpad"),
        ])
        
        # Create agent
        agent = create_openai_tools_agent(
            llm=self.llm,
            tools=self.tools,
            prompt=prompt
        )
        
        # Create executor
        return AgentExecutor(
            agent=agent,
            tools=self.tools,
            verbose=True,
            handle_parsing_errors=True,
            max_iterations=5,
        )
        
    async def send_message(
        self,
        session_id: str,
        message: str,
        context: Optional[Dict[str, Any]] = None
    ) -> AgentResponse:
        """
        Send message to LangChain agent.
        
        Process:
        1. Get conversation history
        2. Execute agent with tools
        3. Track tool calls
        4. Save to session
        5. Return response
        """
        # Get conversation history
        history = await self.get_history(session_id)
        chat_history = self._convert_to_langchain_messages(history)
        
        # Execute agent
        try:
            result = await self.agent.ainvoke({
                "input": message,
                "chat_history": chat_history,
            })
            
            # Extract response
            response_text = result.get("output", "")
            
            # Track tool calls (from agent's intermediate steps)
            tool_calls = []
            for step in result.get("intermediate_steps", []):
                action, output = step
                tool_calls.append(ToolCall(
                    name=action.tool,
                    arguments=action.tool_input,
                    result=output
                ))
            
            # Save messages to session
            await self.session_manager.add_message(
                session_id,
                Message(role=MessageRole.USER, content=message)
            )
            await self.session_manager.add_message(
                session_id,
                Message(role=MessageRole.ASSISTANT, content=response_text)
            )
            
            return AgentResponse(
                message=response_text,
                tool_calls=tool_calls,
                session_id=session_id
            )
            
        except Exception as e:
            error_msg = f"Agent execution failed: {str(e)}"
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
        Stream LangChain agent response.
        
        Note: LangChain streaming is complex with tools.
        This implementation streams the final response.
        """
        # Get history
        history = await self.get_history(session_id)
        chat_history = self._convert_to_langchain_messages(history)
        
        # Stream response
        try:
            async for chunk in self.agent.astream({
                "input": message,
                "chat_history": chat_history,
            }):
                # Extract text from chunk
                if "output" in chunk:
                    yield chunk["output"]
                elif "intermediate_steps" in chunk:
                    # Yield tool execution updates
                    for step in chunk["intermediate_steps"]:
                        action, _ = step
                        yield f"[Executing: {action.tool}]"
                        
        except Exception as e:
            yield f"Error: {str(e)}"
            
    def _convert_to_langchain_messages(
        self,
        messages: List[Message]
    ) -> List:
        """Convert our messages to LangChain format."""
        langchain_messages = []
        
        for msg in messages:
            if msg.role == MessageRole.SYSTEM:
                langchain_messages.append(SystemMessage(content=msg.content))
            elif msg.role == MessageRole.USER:
                langchain_messages.append(HumanMessage(content=msg.content))
            elif msg.role == MessageRole.ASSISTANT:
                langchain_messages.append(AIMessage(content=msg.content))
                
        return langchain_messages
        
    @classmethod
    def register(cls):
        """Register this adapter in the global registry."""
        adapter_registry.register("langchain", cls)


# Auto-register on import
if LANGCHAIN_AVAILABLE:
    LangChainAdapter.register()
