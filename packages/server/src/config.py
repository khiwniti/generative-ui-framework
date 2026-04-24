"""
Application settings loaded from environment variables and .env files.
"""

import os
from typing import Optional

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application configuration with sensible defaults for development."""

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "extra": "ignore",
    }

    # -- Server --
    app_host: str = Field(default="0.0.0.0", description="Host to bind the server to")
    app_port: int = Field(default=8000, description="Port to bind the server to")
    log_level: str = Field(default="INFO", description="Logging level (DEBUG, INFO, WARNING, ERROR)")
    debug: bool = Field(default=False, description="Enable debug mode")

    # -- CORS --
    cors_origins: str = Field(
        default="http://localhost:3000,http://localhost:5173,http://localhost:3001",
        description="Comma-separated list of allowed CORS origins",
    )

    @property
    def cors_origins_list(self) -> list[str]:
        """Parse CORS origins into a list."""
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    # -- Redis --
    redis_url: str = Field(default="redis://localhost:6379/0", description="Redis connection URL")
    redis_password: Optional[str] = Field(default=None, description="Redis password (if required)")

    # -- Session --
    session_ttl: int = Field(default=3600, description="Session TTL in seconds (default: 1 hour)")

    # -- LLM / NVIDIA NIM --
    llm_provider: str = Field(
        default="nim",
        description="LLM provider: 'nim' (NVIDIA NIM), 'openai', 'stub'",
    )
    llm_base_url: str = Field(
        default="https://integrate.api.nvidia.com/v1",
        description="LLM API base URL",
    )
    llm_api_key: str = Field(
        default="",
        description="LLM API key (NVIDIA_API_KEY for NIM, OPENAI_API_KEY for OpenAI)",
    )
    llm_model: str = Field(
        default="nvidia/nemotron-4-340b-instruct",
        description="Model name/ID to use for generation",
    )
    llm_temperature: float = Field(default=0.7, description="Sampling temperature")
    llm_timeout: int = Field(default=60, description="Request timeout in seconds")
    llm_max_tokens: int = Field(default=4096, description="Maximum tokens in response")

    # -- NIM-specific --
    nim_endpoint: Optional[str] = Field(
        default=None,
        description="Explicit NVIDIA NIM endpoint URL (overrides llm_base_url if set)",
    )

    # -- JSON Schema output (for structured component generation) --
    nim_enable_json_mode: bool = Field(
        default=True,
        description="Enable JSON schema output mode for NIM",
    )

    # -- Authentication --
    auth_required: bool = Field(
        default=False,
        description="Require JWT authentication (set True for production)",
    )
    auth_secret_key: str = Field(
        default="",
        description="JWT secret key for token validation",
    )
    auth_algorithm: str = Field(default="HS256", description="JWT algorithm")

    # -- Rate limiting --
    rate_limit_enabled: bool = Field(
        default=False,
        description="Enable rate limiting (set True for production)",
    )

    @model_validator(mode="after")
    def resolve_llm_base_url(self) -> "Settings":
        """Use nim_endpoint as llm_base_url if explicitly set."""
        if self.nim_endpoint:
            self.llm_base_url = self.nim_endpoint
        return self

    @model_validator(mode="after")
    def check_api_key(self) -> "Settings":
        """Warn if API key is empty (non-blocking for dev mode)."""
        if not self.llm_api_key and self.llm_provider != "stub":
            import warnings
            warnings.warn(
                "LLM API key is empty. Set NVIDIA_API_KEY or OPENAI_API_KEY "
                f"for provider '{self.llm_provider}'. Using stub mode."
            )
        return self


# Singleton instance
settings = Settings()

__all__ = ["Settings", "settings"]
