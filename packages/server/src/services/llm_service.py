"""
Placeholder LLM service implementation.
Provides a minimal interface used by adapters.
Replace with a real integration (e.g., OpenAI, Anthropic) as needed.
"""

from typing import Any, AsyncIterator, Dict, List, Optional


class LLMService:
    """Simple LLM service stub.

    The real service would call an external model API.
    For development, it echoes the prompt.
    """

    def __init__(
        self,
        base_url: str = "https://integrate.api.nvidia.com/v1",
        api_key: str = "",
        model: str = "nvidia/nemotron-4-340b-instruct",
        temperature: float = 0.7,
        timeout: int = 60,
    ) -> None:
        self.base_url = base_url
        self.api_key = api_key
        self.model = model
        self.temperature = temperature
        self.timeout = timeout

    def generate(self, prompt: str, **kwargs: Any) -> Dict[str, Any]:
        """Return a fake completion."""
        return {
            "model": self.model,
            "prompt": prompt,
            "completion": f"[Stub response from {self.model}]: {prompt}",
        }

    async def complete(
        self,
        messages: List[Dict[str, Any]],
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> Dict[str, Any]:
        """Stub chat completion."""
        last_msg = messages[-1].get("content", "") if messages else ""
        return {
            "model": model or self.model,
            "content": f"[Stub]: {last_msg}",
            "tool_calls": [],
        }

    async def complete_with_tools(
        self,
        messages: List[Dict[str, Any]],
        tools: Optional[List[Dict[str, Any]]] = None,
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> Dict[str, Any]:
        """Stub chat completion with tool calling."""
        last_msg = messages[-1].get("content", "") if messages else ""
        return {
            "model": model or self.model,
            "message": {
                "content": f"[Stub with tools]: {last_msg}",
                "tool_calls": [],
            },
        }

    async def stream(
        self,
        messages: List[Dict[str, Any]],
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> AsyncIterator[str]:
        """Stub streaming completion."""
        last_msg = messages[-1].get("content", "") if messages else ""
        yield f"[Stub stream]: {last_msg}"


__all__ = ["LLMService"]
