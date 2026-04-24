"""
NVIDIA NIM Service -- Real LLM integration for component generation.

Provides:
- Chat completion via NVIDIA NIM API (OpenAI-compatible)
- Structured JSON output for component schema generation
- Tool/function calling support
- Streaming responses
- Retry with exponential backoff
- Token usage tracking
"""

import asyncio
import json
import logging
from typing import Any, AsyncIterator, Dict, List, Optional

import httpx

logger = logging.getLogger(__name__)

# Default NIM models for structured output
NIM_MODELS = {
    "nemotron": "nvidia/nemotron-4-340b-instruct",
    "llama_3_1": "meta/llama-3.1-70b-instruct",
    "llama_3_3": "meta/llama-3.3-70b-instruct",
}

COMPONENT_SCHEMA = {
    "type": "object",
    "properties": {
        "component_type": {
            "type": "string",
            "enum": ["button", "input", "card", "text", "container", "form", "select", "checkbox", "radio"],
        },
        "id": {"type": "string"},
        "props": {"type": "object"},
        "children": {"type": "array", "items": {"type": "object"}},
        "style": {"type": "object"},
    },
    "required": ["component_type", "id"],
}


class NIMError(Exception):
    """NVIDIA NIM API error."""
    pass


class NIMService:
    """NVIDIA NIM API service for LLM calls.

    Uses the OpenAI-compatible NIM endpoint for chat completions,
    structured output, and tool calling.
    """

    def __init__(
        self,
        base_url: str = "https://integrate.api.nvidia.com/v1",
        api_key: str = "",
        model: str = NIM_MODELS["nemotron"],
        temperature: float = 0.7,
        timeout: int = 60,
        max_retries: int = 3,
    ) -> None:
        self.base_url = base_url.rstrip("/") + "/"
        self.api_key = api_key
        self.model = model
        self.temperature = temperature
        self.timeout = timeout
        self.max_retries = max_retries
        self._client: Optional[httpx.AsyncClient] = None

    async def _get_client(self) -> httpx.AsyncClient:
        """Get or create the HTTP client."""
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                base_url=self.base_url,
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                },
                timeout=self.timeout,
            )
        return self._client

    async def close(self) -> None:
        """Close the HTTP client."""
        if self._client and not self._client.is_closed:
            await self._client.aclose()

    async def _request(
        self,
        endpoint: str,
        payload: Dict[str, Any],
        retries: Optional[int] = None,
    ) -> Dict[str, Any]:
        """Make an API request with retry logic."""
        retries = retries or self.max_retries
        client = await self._get_client()

        for attempt in range(retries):
            try:
                response = await client.post(endpoint, json=payload)
                response.raise_for_status()
                return response.json()
            except httpx.HTTPStatusError as e:
                if e.response.status_code == 429 and attempt < retries - 1:
                    # Rate limited -- exponential backoff
                    wait = 2 ** attempt
                    logger.warning(
                        f"NIM rate limited, retrying in {wait}s "
                        f"(attempt {attempt + 1}/{retries})"
                    )
                    await asyncio.sleep(wait)
                else:
                    raise NIMError(
                        f"NIM API error {e.response.status_code}: "
                        f"{e.response.text}"
                    )
            except httpx.ConnectTimeout:
                if attempt < retries - 1:
                    wait = 2 ** attempt
                    logger.warning(
                        f"NIM connection timeout, retrying in {wait}s "
                        f"(attempt {attempt + 1}/{retries})"
                    )
                    await asyncio.sleep(wait)
                else:
                    raise NIMError("NIM API connection timeout after retries")

        raise NIMError("NIM API request failed after all retries")

    async def complete(
        self,
        messages: List[Dict[str, Any]],
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> Dict[str, Any]:
        """Chat completion via NIM API.

        Args:
            messages: List of message dicts with 'role' and 'content'
            model: Override model (default: self.model)
            temperature: Override temperature
            max_tokens: Override max tokens

        Returns:
            Dict with 'model', 'content', 'tool_calls', 'usage'
        """
        payload = {
            "model": model or self.model,
            "messages": messages,
            "temperature": temperature if temperature is not None else self.temperature,
            "max_tokens": max_tokens or 4096,
        }

        result = await self._request("chat/completions", payload)

        choice = result.get("choices", [{}])[0]
        message = choice.get("message", {})
        content = message.get("content", "")
        tool_calls = message.get("tool_calls", [])

        return {
            "model": result.get("model", self.model),
            "content": content,
            "tool_calls": tool_calls,
            "usage": result.get("usage", {}),
        }

    async def complete_with_tools(
        self,
        messages: List[Dict[str, Any]],
        tools: Optional[List[Dict[str, Any]]] = None,
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> Dict[str, Any]:
        """Chat completion with tool/function calling.

        Args:
            messages: List of message dicts
            tools: List of OpenAI function tool definitions
            model: Override model
            temperature: Override temperature
            max_tokens: Override max tokens

        Returns:
            Dict with 'model', 'message' (content + tool_calls), 'usage'
        """
        payload = {
            "model": model or self.model,
            "messages": messages,
            "temperature": temperature if temperature is not None else self.temperature,
            "max_tokens": max_tokens or 4096,
        }

        if tools:
            payload["tools"] = tools

        result = await self._request("chat/completions", payload)

        choice = result.get("choices", [{}])[0]
        message = choice.get("message", {})
        content = message.get("content", "")
        tool_calls = message.get("tool_calls", [])

        return {
            "model": result.get("model", self.model),
            "message": {
                "content": content,
                "tool_calls": tool_calls,
            },
            "usage": result.get("usage", {}),
        }

    async def stream(
        self,
        messages: List[Dict[str, Any]],
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> AsyncIterator[str]:
        """Stream chat completion via NIM API.

        Yields text chunks as they arrive.
        """
        payload = {
            "model": model or self.model,
            "messages": messages,
            "stream": True,
            "temperature": temperature if temperature is not None else self.temperature,
            "max_tokens": max_tokens or 4096,
        }

        client = await self._get_client()

        async with client.stream("POST", "/chat/completions", json=payload) as response:
            response.raise_for_status()
            async for line in response.aiter_lines():
                if not line or line.startswith(":"):
                    continue
                if line.startswith("data: "):
                    data_str = line[6:]
                    if data_str == "[DONE]":
                        break
                    try:
                        data = json.loads(data_str)
                        delta = data.get("choices", [{}])[0].get("delta", {})
                        content = delta.get("content", "")
                        if content:
                            yield content
                    except json.JSONDecodeError:
                        continue

    async def generate_component(
        self,
        prompt: str,
        session_id: str,
        existing_components: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        """Generate a component schema from natural language.

        Uses structured output mode to ensure valid JSON.

        Args:
            prompt: Natural language description of the component
            session_id: Session identifier for context
            existing_components: Currently rendered components for context

        Returns:
            Dict with 'component' (validated schema) and 'explanation'
        """
        context = ""
        if existing_components:
            context = f"\nCurrently rendered components: {json.dumps(existing_components, indent=2)}"

        system_prompt = (
            "You are a UI component generator. Given a natural language description, "
            "output a valid JSON object matching the component schema.\n\n"
            "Schema:\n"
            f"{json.dumps(COMPONENT_SCHEMA, indent=2)}\n\n"
            "Rules:\n"
            "- Output ONLY valid JSON, no markdown, no explanation\n"
            "- Use kebab-case for component IDs\n"
            "- Include appropriate props for the component type\n"
            f"{context}"
        )

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": prompt},
        ]

        result = await self._request(
            "/chat/completions",
            {
                "model": self.model,
                "messages": messages,
                "temperature": 0.3,  # Low temperature for structured output
                "max_tokens": 2048,
            },
        )

        content = result.get("choices", [{}])[0].get("message", {}).get("content", "")

        # Strip markdown code fences if present
        content = content.strip()
        if content.startswith("```"):
            lines = content.split("\n")
            if lines[0].startswith("```"):
                lines = lines[1:]
            if lines and lines[-1].startswith("```"):
                lines = lines[:-1]
            content = "\n".join(lines)

        try:
            component = json.loads(content)
        except json.JSONDecodeError as e:
            raise NIMError(
                f"NIM returned invalid JSON for component generation: {e}\n"
                f"Raw content: {content[:500]}"
            )

        # Basic validation
        if "component_type" not in component or "id" not in component:
            raise NIMError(
                f"Generated component missing required fields: {component.keys()}"
            )

        return {
            "component": component,
            "usage": result.get("usage", {}),
        }

    # Alias for backward compatibility with LLMService interface
    generate = complete


__all__ = ["NIMService", "NIMError", "NIM_MODELS"]
