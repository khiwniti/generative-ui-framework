"""
Component registry for managing UI component definitions
"""

import json
import logging
from typing import Any, Dict, List, Optional

import jsonschema
import redis.asyncio as redis

from ..models.component import (
    ComponentDefinition,
    ComponentFilter,
    ComponentInstance,
    ComponentType,
    ComponentValidationResult,
)

logger = logging.getLogger(__name__)


class ComponentRegistry:
    """Registry for managing component definitions"""

    def __init__(
        self, redis_url: str = "redis://localhost:6379", namespace: str = "genui"
    ):
        """
        Initialize component registry

        Args:
            redis_url: Redis connection URL
            namespace: Namespace prefix for Redis keys
        """
        self.redis_url = redis_url
        self.namespace = namespace
        self.redis_client: Optional[redis.Redis] = None
        self.components_cache: Dict[str, ComponentDefinition] = {}

    async def connect(self) -> None:
        """Connect to Redis"""
        try:
            self.redis_client = await redis.from_url(
                self.redis_url, encoding="utf-8", decode_responses=True
            )
            await self.redis_client.ping()
            logger.info(f"Component registry connected to Redis at {self.redis_url}")
        except Exception as e:
            logger.error(f"Failed to connect to Redis: {e}")
            logger.warning("Component registry running in in-memory mode")
            self.redis_client = None

    async def disconnect(self) -> None:
        """Disconnect from Redis"""
        if self.redis_client:
            await self.redis_client.aclose()
            logger.info("Component registry disconnected from Redis")

    def _get_redis_key(self, component_id: str, version: str = "latest") -> str:
        """Get Redis key for component"""
        return f"{self.namespace}:component:{component_id}:{version}"

    def _get_index_key(self) -> str:
        """Get Redis key for component index"""
        return f"{self.namespace}:components:index"

    async def register(self, definition: ComponentDefinition) -> None:
        """
        Register a component definition

        Args:
            definition: Component definition to register
        """
        component_key = self._get_redis_key(definition.id, definition.version)
        latest_key = self._get_redis_key(definition.id, "latest")

        try:
            # Store component definition
            if self.redis_client:
                await self.redis_client.set(
                    component_key, definition.model_dump_json()
                )
                # Update latest version pointer
                await self.redis_client.set(latest_key, definition.version)
                # Add to index
                await self.redis_client.sadd(self._get_index_key(), definition.id)

            # Update cache
            cache_key = f"{definition.id}:{definition.version}"
            self.components_cache[cache_key] = definition
            self.components_cache[f"{definition.id}:latest"] = definition

            logger.info(
                f"Registered component {definition.id} version {definition.version}"
            )

        except Exception as e:
            logger.error(f"Error registering component {definition.id}: {e}")
            raise

    async def get(
        self, component_id: str, version: str = "latest"
    ) -> Optional[ComponentDefinition]:
        """
        Get a component definition

        Args:
            component_id: Component ID
            version: Version (default: "latest")

        Returns:
            Component definition or None if not found
        """
        # Check cache first
        cache_key = f"{component_id}:{version}"
        if cache_key in self.components_cache:
            return self.components_cache[cache_key]

        # If version is "latest", resolve to actual version
        if version == "latest":
            try:
                if self.redis_client:
                    actual_version = await self.redis_client.get(
                        self._get_redis_key(component_id, "latest")
                    )
                    if actual_version:
                        version = actual_version
            except Exception as e:
                logger.error(f"Error resolving latest version for {component_id}: {e}")
                return None

        # Get from Redis
        component_key = self._get_redis_key(component_id, version)

        try:
            if self.redis_client:
                data = await self.redis_client.get(component_key)
                if data:
                    definition = ComponentDefinition.model_validate_json(data)
                    # Cache it
                    self.components_cache[cache_key] = definition
                    return definition
        except Exception as e:
            logger.error(f"Error getting component {component_id}: {e}")

        return None

    async def list(self, filter: Optional[ComponentFilter] = None) -> List[ComponentDefinition]:
        """
        List components with optional filtering

        Args:
            filter: Filter criteria

        Returns:
            List of component definitions
        """
        components: List[ComponentDefinition] = []

        try:
            if self.redis_client:
                # Get all component IDs from index
                component_ids = await self.redis_client.smembers(self._get_index_key())

                # Get latest version of each component
                for component_id in component_ids:
                    component = await self.get(component_id, "latest")
                    if component:
                        components.append(component)

            # Also check cache for in-memory mode
            else:
                seen_ids = set()
                for cache_key, component in self.components_cache.items():
                    if cache_key.endswith(":latest") and component.id not in seen_ids:
                        components.append(component)
                        seen_ids.add(component.id)

        except Exception as e:
            logger.error(f"Error listing components: {e}")

        # Apply filters
        if filter:
            if filter.type:
                components = [c for c in components if c.type == filter.type]
            if filter.category:
                components = [c for c in components if c.category == filter.category]
            if filter.tags:
                components = [
                    c
                    for c in components
                    if any(tag in c.tags for tag in filter.tags)
                ]
            if filter.search:
                search_lower = filter.search.lower()
                components = [
                    c
                    for c in components
                    if search_lower in c.name.lower()
                    or (c.description and search_lower in c.description.lower())
                ]

        return components

    async def delete(self, component_id: str, version: Optional[str] = None) -> None:
        """
        Delete a component

        Args:
            component_id: Component ID
            version: Specific version to delete (None = delete all versions)
        """
        try:
            if version:
                # Delete specific version
                component_key = self._get_redis_key(component_id, version)
                if self.redis_client:
                    await self.redis_client.delete(component_key)

                # Remove from cache
                cache_key = f"{component_id}:{version}"
                self.components_cache.pop(cache_key, None)

                logger.info(f"Deleted component {component_id} version {version}")
            else:
                # Delete all versions
                if self.redis_client:
                    # Get all keys for this component
                    pattern = f"{self.namespace}:component:{component_id}:*"
                    keys = await self.redis_client.keys(pattern)
                    if keys:
                        await self.redis_client.delete(*keys)
                    # Remove from index
                    await self.redis_client.srem(self._get_index_key(), component_id)

                # Clear cache
                keys_to_remove = [
                    k for k in self.components_cache if k.startswith(f"{component_id}:")
                ]
                for key in keys_to_remove:
                    self.components_cache.pop(key, None)

                logger.info(f"Deleted all versions of component {component_id}")

        except Exception as e:
            logger.error(f"Error deleting component {component_id}: {e}")
            raise

    def validate_props(
        self, component: ComponentDefinition, props: Dict[str, Any]
    ) -> ComponentValidationResult:
        """
        Validate component props against JSON Schema

        Args:
            component: Component definition
            props: Props to validate

        Returns:
            Validation result
        """
        if not component.props_schema:
            # No schema means all props are valid
            return ComponentValidationResult(valid=True, errors=[])

        try:
            jsonschema.validate(instance=props, schema=component.props_schema)
            return ComponentValidationResult(valid=True, errors=[])
        except jsonschema.ValidationError as e:
            return ComponentValidationResult(valid=False, errors=[str(e)])
        except jsonschema.SchemaError as e:
            logger.error(f"Invalid schema for component {component.id}: {e}")
            return ComponentValidationResult(
                valid=False, errors=[f"Invalid schema: {str(e)}"]
            )

    async def create_instance(
        self, component_id: str, props: Dict[str, Any], version: str = "latest"
    ) -> Optional[ComponentInstance]:
        """
        Create a component instance

        Args:
            component_id: Component ID
            props: Component props
            version: Component version

        Returns:
            Component instance or None if validation fails
        """
        # Get component definition
        component = await self.get(component_id, version)
        if not component:
            logger.error(f"Component {component_id} not found")
            return None

        # Validate props
        validation = self.validate_props(component, props)
        if not validation.valid:
            logger.error(
                f"Invalid props for component {component_id}: {validation.errors}"
            )
            return None

        # Merge with default props
        merged_props = {**component.default_props, **props}

        # Generate instance ID
        import uuid

        instance_id = str(uuid.uuid4())

        # Create instance
        return ComponentInstance(
            instance_id=instance_id,
            component_id=component_id,
            version=component.version,
            props=merged_props,
            children=[],
            state={},
        )

    async def get_versions(self, component_id: str) -> List[str]:
        """
        Get all versions of a component

        Args:
            component_id: Component ID

        Returns:
            List of version strings
        """
        versions: List[str] = []

        try:
            if self.redis_client:
                pattern = f"{self.namespace}:component:{component_id}:*"
                keys = await self.redis_client.keys(pattern)

                for key in keys:
                    # Extract version from key
                    parts = key.split(":")
                    if len(parts) >= 4:
                        version = parts[3]
                        if version != "latest":
                            versions.append(version)

        except Exception as e:
            logger.error(f"Error getting versions for {component_id}: {e}")

        return sorted(versions, reverse=True)  # Most recent first
