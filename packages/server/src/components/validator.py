"""
Component validation system for security and accessibility
"""

import re
from typing import Any, Dict, List, Optional, Tuple
from pydantic import BaseModel


class ValidationResult(BaseModel):
    """Result of component validation"""

    is_valid: bool
    errors: List[str] = []
    warnings: List[str] = []
    severity: str = "info"  # info, warning, error, critical


class ComponentValidator:
    """
    Validates component schemas for security and accessibility
    """

    # XSS patterns to detect code injection
    XSS_PATTERNS = [
        r"<script[^>]*>.*?</script>",
        r"javascript:",
        r"on\w+\s*=",  # Event handlers (onclick, onload, etc.)
        r"<iframe",
        r"<object",
        r"<embed",
        r"<link",
        r"eval\(",
        r"expression\(",
        r"import\(",
        r"document\.",
        r"window\.",
        r"__proto__",
        r"constructor",
    ]

    # SQL injection patterns
    SQL_PATTERNS = [
        r"(union|select|insert|update|delete|drop|create|alter)\s+",
        r";\s*(drop|delete|truncate)",
        r"'\s*or\s*'",
        r"--\s*$",
    ]

    # Unsafe HTML attributes
    UNSAFE_ATTRIBUTES = {
        "srcdoc",
        "formaction",
        "sandbox",
        "codebase",
        "data",
    }

    # Required WCAG 2.1 AA attributes for accessibility
    ACCESSIBILITY_REQUIREMENTS = {
        "button": ["aria-label", "text"],
        "input": ["label", "aria-label", "placeholder"],
        "img": ["alt"],
        "link": ["aria-label", "text"],
        "form": ["aria-label", "legend"],
    }

    def __init__(self):
        self.xss_regex = re.compile(
            "|".join(self.XSS_PATTERNS), re.IGNORECASE | re.MULTILINE
        )
        self.sql_regex = re.compile(
            "|".join(self.SQL_PATTERNS), re.IGNORECASE | re.MULTILINE
        )

    def validate_component(
        self, component_type: str, props: Dict[str, Any], strict: bool = True
    ) -> ValidationResult:
        """
        Validate a component for security and accessibility

        Args:
            component_type: Type of component (button, input, etc.)
            props: Component properties
            strict: If True, fail on warnings. If False, only fail on errors.

        Returns:
            ValidationResult with is_valid, errors, warnings
        """
        result = ValidationResult(is_valid=True)

        # Security validation
        xss_result = self._check_xss(props)
        result.errors.extend(xss_result[1])
        if not xss_result[0]:
            result.is_valid = False
            result.severity = "critical"

        sql_result = self._check_sql_injection(props)
        result.errors.extend(sql_result[1])
        if not sql_result[0]:
            result.is_valid = False
            result.severity = "critical"

        unsafe_attrs = self._check_unsafe_attributes(props)
        if unsafe_attrs:
            result.errors.extend(
                [f"Unsafe attribute detected: {attr}" for attr in unsafe_attrs]
            )
            result.is_valid = False
            result.severity = "error"

        # Accessibility validation
        a11y_result = self._check_accessibility(component_type, props)
        if not a11y_result[0]:
            result.warnings.extend(a11y_result[1])
            if strict:
                result.is_valid = False
                result.severity = "warning"

        # Schema validation
        schema_result = self._validate_schema(component_type, props)
        if not schema_result[0]:
            result.errors.extend(schema_result[1])
            result.is_valid = False
            if result.severity == "info":
                result.severity = "error"

        return result

    def _check_xss(self, props: Dict[str, Any]) -> Tuple[bool, List[str]]:
        """Check for XSS injection patterns"""
        errors = []

        def check_value(value: Any, path: str = "") -> None:
            if isinstance(value, str):
                if self.xss_regex.search(value):
                    errors.append(
                        f"Potential XSS detected in {path or 'component'}: {value[:50]}"
                    )
            elif isinstance(value, dict):
                for k, v in value.items():
                    check_value(v, f"{path}.{k}" if path else k)
            elif isinstance(value, list):
                for i, item in enumerate(value):
                    check_value(item, f"{path}[{i}]")

        check_value(props)
        return len(errors) == 0, errors

    def _check_sql_injection(self, props: Dict[str, Any]) -> Tuple[bool, List[str]]:
        """Check for SQL injection patterns"""
        errors = []

        def check_value(value: Any, path: str = "") -> None:
            if isinstance(value, str):
                if self.sql_regex.search(value):
                    errors.append(
                        f"Potential SQL injection in {path or 'component'}: {value[:50]}"
                    )
            elif isinstance(value, dict):
                for k, v in value.items():
                    check_value(v, f"{path}.{k}" if path else k)
            elif isinstance(value, list):
                for i, item in enumerate(value):
                    check_value(item, f"{path}[{i}]")

        check_value(props)
        return len(errors) == 0, errors

    def _check_unsafe_attributes(self, props: Dict[str, Any]) -> List[str]:
        """Check for unsafe HTML attributes"""
        unsafe = []

        def check_props(p: Dict[str, Any]) -> None:
            for key in p.keys():
                if key.lower() in self.UNSAFE_ATTRIBUTES:
                    unsafe.append(key)
            # Check nested props
            if "props" in p and isinstance(p["props"], dict):
                check_props(p["props"])

        check_props(props)
        return unsafe

    def _check_accessibility(
        self, component_type: str, props: Dict[str, Any]
    ) -> Tuple[bool, List[str]]:
        """Check WCAG 2.1 AA accessibility requirements"""
        warnings = []

        # Get requirements for this component type
        requirements = self.ACCESSIBILITY_REQUIREMENTS.get(component_type.lower(), [])
        if not requirements:
            return True, []  # No specific requirements for this type

        # Check if at least one required attribute is present
        has_required = False
        for req in requirements:
            if req in props:
                value = props[req]
                if value and (isinstance(value, str) and len(value.strip()) > 0):
                    has_required = True
                    break

        if not has_required:
            warnings.append(
                f"Missing accessibility attribute for {component_type}. "
                f"Provide one of: {', '.join(requirements)}"
            )

        # Check color contrast (if styles are provided)
        if "style" in props or "className" in props:
            # Note: Full color contrast checking requires color parsing
            # This is a simplified check
            style_str = str(props.get("style", ""))
            if "color" in style_str and "background" not in style_str:
                warnings.append(
                    "Color specified without background - may have contrast issues"
                )

        return len(warnings) == 0, warnings

    def _validate_schema(
        self, component_type: str, props: Dict[str, Any]
    ) -> Tuple[bool, List[str]]:
        """Validate component schema structure"""
        errors = []

        # Check for required fields
        if not component_type:
            errors.append("Component type is required")

        if not isinstance(props, dict):
            errors.append("Props must be a dictionary")

        # Type-specific validation
        if component_type == "input":
            if "type" not in props:
                errors.append("Input components must specify 'type' prop")

        if component_type == "form":
            if "fields" in props:
                fields = props["fields"]
                if not isinstance(fields, list):
                    errors.append("Form 'fields' must be a list")
                else:
                    for i, field in enumerate(fields):
                        if not isinstance(field, dict):
                            errors.append(f"Form field {i} must be a dictionary")
                        elif "name" not in field:
                            errors.append(f"Form field {i} missing required 'name'")

        return len(errors) == 0, errors

    def sanitize_component(
        self, component_type: str, props: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Sanitize component props by removing/escaping dangerous content

        Returns:
            Sanitized props dictionary
        """
        sanitized = {}

        for key, value in props.items():
            # Skip unsafe attributes
            if key.lower() in self.UNSAFE_ATTRIBUTES:
                continue

            # Recursively sanitize nested dicts
            if isinstance(value, dict):
                sanitized[key] = self.sanitize_component(component_type, value)
            # Sanitize lists
            elif isinstance(value, list):
                sanitized[key] = [
                    self._sanitize_value(item) for item in value
                ]
            # Sanitize strings
            else:
                sanitized[key] = self._sanitize_value(value)

        return sanitized

    def _sanitize_value(self, value: Any) -> Any:
        """Sanitize a single value"""
        if isinstance(value, str):
            # Remove script tags
            value = re.sub(r"<script[^>]*>.*?</script>", "", value, flags=re.IGNORECASE)
            # Remove javascript: protocol
            value = re.sub(r"javascript:", "", value, flags=re.IGNORECASE)
            # Remove event handlers
            value = re.sub(r"\s*on\w+\s*=\s*[\"'][^\"']*[\"']", "", value)
        elif isinstance(value, dict):
            return {k: self._sanitize_value(v) for k, v in value.items()}
        elif isinstance(value, list):
            return [self._sanitize_value(item) for item in value]

        return value


# Singleton instance
component_validator = ComponentValidator()
