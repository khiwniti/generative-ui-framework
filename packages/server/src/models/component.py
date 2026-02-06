"""
Component data models for the UI component system
"""

from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field, ConfigDict


class ComponentType(str, Enum):
    """Standard component types"""

    BUTTON = "button"
    INPUT = "input"
    CARD = "card"
    TEXT = "text"
    CONTAINER = "container"
    FORM = "form"
    SELECT = "select"
    CHECKBOX = "checkbox"
    RADIO = "radio"
    CUSTOM = "custom"


class ComponentDefinition(BaseModel):
    """Component definition with schema"""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(..., description="Unique component identifier")
    type: ComponentType = Field(..., description="Component type")
    name: str = Field(..., description="Display name")
    version: str = Field(default="1.0.0", description="Semantic version")
    description: Optional[str] = Field(None, description="Component description")
    category: Optional[str] = Field(None, description="Component category")
    tags: List[str] = Field(default_factory=list, description="Component tags")

    # JSON Schema for props validation
    props_schema: Dict[str, Any] = Field(
        default_factory=dict, description="JSON Schema for component props"
    )

    # Default prop values
    default_props: Dict[str, Any] = Field(
        default_factory=dict, description="Default prop values"
    )

    # Metadata
    metadata: Dict[str, Any] = Field(
        default_factory=dict, description="Additional metadata"
    )

    # Examples
    examples: List[Dict[str, Any]] = Field(
        default_factory=list, description="Usage examples"
    )


class ComponentInstance(BaseModel):
    """Runtime component instance"""

    model_config = ConfigDict(extra="allow")

    instance_id: str = Field(..., description="Unique instance identifier")
    component_id: str = Field(..., description="Component definition ID")
    version: str = Field(..., description="Component version")
    props: Dict[str, Any] = Field(
        default_factory=dict, description="Component props"
    )
    children: List["ComponentInstance"] = Field(
        default_factory=list, description="Child components"
    )
    state: Dict[str, Any] = Field(
        default_factory=dict, description="Component state"
    )


class ComponentFilter(BaseModel):
    """Filter for listing components"""

    type: Optional[ComponentType] = None
    category: Optional[str] = None
    tags: Optional[List[str]] = None
    search: Optional[str] = None


class ComponentValidationResult(BaseModel):
    """Result of props validation"""

    valid: bool = Field(..., description="Whether props are valid")
    errors: List[str] = Field(
        default_factory=list, description="Validation error messages"
    )
