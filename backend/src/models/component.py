"""Component schema and definition models."""
from typing import Any, Dict, List, Optional
from uuid import uuid4

from pydantic import BaseModel, Field, field_validator


class ComponentMetadata(BaseModel):
    """Metadata for component tracking."""

    generated_by: Optional[str] = None
    timestamp: Optional[int] = None
    version: str = "1.0.0"
    tags: List[str] = Field(default_factory=list)


class ComponentSchema(BaseModel):
    """Schema for a UI component."""

    id: Optional[str] = Field(default_factory=lambda: str(uuid4()))
    type: str = Field(..., min_length=1)
    props: Dict[str, Any] = Field(default_factory=dict)
    children: Optional[List['ComponentSchema']] = Field(default_factory=list)
    metadata: ComponentMetadata = Field(default_factory=ComponentMetadata)
    events: Optional[Dict[str, str]] = Field(default_factory=dict)

    @field_validator('type')
    @classmethod
    def validate_type(cls, v: str) -> str:
        """Ensure type is non-empty."""
        if not v or not v.strip():
            raise ValueError("Component type must be non-empty")
        return v.strip()

    @field_validator('events')
    @classmethod
    def validate_events(cls, v: Optional[Dict[str, str]]) -> Optional[Dict[str, str]]:
        """Ensure event handlers are non-executable strings."""
        if v:
            for key, value in v.items():
                if not isinstance(value, str):
                    raise ValueError(f"Event handler '{key}' must be a string")
                # Basic check for code injection attempts
                dangerous_patterns = ['eval(', 'exec(', 'Function(', '__import__']
                if any(pattern in value for pattern in dangerous_patterns):
                    raise ValueError(f"Event handler '{key}' contains dangerous patterns")
        return v


class ComponentDefinition(BaseModel):
    """Component type definition for registry."""

    type: str = Field(..., min_length=1)
    display_name: str
    description: str
    schema: Dict[str, Any]  # JSON Schema for props validation
    category: str
    tags: List[str] = Field(default_factory=list)
    version: str
    examples: List[Dict[str, Any]] = Field(default_factory=list)
    deprecated: bool = False


# Enable recursive model for children
ComponentSchema.model_rebuild()
