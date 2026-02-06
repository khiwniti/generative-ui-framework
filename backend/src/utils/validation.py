"""Validation utilities for schema and input validation."""
import re
from typing import Any, Dict, List
from jsonschema import Draft7Validator, ValidationError as JSONValidationError


def validate_against_schema(data: Dict[str, Any], schema: Dict[str, Any]) -> tuple[bool, List[str]]:
    """
    Validate data against JSON schema.

    Returns:
        Tuple of (is_valid, error_messages)
    """
    validator = Draft7Validator(schema)
    errors = list(validator.iter_errors(data))

    if not errors:
        return True, []

    error_messages = [f"{'.'.join(str(p) for p in e.path)}: {e.message}" for e in errors]
    return False, error_messages


def sanitize_string(value: str) -> str:
    """Sanitize string input by removing potentially dangerous content."""
    # Remove null bytes
    value = value.replace('\x00', '')

    # Remove control characters except newlines and tabs
    value = ''.join(char for char in value if char in '\n\t' or not char.isspace() or char == ' ')

    return value.strip()


def validate_url_path(path: str) -> bool:
    """Validate URL path format."""
    pattern = r'^/[a-zA-Z0-9/_-]*$'
    return bool(re.match(pattern, path))


def validate_component_id(component_id: str) -> bool:
    """Validate component ID format (UUID v4)."""
    uuid_pattern = r'^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$'
    return bool(re.match(uuid_pattern, component_id, re.IGNORECASE))
