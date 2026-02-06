"""
API routes for component registry
"""

from typing import Dict, List, Optional

from fastapi import APIRouter, HTTPException, Query

from ..core.component_registry import ComponentRegistry
from ..models.component import (
    ComponentDefinition,
    ComponentFilter,
    ComponentInstance,
    ComponentValidationResult,
)

# This will be injected by main.py
component_registry: Optional[ComponentRegistry] = None


def set_component_registry(registry: ComponentRegistry) -> None:
    """Set the component registry instance"""
    global component_registry
    component_registry = registry


# Create router
router = APIRouter(prefix="/api/components", tags=["components"])


@router.get("/", response_model=List[ComponentDefinition])
async def list_components(
    type: Optional[str] = Query(None),
    category: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
):
    """List all components with optional filtering"""
    if not component_registry:
        raise HTTPException(status_code=500, detail="Component registry not initialized")

    # Build filter
    filter_obj = ComponentFilter(
        type=type if type else None,
        category=category,
        search=search,
    )

    components = await component_registry.list(filter_obj)
    return components


@router.get("/{component_id}", response_model=ComponentDefinition)
async def get_component(
    component_id: str,
    version: str = Query("latest", description="Component version"),
):
    """Get a specific component definition"""
    if not component_registry:
        raise HTTPException(status_code=500, detail="Component registry not initialized")

    component = await component_registry.get(component_id, version)

    if not component:
        raise HTTPException(
            status_code=404, detail=f"Component {component_id} not found"
        )

    return component


@router.get("/{component_id}/versions", response_model=List[str])
async def get_component_versions(component_id: str):
    """Get all versions of a component"""
    if not component_registry:
        raise HTTPException(status_code=500, detail="Component registry not initialized")

    versions = await component_registry.get_versions(component_id)
    return versions


@router.post("/", response_model=ComponentDefinition, status_code=201)
async def register_component(definition: ComponentDefinition):
    """Register a new component"""
    if not component_registry:
        raise HTTPException(status_code=500, detail="Component registry not initialized")

    # Check if component already exists
    existing = await component_registry.get(definition.id, definition.version)
    if existing:
        raise HTTPException(
            status_code=409,
            detail=f"Component {definition.id} version {definition.version} already exists",
        )

    await component_registry.register(definition)
    return definition


@router.put("/{component_id}", response_model=ComponentDefinition)
async def update_component(component_id: str, definition: ComponentDefinition):
    """Update a component (must match component_id in path)"""
    if not component_registry:
        raise HTTPException(status_code=500, detail="Component registry not initialized")

    if component_id != definition.id:
        raise HTTPException(
            status_code=400, detail="Component ID in path must match definition"
        )

    # Check if component exists
    existing = await component_registry.get(component_id, definition.version)
    if not existing:
        raise HTTPException(
            status_code=404,
            detail=f"Component {component_id} version {definition.version} not found",
        )

    # Re-register (overwrite)
    await component_registry.register(definition)
    return definition


@router.delete("/{component_id}", status_code=204)
async def delete_component(
    component_id: str,
    version: Optional[str] = Query(None, description="Specific version to delete"),
):
    """Delete a component or specific version"""
    if not component_registry:
        raise HTTPException(status_code=500, detail="Component registry not initialized")

    # Check if component exists
    component = await component_registry.get(component_id, version or "latest")
    if not component:
        raise HTTPException(status_code=404, detail=f"Component {component_id} not found")

    await component_registry.delete(component_id, version)


@router.post("/{component_id}/validate", response_model=ComponentValidationResult)
async def validate_props(
    component_id: str,
    props: Dict,
    version: str = Query("latest", description="Component version"),
):
    """Validate props against component schema"""
    if not component_registry:
        raise HTTPException(status_code=500, detail="Component registry not initialized")

    component = await component_registry.get(component_id, version)
    if not component:
        raise HTTPException(
            status_code=404, detail=f"Component {component_id} not found"
        )

    validation = component_registry.validate_props(component, props)
    return validation


@router.post("/{component_id}/instance", response_model=ComponentInstance)
async def create_instance(
    component_id: str,
    props: Dict,
    version: str = Query("latest", description="Component version"),
):
    """Create a component instance"""
    if not component_registry:
        raise HTTPException(status_code=500, detail="Component registry not initialized")

    instance = await component_registry.create_instance(component_id, props, version)

    if not instance:
        raise HTTPException(
            status_code=400,
            detail=f"Failed to create instance for component {component_id}",
        )

    return instance
