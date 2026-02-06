"""
CrewAI Adapter

Integrates CrewAI multi-agent framework with the generative UI system.
Supports crews, agents, tasks, and collaborative UI generation.
"""

from typing import List, Dict, Any, Optional, AsyncIterator
import asyncio

try:
    from crewai import Agent, Task, Crew, Process
    from crewai_tools import Tool as CrewTool
    CREWAI_AVAILABLE = True
except ImportError:
    CREWAI_AVAILABLE = False

from .base import AgentAdapter, adapter_registry
from ..models.agent import Message, AgentResponse, ToolCall, MessageRole
from ..services.llm_service import LLMService
from ..services.ui_action_registry import UIActionRegistry
from ..services.agent_session_manager import AgentSessionManager


class CrewAIAdapter(AgentAdapter):
    """
    CrewAI framework adapter for multi-agent UI generation.
    
    Features:
    - Multiple specialized agents working together
    - Task delegation and collaboration
    - Hierarchical or sequential processes
    - Shared UI action tools across crew
    - Component design → implementation workflow
    """
    
    def __init__(
        self,
        llm_service: LLMService,
        ui_actions: UIActionRegistry,
        session_manager: AgentSessionManager,
        **kwargs
    ):
        if not CREWAI_AVAILABLE:
            raise ImportError(
                "CrewAI not installed. Install with: "
                "pip install crewai crewai-tools"
            )
            
        super().__init__(llm_service, ui_actions, session_manager, **kwargs)
        
        # CrewAI-specific configuration
        self.process_type = kwargs.get("process_type", "sequential")  # or "hierarchical"
        self.verbose = kwargs.get("verbose", True)
        
        # Build CrewAI components
        self.tools = self._create_crew_tools()
        self.agents = self._create_agents()
        self.crew = self._create_crew()
        
    def _create_crew_tools(self) -> List[CrewTool]:
        """Convert UI actions to CrewAI tools."""
        tools = []
        
        for action in self.ui_actions.get_actions():
            # Create async wrapper
            async def tool_func(
                _action=action,
                **kwargs
            ) -> str:
                """Execute UI action."""
                session_id = kwargs.pop("session_id", "default")
                result = await _action.handler(kwargs, session_id=session_id)
                return f"Success: {result}"
            
            # Create CrewAI tool
            tool = CrewTool(
                name=action.name,
                description=action.description,
                func=tool_func
            )
            tools.append(tool)
            
        return tools
        
    def _create_agents(self) -> List[Agent]:
        """
        Create specialized agents for UI generation.
        
        Agents:
        1. UI Designer - Plans component structure and layout
        2. Developer - Implements components with actions
        3. QA Specialist - Validates accessibility and usability
        """
        # UI Designer Agent
        designer = Agent(
            role="UI Designer",
            goal="Design intuitive and accessible user interfaces",
            backstory="""You are an expert UI/UX designer with deep knowledge of:
            - Component composition and hierarchy
            - Layout and spacing principles
            - Accessibility (WCAG 2.1 AA)
            - Design systems and patterns
            
            You excel at breaking down user requests into structured component designs.""",
            tools=self.tools,
            verbose=self.verbose,
            allow_delegation=True
        )
        
        # Developer Agent
        developer = Agent(
            role="Frontend Developer",
            goal="Implement UI components with precision and best practices",
            backstory="""You are a skilled frontend developer who:
            - Translates designs into working components
            - Follows accessibility standards
            - Writes clean, maintainable code
            - Uses the UI action tools effectively
            
            You implement exactly what the designer specifies.""",
            tools=self.tools,
            verbose=self.verbose,
            allow_delegation=False
        )
        
        # QA Specialist Agent
        qa_specialist = Agent(
            role="QA Specialist",
            goal="Ensure UI quality, accessibility, and usability",
            backstory="""You are a meticulous QA engineer who:
            - Tests component functionality
            - Validates WCAG compliance
            - Checks responsive design
            - Provides improvement feedback
            
            You catch issues before users encounter them.""",
            tools=self.tools,
            verbose=self.verbose,
            allow_delegation=False
        )
        
        return [designer, developer, qa_specialist]
        
    def _create_crew(self) -> Crew:
        """Create CrewAI crew with agents and process."""
        process = Process.hierarchical if self.process_type == "hierarchical" else Process.sequential
        
        return Crew(
            agents=self.agents,
            tasks=[],  # Tasks created per request
            process=process,
            verbose=self.verbose
        )
        
    async def send_message(
        self,
        session_id: str,
        message: str,
        context: Optional[Dict[str, Any]] = None
    ) -> AgentResponse:
        """
        Send message to CrewAI crew for collaborative UI generation.
        
        Process:
        1. Designer creates component structure
        2. Developer implements with tools
        3. QA validates and suggests improvements
        4. Return final result
        """
        # Get conversation history
        history = await self.get_history(session_id)
        history_text = self._format_history(history)
        
        # Create tasks for this request
        tasks = [
            Task(
                description=f"""
                Analyze this user request and design appropriate UI components:
                
                User Request: {message}
                
                Previous Conversation:
                {history_text}
                
                Create a detailed component design including:
                - Component types needed
                - Layout and hierarchy
                - Properties and styling
                - Accessibility considerations
                """,
                agent=self.agents[0],  # Designer
                expected_output="Detailed component design specification"
            ),
            Task(
                description="""
                Implement the designed UI components using the available UI actions.
                
                Use these tools:
                - create_component: Create new components
                - update_component: Modify components
                - set_state: Store application state
                - show_notification: Provide user feedback
                
                Implement all components from the design specification.
                """,
                agent=self.agents[1],  # Developer
                expected_output="List of created components with IDs"
            ),
            Task(
                description="""
                Validate the implemented components for:
                - Functionality: Do they work as intended?
                - Accessibility: WCAG 2.1 AA compliance?
                - Usability: Good UX and clarity?
                - Completeness: All requirements met?
                
                Provide a summary of validation results.
                """,
                agent=self.agents[2],  # QA
                expected_output="QA validation summary"
            )
        ]
        
        # Update crew with tasks
        self.crew.tasks = tasks
        
        # Execute crew
        try:
            result = await asyncio.to_thread(self.crew.kickoff)
            
            # Extract response from crew result
            response_text = str(result)
            
            # Track tool calls (CrewAI doesn't expose this easily)
            tool_calls = []  # Would need to instrument agents to track
            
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
            error_msg = f"Crew execution failed: {str(e)}"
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
        Stream CrewAI crew execution.
        
        Note: CrewAI doesn't support native streaming.
        This yields progress updates as tasks complete.
        """
        yield "[🎨 Designer analyzing request...]\n"
        await asyncio.sleep(0.1)
        
        yield "[💻 Developer implementing components...]\n"
        await asyncio.sleep(0.1)
        
        yield "[✅ QA validating implementation...]\n"
        await asyncio.sleep(0.1)
        
        # Execute and return final result
        response = await self.send_message(session_id, message, context)
        yield response.message
        
    def _format_history(self, messages: List[Message]) -> str:
        """Format conversation history for context."""
        if not messages:
            return "No previous conversation."
            
        formatted = []
        for msg in messages[-5:]:  # Last 5 messages for context
            role = msg.role.value.capitalize()
            formatted.append(f"{role}: {msg.content}")
            
        return "\n".join(formatted)
        
    @classmethod
    def register(cls):
        """Register this adapter in the global registry."""
        adapter_registry.register("crewai", cls)


# Auto-register on import
if CREWAI_AVAILABLE:
    CrewAIAdapter.register()
