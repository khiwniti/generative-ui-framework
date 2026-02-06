"""Security utilities for XSS prevention and input sanitization."""
import html
import re
from typing import Any, Dict


def sanitize_html(content: str) -> str:
    """
    Sanitize HTML content to prevent XSS attacks.

    Escapes HTML special characters and removes dangerous patterns.
    """
    # Escape HTML entities
    content = html.escape(content)

    # Remove script tags
    content = re.sub(r'<script[^>]*>.*?</script>', '', content, flags=re.DOTALL | re.IGNORECASE)

    # Remove event handlers
    content = re.sub(r'on\w+\s*=', '', content, flags=re.IGNORECASE)

    # Remove javascript: protocol
    content = re.sub(r'javascript:', '', content, flags=re.IGNORECASE)

    return content


def validate_event_handler(handler: str) -> bool:
    """
    Validate that event handler is safe (non-executable string).

    Returns False if handler contains dangerous patterns.
    """
    dangerous_patterns = [
        'eval(',
        'exec(',
        'Function(',
        '__import__',
        'import ',
        'require(',
        'process.',
        'child_process',
        'fs.',
        'path.',
    ]

    handler_lower = handler.lower()
    return not any(pattern.lower() in handler_lower for pattern in dangerous_patterns)


def sanitize_props(props: Dict[str, Any]) -> Dict[str, Any]:
    """
    Sanitize component props to prevent XSS.

    Recursively sanitizes string values in props dictionary.
    """
    sanitized = {}

    for key, value in props.items():
        if isinstance(value, str):
            sanitized[key] = sanitize_html(value)
        elif isinstance(value, dict):
            sanitized[key] = sanitize_props(value)
        elif isinstance(value, list):
            sanitized[key] = [
                sanitize_html(item) if isinstance(item, str) else item
                for item in value
            ]
        else:
            sanitized[key] = value

    return sanitized


def prevent_code_injection(value: Any) -> bool:
    """
    Check if value contains code injection attempts.

    Returns False if dangerous patterns are detected.
    """
    if not isinstance(value, str):
        return True

    dangerous_patterns = [
        '__import__',
        'exec(',
        'eval(',
        'compile(',
        'open(',
        'input(',
        'file(',
    ]

    value_lower = value.lower()
    return not any(pattern.lower() in value_lower for pattern in dangerous_patterns)
