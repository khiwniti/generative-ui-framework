"""
Agent Adapters

Export all available agent framework adapters.
"""

from .base import AgentAdapter, AdapterRegistry, adapter_registry
from .openai_adapter import OpenAIAdapter

# Optional adapters (only import if dependencies available)
try:
    from .langchain_adapter import LangChainAdapter
except ImportError:
    LangChainAdapter = None

try:
    from .crewai_adapter import CrewAIAdapter
except ImportError:
    CrewAIAdapter = None


__all__ = [
    "AgentAdapter",
    "AdapterRegistry",
    "adapter_registry",
    "OpenAIAdapter",
    "LangChainAdapter",
    "CrewAIAdapter",
]
