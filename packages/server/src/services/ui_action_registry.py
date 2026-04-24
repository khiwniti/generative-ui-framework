"""
Stub UIActionRegistry for server startup.
The real implementation would map UI actions to handlers.
For now, provide a minimal API used by adapters.
"""

from typing import Callable, Dict

class UIActionRegistry:
    """Registry for UI actions.
    Allows adapters to register and retrieve callables.
    """

    def __init__(self) -> None:
        self._registry: Dict[str, Callable] = {}

    def register(self, name: str, handler: Callable) -> None:
        """Register a handler for a given action name."""
        self._registry[name] = handler

    def get(self, name: str) -> Callable:
        """Retrieve a registered handler, or raise KeyError."""
        return self._registry[name]

    def all_actions(self) -> Dict[str, Callable]:
        """Return a copy of the registry dictionary."""
        return dict(self._registry)

# Provide a module‑level singleton for convenience
ui_action_registry = UIActionRegistry()

__all__ = ["UIActionRegistry", "ui_action_registry"]
