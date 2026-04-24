"""
Base Agent Adapter Interface

Defines the contract that all agent framework adapters must implement.
Supports OpenAI, LangChain, CrewAI, AutoGen, and custom adapters.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional, AsyncIterator, TYPE_CHECKING
from pydantic import BaseModel

if TYPE_CHECKING:
    from ..services.llm_service import LLMService
from ..models.agent import Message, AgentResponse, ToolCall
from ..core.ui_action_registry import UIActionRegistry
from ..core.agent_session_manager import AgentSessionManager


class AgentAdapter(ABC):
    """
    Base interface for all agent framework adapters.
    
    Each adapter translates framework-specific APIs to our unified interface,
    enabling the UI generation system to work with any AI framework.
    """
    
    def __init__(
        self,
        llm_service: LLMService,
        ui_actions: UIActionRegistry,
        session_manager: AgentSessionManager,
        **kwargs
    ):
        """
        Initialize adapter with core services.
        
        Args:
            llm_service: LLM communication service
            ui_actions: Registry of UI actions available to agent
            session_manager: Session and conversation management
            **kwargs: Framework-specific configuration
        """
        self.llm_service = llm_service
        self.ui_actions = ui_actions
        self.session_manager = session_manager
        self.config = kwargs
        
    @abstractmethod
    async def send_message(
        self,
        session_id: str,
        message: str,
        context: Optional[Dict[str, Any]] = None
    ) -> AgentResponse:
        """
        Send a message to the agent and get a response.
        
        Args:
            session_id: Unique session identifier
            message: User message to process
            context: Additional context (state, user info, etc.)
            
        Returns:
            AgentResponse with message and any tool calls executed
        """
        pass
        
    @abstractmethod
    async def stream_message(
        self,
        session_id: str,
        message: str,
        context: Optional[Dict[str, Any]] = None
    ) -> AsyncIterator[str]:
        """
        Stream agent response in real-time.
        
        Args:
            session_id: Unique session identifier
            message: User message to process
            context: Additional context
            
        Yields:
            Response chunks as they're generated
        """
        pass
        
    async def get_history(self, session_id: str) -> List[Message]:
        """
        Get conversation history for session.
        
        Args:
            session_id: Session identifier
            
        Returns:
            List of messages in conversation
        """
        session = await self.session_manager.get_session(session_id)
        return session.messages if session else []
        
    async def clear_history(self, session_id: str) -> None:
        """Clear conversation history for session."""
        await self.session_manager.clear_session(session_id)
        
    async def execute_tool(
        self,
        tool_name: str,
        arguments: Dict[str, Any],
        session_id: str
    ) -> Any:
        """
        Execute a UI action/tool.

        Args:
            tool_name: Name of tool to execute
            arguments: Tool arguments
            session_id: Session identifier

        Returns:
            Tool execution result
        """
        # Use execute_action which includes control gating
        result = await self.ui_actions.execute_action(
            tool_name, arguments, session_id=session_id
        )
        return result
        
    def _build_system_prompt(self) -> str:
        """
        Build system prompt with UI actions documentation.
        
        Returns:
            System prompt describing agent capabilities
        """
        actions_desc = "\n".join([
            f"- {action.name}: {action.description}"
            for action in self.ui_actions.actions.values()
        ])
        
        return f"""You are an AI assistant that dynamically generates UI components using tool calls.

Available tools:
{actions_desc}

CRITICAL RULES:
- ALWAYS call tools directly using the function calling API — never write JSON in your text
- Call multiple tools in sequence to build complex UIs
- Keep your text responses short and conversational (1-2 sentences max)
- Do NOT explain what JSON you would use — just call the tool
- Do NOT output code blocks, markdown, or raw JSON in your reply

Example: if asked "make a login form", call create_component for a card, then input fields, then a button — and say "Here's your login form!" in text."""


class AdapterRegistry:
    """Registry for managing multiple agent adapters."""
    
    def __init__(self):
        self._adapters: Dict[str, type[AgentAdapter]] = {}
        self._instances: Dict[str, AgentAdapter] = {}
        
    def register(self, name: str, adapter_class: type[AgentAdapter]) -> None:
        """Register an adapter class."""
        self._adapters[name] = adapter_class
        
    def get(self, name: str) -> Optional[type[AgentAdapter]]:
        """Get registered adapter class."""
        return self._adapters.get(name)
        
    def create_instance(
        self,
        name: str,
        llm_service: LLMService,
        ui_actions: UIActionRegistry,
        session_manager: AgentSessionManager,
        **kwargs
    ) -> AgentAdapter:
        """Create and cache adapter instance."""
        if name not in self._instances:
            adapter_class = self.get(name)
            if not adapter_class:
                raise ValueError(f"Unknown adapter: {name}")
            self._instances[name] = adapter_class(
                llm_service, ui_actions, session_manager, **kwargs
            )
        return self._instances[name]
        
    def list_adapters(self) -> List[str]:
        """List all registered adapters."""
        return list(self._adapters.keys())


# Global adapter registry
adapter_registry = AdapterRegistry()
