"""
Default component library
"""

from ..models.component import ComponentDefinition, ComponentType


def get_default_components() -> list[ComponentDefinition]:
    """Get list of default component definitions"""

    return [
        # Button Component
        ComponentDefinition(
            id="button",
            type=ComponentType.BUTTON,
            name="Button",
            version="1.0.0",
            description="Interactive button component",
            category="input",
            tags=["interactive", "form", "action"],
            props_schema={
                "type": "object",
                "properties": {
                    "label": {"type": "string", "description": "Button text"},
                    "variant": {
                        "type": "string",
                        "enum": ["primary", "secondary", "destructive", "ghost"],
                        "default": "primary",
                    },
                    "size": {
                        "type": "string",
                        "enum": ["small", "medium", "large"],
                        "default": "medium",
                    },
                    "disabled": {"type": "boolean", "default": False},
                    "onClick": {"type": "string", "description": "Click handler name"},
                },
                "required": ["label"],
            },
            default_props={"variant": "primary", "size": "medium", "disabled": False},
            examples=[
                {
                    "name": "Primary button",
                    "props": {"label": "Click me", "variant": "primary"},
                },
                {
                    "name": "Destructive button",
                    "props": {"label": "Delete", "variant": "destructive"},
                },
            ],
        ),
        # Input Component
        ComponentDefinition(
            id="input",
            type=ComponentType.INPUT,
            name="Input",
            version="1.0.0",
            description="Text input field",
            category="input",
            tags=["form", "text"],
            props_schema={
                "type": "object",
                "properties": {
                    "type": {
                        "type": "string",
                        "enum": ["text", "number", "email", "password", "tel", "url"],
                        "default": "text",
                    },
                    "placeholder": {"type": "string"},
                    "defaultValue": {"type": "string"},
                    "disabled": {"type": "boolean", "default": False},
                    "required": {"type": "boolean", "default": False},
                    "label": {"type": "string"},
                    "error": {"type": "string"},
                },
            },
            default_props={"type": "text", "disabled": False, "required": False},
            examples=[
                {"name": "Text input", "props": {"label": "Name", "type": "text"}},
                {
                    "name": "Email input",
                    "props": {
                        "label": "Email",
                        "type": "email",
                        "placeholder": "user@example.com",
                    },
                },
            ],
        ),
        # Card Component
        ComponentDefinition(
            id="card",
            type=ComponentType.CARD,
            name="Card",
            version="1.0.0",
            description="Container card with header, body, and footer",
            category="layout",
            tags=["container", "layout"],
            props_schema={
                "type": "object",
                "properties": {
                    "title": {"type": "string"},
                    "subtitle": {"type": "string"},
                    "variant": {
                        "type": "string",
                        "enum": ["default", "outlined", "elevated"],
                        "default": "default",
                    },
                    "padding": {
                        "type": "string",
                        "enum": ["none", "small", "medium", "large"],
                        "default": "medium",
                    },
                },
            },
            default_props={"variant": "default", "padding": "medium"},
            examples=[
                {
                    "name": "Simple card",
                    "props": {"title": "Card Title", "variant": "outlined"},
                },
            ],
        ),
        # Text Component
        ComponentDefinition(
            id="text",
            type=ComponentType.TEXT,
            name="Text",
            version="1.0.0",
            description="Text display component",
            category="display",
            tags=["text", "typography"],
            props_schema={
                "type": "object",
                "properties": {
                    "content": {"type": "string"},
                    "variant": {
                        "type": "string",
                        "enum": [
                            "h1",
                            "h2",
                            "h3",
                            "h4",
                            "h5",
                            "h6",
                            "body",
                            "caption",
                            "label",
                        ],
                        "default": "body",
                    },
                    "color": {"type": "string"},
                    "align": {
                        "type": "string",
                        "enum": ["left", "center", "right", "justify"],
                        "default": "left",
                    },
                },
                "required": ["content"],
            },
            default_props={"variant": "body", "align": "left"},
            examples=[
                {"name": "Heading", "props": {"content": "Title", "variant": "h1"}},
                {"name": "Body text", "props": {"content": "Paragraph text"}},
            ],
        ),
        # Container Component
        ComponentDefinition(
            id="container",
            type=ComponentType.CONTAINER,
            name="Container",
            version="1.0.0",
            description="Layout container with flex or grid",
            category="layout",
            tags=["layout", "flex", "grid"],
            props_schema={
                "type": "object",
                "properties": {
                    "layout": {
                        "type": "string",
                        "enum": ["flex", "grid"],
                        "default": "flex",
                    },
                    "direction": {
                        "type": "string",
                        "enum": ["row", "column"],
                        "default": "row",
                    },
                    "gap": {
                        "type": "string",
                        "enum": ["none", "small", "medium", "large"],
                        "default": "medium",
                    },
                    "align": {
                        "type": "string",
                        "enum": ["start", "center", "end", "stretch"],
                        "default": "start",
                    },
                    "justify": {
                        "type": "string",
                        "enum": [
                            "start",
                            "center",
                            "end",
                            "between",
                            "around",
                            "evenly",
                        ],
                        "default": "start",
                    },
                },
            },
            default_props={
                "layout": "flex",
                "direction": "row",
                "gap": "medium",
                "align": "start",
                "justify": "start",
            },
            examples=[
                {
                    "name": "Flex row",
                    "props": {"layout": "flex", "direction": "row", "gap": "medium"},
                },
                {
                    "name": "Flex column",
                    "props": {"layout": "flex", "direction": "column", "gap": "small"},
                },
            ],
        ),
        # Form Component
        ComponentDefinition(
            id="form",
            type=ComponentType.FORM,
            name="Form",
            version="1.0.0",
            description="Form wrapper with validation",
            category="input",
            tags=["form", "validation"],
            props_schema={
                "type": "object",
                "properties": {
                    "onSubmit": {"type": "string", "description": "Submit handler"},
                    "validateOnChange": {"type": "boolean", "default": False},
                    "validateOnBlur": {"type": "boolean", "default": True},
                },
            },
            default_props={"validateOnChange": False, "validateOnBlur": True},
            examples=[{"name": "Basic form", "props": {"onSubmit": "handleSubmit"}}],
        ),
        # Select Component
        ComponentDefinition(
            id="select",
            type=ComponentType.SELECT,
            name="Select",
            version="1.0.0",
            description="Dropdown selection",
            category="input",
            tags=["form", "selection"],
            props_schema={
                "type": "object",
                "properties": {
                    "label": {"type": "string"},
                    "options": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "value": {"type": ["string", "number"]},
                                "label": {"type": "string"},
                            },
                            "required": ["value", "label"],
                        },
                    },
                    "defaultValue": {"type": ["string", "number"]},
                    "placeholder": {"type": "string"},
                    "disabled": {"type": "boolean", "default": False},
                    "required": {"type": "boolean", "default": False},
                },
                "required": ["options"],
            },
            default_props={"disabled": False, "required": False},
            examples=[
                {
                    "name": "Country select",
                    "props": {
                        "label": "Country",
                        "options": [
                            {"value": "us", "label": "United States"},
                            {"value": "uk", "label": "United Kingdom"},
                        ],
                    },
                },
            ],
        ),
        # Checkbox Component
        ComponentDefinition(
            id="checkbox",
            type=ComponentType.CHECKBOX,
            name="Checkbox",
            version="1.0.0",
            description="Boolean checkbox input",
            category="input",
            tags=["form", "boolean"],
            props_schema={
                "type": "object",
                "properties": {
                    "label": {"type": "string"},
                    "defaultChecked": {"type": "boolean", "default": False},
                    "disabled": {"type": "boolean", "default": False},
                    "required": {"type": "boolean", "default": False},
                },
            },
            default_props={
                "defaultChecked": False,
                "disabled": False,
                "required": False,
            },
            examples=[
                {"name": "Terms acceptance", "props": {"label": "I agree to terms"}},
            ],
        ),
    ]
