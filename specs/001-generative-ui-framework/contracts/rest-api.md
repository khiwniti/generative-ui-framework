# REST API Contract

**Feature**: 001-generative-ui-framework
**Version**: 1.0.0
**Base URL**: `http://localhost:8000/api/v1` (dev) or `https://api.example.com/api/v1` (prod)

## Overview

The REST API provides HTTP endpoints for initialization, configuration, and querying. Real-time operations use WebSocket (see `websocket-api.md`).

---

## Authentication

Optional JWT-based authentication for production deployments.

**Header**:
```
Authorization: Bearer <jwt_token>
```

---

## Endpoints

### 1. Component Registry

#### GET /registry/components
**Purpose**: List all available component types

**Request**:
```http
GET /api/v1/registry/components?category=input&tags=form HTTP/1.1
Host: localhost:8000
```

**Query Parameters**:
- `category` (optional): Filter by category
- `tags` (optional): Comma-separated tags to filter by
- `deprecated` (optional): Include deprecated components (default: false)

**Response** (200 OK):
```json
{
  "components": [
    {
      "type": "button",
      "displayName": "Button",
      "description": "Interactive button component",
      "category": "input",
      "tags": ["form", "action"],
      "version": "1.0.0",
      "schema": {
        "type": "object",
        "properties": {
          "label": { "type": "string" },
          "variant": { "enum": ["primary", "secondary"] }
        },
        "required": ["label"]
      },
      "examples": [
        {
          "type": "button",
          "props": { "label": "Click me", "variant": "primary" }
        }
      ],
      "deprecated": false
    }
  ],
  "total": 1
}
```

---

#### GET /registry/components/{type}
**Purpose**: Get details for a specific component type

**Request**:
```http
GET /api/v1/registry/components/button HTTP/1.1
Host: localhost:8000
```

**Response** (200 OK):
```json
{
  "type": "button",
  "displayName": "Button",
  "description": "Interactive button component",
  "category": "input",
  "tags": ["form", "action"],
  "version": "1.0.0",
  "schema": { /* JSON Schema */ },
  "examples": [ /* Example instances */ ]
}
```

**Response** (404 Not Found):
```json
{
  "error": {
    "code": "COMPONENT_NOT_FOUND",
    "message": "Component type 'nonexistent' not found",
    "suggestions": ["Available types: button, input, text, card"]
  }
}
```

---

#### POST /registry/components
**Purpose**: Register a custom component type

**Request**:
```http
POST /api/v1/registry/components HTTP/1.1
Host: localhost:8000
Content-Type: application/json

{
  "type": "custom-widget",
  "displayName": "Custom Widget",
  "description": "A custom component",
  "category": "custom",
  "tags": ["widget"],
  "version": "1.0.0",
  "schema": {
    "type": "object",
    "properties": {
      "title": { "type": "string" }
    },
    "required": ["title"]
  }
}
```

**Response** (201 Created):
```json
{
  "type": "custom-widget",
  "displayName": "Custom Widget",
  "registered": true
}
```

**Response** (400 Bad Request):
```json
{
  "error": {
    "code": "INVALID_SCHEMA",
    "message": "Component schema validation failed",
    "details": ["schema.properties is required"]
  }
}
```

---

### 2. Sessions

#### POST /sessions
**Purpose**: Create a new session (alternative to WebSocket)

**Request**:
```http
POST /api/v1/sessions HTTP/1.1
Host: localhost:8000
Content-Type: application/json

{
  "userId": "user-123"
}
```

**Response** (201 Created):
```json
{
  "sessionId": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
  "createdAt": 1706868000000,
  "expiresAt": 1706871600000,
  "wsUrl": "ws://localhost:8000/ws/a1b2c3d4-e5f6-7890-abcd-ef1234567890"
}
```

---

#### GET /sessions/{sessionId}
**Purpose**: Get session details

**Request**:
```http
GET /api/v1/sessions/a1b2c3d4-e5f6-7890-abcd-ef1234567890 HTTP/1.1
Host: localhost:8000
```

**Response** (200 OK):
```json
{
  "sessionId": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
  "userId": "user-123",
  "createdAt": 1706868000000,
  "lastActivity": 1706868500000,
  "activeAgents": ["agent-1", "agent-2"],
  "currentRoute": "/dashboard"
}
```

**Response** (404 Not Found):
```json
{
  "error": {
    "code": "SESSION_NOT_FOUND",
    "message": "Session not found or expired"
  }
}
```

---

#### DELETE /sessions/{sessionId}
**Purpose**: End a session

**Request**:
```http
DELETE /api/v1/sessions/a1b2c3d4-e5f6-7890-abcd-ef1234567890 HTTP/1.1
Host: localhost:8000
```

**Response** (204 No Content)

---

### 3. Routes

#### GET /routes
**Purpose**: List all registered routes

**Request**:
```http
GET /api/v1/routes HTTP/1.1
Host: localhost:8000
```

**Response** (200 OK):
```json
{
  "routes": [
    {
      "path": "/",
      "component": "home-page",
      "params": {}
    },
    {
      "path": "/dashboard",
      "component": "dashboard-page",
      "params": {}
    }
  ]
}
```

---

#### POST /routes
**Purpose**: Register a new route

**Request**:
```http
POST /api/v1/routes HTTP/1.1
Host: localhost:8000
Content-Type: application/json

{
  "path": "/settings",
  "component": "settings-page",
  "params": {}
}
```

**Response** (201 Created):
```json
{
  "path": "/settings",
  "component": "settings-page",
  "registered": true
}
```

---

### 4. Health & Status

#### GET /health
**Purpose**: Health check endpoint

**Request**:
```http
GET /api/v1/health HTTP/1.1
Host: localhost:8000
```

**Response** (200 OK):
```json
{
  "status": "healthy",
  "version": "1.0.0",
  "timestamp": 1706868000000,
  "services": {
    "websocket": "up",
    "redis": "up",
    "adapters": {
      "langchain": "up",
      "crewai": "up",
      "autogen": "up"
    }
  }
}
```

---

## Error Responses

All errors follow this format:

```json
{
  "error": {
    "code": "ERROR_CODE",
    "message": "Human-readable error description",
    "details": {}, // Optional additional context
    "suggestions": [] // Optional actionable recommendations
  }
}
```

**HTTP Status Codes**:
- `200 OK`: Success
- `201 Created`: Resource created
- `204 No Content`: Success with no response body
- `400 Bad Request`: Invalid input
- `401 Unauthorized`: Authentication required
- `403 Forbidden`: Permission denied
- `404 Not Found`: Resource not found
- `429 Too Many Requests`: Rate limit exceeded
- `500 Internal Server Error`: Server error

---

## Rate Limiting

**Limits**:
- Component registry: 100 requests/minute
- Sessions: 10 creates/minute
- Routes: 20 requests/minute

**Headers** (on rate limit):
```http
HTTP/1.1 429 Too Many Requests
X-RateLimit-Limit: 100
X-RateLimit-Remaining: 0
X-RateLimit-Reset: 1706868060
Retry-After: 30
```

---

## CORS

**Allowed Origins**: Configurable via environment variable
**Allowed Methods**: GET, POST, PUT, DELETE, OPTIONS
**Allowed Headers**: Content-Type, Authorization

---

## OpenAPI Specification

Full OpenAPI 3.0 spec available at:
```http
GET /api/v1/openapi.json
```

---

## Changelog

- **1.0.0** (2026-02-05): Initial REST API contract
