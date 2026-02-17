# Shared Thread Platform - API Documentation

## Overview

The Shared Thread Platform API provides endpoints for managing collaborative threads, messages, search, and AI agent interactions.

**Base URL:** `https://api.yourdomain.com/api/v1`

**Authentication:** Bearer token (JWT)
```
Authorization: Bearer <access_token>
```

---

## Table of Contents

1. [Authentication](#authentication)
2. [Threads](#threads)
3. [Messages](#messages)
4. [Search](#search)
5. [Agents](#agents)
6. [WebSocket](#websocket)
7. [Error Handling](#error-handling)

---

## Authentication

### Register User
```http
POST /auth/register
```

**Request Body:**
```json
{
  "email": "user@example.com",
  "password": "securepassword123",
  "display_name": "John Doe"
}
```

**Response:** `201 Created`
```json
{
  "id": "uuid",
  "email": "user@example.com",
  "display_name": "John Doe",
  "is_active": true,
  "created_at": "2026-02-17T10:00:00Z"
}
```

### Login
```http
POST /auth/token
```

**Request Body:** (form-data)
```
username=user@example.com
password=securepassword123
```

**Response:** `200 OK`
```json
{
  "access_token": "eyJ...",
  "refresh_token": "eyJ...",
  "token_type": "bearer",
  "expires_in": 1800
}
```

### Refresh Token
```http
POST /auth/refresh
```

**Request Body:**
```json
{
  "refresh_token": "eyJ..."
}
```

### Get Current User
```http
GET /auth/me
```

**Response:** `200 OK`
```json
{
  "id": "uuid",
  "email": "user@example.com",
  "display_name": "John Doe",
  "avatar_url": null,
  "is_active": true,
  "created_at": "2026-02-17T10:00:00Z"
}
```

---

## Threads

### List Threads
```http
GET /threads
```

**Query Parameters:**
| Parameter | Type | Description |
|-----------|------|-------------|
| `limit` | integer | Max results (default: 20, max: 100) |
| `offset` | integer | Pagination offset |
| `is_active` | boolean | Filter by active status |

**Response:** `200 OK`
```json
[
  {
    "id": "uuid",
    "title": "Project Discussion",
    "description": "Discuss project requirements",
    "created_by": "uuid",
    "is_active": true,
    "is_public": false,
    "created_at": "2026-02-17T10:00:00Z",
    "updated_at": "2026-02-17T10:00:00Z",
    "member_count": 5,
    "message_count": 42
  }
]
```

### Create Thread
```http
POST /threads
```

**Request Body:**
```json
{
  "title": "New Thread",
  "description": "Optional description",
  "is_public": false,
  "settings": {
    "allow_agent_invocation": true,
    "default_agent": "assistant"
  }
}
```

**Response:** `201 Created`

### Get Thread
```http
GET /threads/{thread_id}
```

**Response:** `200 OK`
```json
{
  "id": "uuid",
  "title": "Project Discussion",
  "description": "Discuss project requirements",
  "created_by": "uuid",
  "is_active": true,
  "is_public": false,
  "settings": {},
  "created_at": "2026-02-17T10:00:00Z",
  "updated_at": "2026-02-17T10:00:00Z",
  "members": [
    {
      "user_id": "uuid",
      "display_name": "John Doe",
      "role": "owner"
    }
  ]
}
```

### Update Thread
```http
PATCH /threads/{thread_id}
```

**Request Body:**
```json
{
  "title": "Updated Title",
  "description": "Updated description"
}
```

### Delete Thread
```http
DELETE /threads/{thread_id}
```

**Response:** `204 No Content`

### Thread Members

#### List Members
```http
GET /threads/{thread_id}/members
```

#### Add Member
```http
POST /threads/{thread_id}/members
```

**Request Body:**
```json
{
  "user_id": "uuid",
  "role": "member"
}
```

**Roles:** `owner`, `admin`, `member`, `viewer`

#### Update Member Role
```http
PATCH /threads/{thread_id}/members/{user_id}
```

**Request Body:**
```json
{
  "role": "admin"
}
```

#### Remove Member
```http
DELETE /threads/{thread_id}/members/{user_id}
```

---

## Messages

### List Messages
```http
GET /threads/{thread_id}/messages
```

**Query Parameters:**
| Parameter | Type | Description |
|-----------|------|-------------|
| `limit` | integer | Max results (default: 50) |
| `before` | uuid | Get messages before this ID |
| `after` | uuid | Get messages after this ID |

**Response:** `200 OK`
```json
[
  {
    "id": "uuid",
    "thread_id": "uuid",
    "sender_id": "uuid",
    "sender_type": "human",
    "sender_name": "John Doe",
    "content": "Hello everyone!",
    "message_type": "text",
    "parent_id": null,
    "is_edited": false,
    "created_at": "2026-02-17T10:00:00Z",
    "updated_at": "2026-02-17T10:00:00Z",
    "artifacts": []
  }
]
```

### Create Message
```http
POST /threads/{thread_id}/messages
```

**Request Body:**
```json
{
  "content": "Hello everyone!",
  "message_type": "text",
  "parent_id": null
}
```

**Message Types:** `text`, `code`, `image`, `file`, `system`

### Get Message
```http
GET /threads/{thread_id}/messages/{message_id}
```

### Update Message
```http
PATCH /threads/{thread_id}/messages/{message_id}
```

**Request Body:**
```json
{
  "content": "Updated message content"
}
```

### Delete Message
```http
DELETE /threads/{thread_id}/messages/{message_id}
```

---

## Search

### Search Messages
```http
GET /search
```

**Query Parameters:**
| Parameter | Type | Description |
|-----------|------|-------------|
| `q` | string | Search query (required) |
| `type` | string | Search type: `keyword`, `semantic`, `hybrid` |
| `thread_id` | uuid | Filter by thread |
| `limit` | integer | Max results (default: 20) |

**Response:** `200 OK`
```json
{
  "results": [
    {
      "message_id": "uuid",
      "thread_id": "uuid",
      "thread_title": "Project Discussion",
      "content": "...matching content...",
      "snippet": "...highlighted snippet...",
      "score": 0.95,
      "created_at": "2026-02-17T10:00:00Z"
    }
  ],
  "total": 42,
  "query": "search term"
}
```

---

## Agents

### List Available Agents
```http
GET /agents
```

**Response:** `200 OK`
```json
[
  {
    "name": "assistant",
    "display_name": "General Assistant",
    "description": "General purpose AI assistant",
    "capabilities": ["general_assistance", "summarization"]
  },
  {
    "name": "engineer",
    "display_name": "Software Engineer",
    "description": "Specialized in code generation and review",
    "capabilities": ["code_generation", "code_analysis"]
  },
  {
    "name": "analyzer",
    "display_name": "Code Analyzer",
    "description": "Analyzes code for issues and improvements",
    "capabilities": ["code_analysis"]
  },
  {
    "name": "researcher",
    "display_name": "Researcher",
    "description": "Research and information synthesis",
    "capabilities": ["research", "summarization"]
  }
]
```

### Get Agent Info
```http
GET /agents/{agent_name}
```

### Invoke Agent
```http
POST /threads/{thread_id}/agents/invoke
```

**Request Body:**
```json
{
  "message": "Write a Python function to sort a list",
  "agent": "engineer",
  "stream": false,
  "context": {
    "include_history": true,
    "max_history": 10
  }
}
```

**Response:** `200 OK`
```json
{
  "response": "Here's a Python function...",
  "agent": "engineer",
  "run_id": "uuid",
  "tokens_used": {
    "input": 150,
    "output": 200
  },
  "artifacts": [
    {
      "type": "code",
      "language": "python",
      "content": "def sort_list(items):\n    return sorted(items)"
    }
  ]
}
```

### Invoke Agent (Streaming)
```http
POST /threads/{thread_id}/agents/invoke
Content-Type: application/json
Accept: text/event-stream
```

**Request Body:**
```json
{
  "message": "Explain REST APIs",
  "stream": true
}
```

**Response:** Server-Sent Events
```
data: {"type": "start", "agent": "assistant"}

data: {"type": "chunk", "content": "REST "}

data: {"type": "chunk", "content": "APIs "}

data: {"type": "chunk", "content": "are..."}

data: {"type": "done", "tokens": {"input": 50, "output": 100}}
```

### List Agent Runs
```http
GET /threads/{thread_id}/agents/runs
```

**Response:** `200 OK`
```json
[
  {
    "id": "uuid",
    "thread_id": "uuid",
    "agent_type": "engineer",
    "status": "completed",
    "input_tokens": 150,
    "output_tokens": 200,
    "started_at": "2026-02-17T10:00:00Z",
    "completed_at": "2026-02-17T10:00:05Z"
  }
]
```

---

## WebSocket

### Connect to Thread
```
wss://api.yourdomain.com/ws/threads/{thread_id}?token={access_token}
```

### Events

**Client → Server:**
```json
{
  "type": "ping"
}

{
  "type": "typing",
  "is_typing": true
}

{
  "type": "read",
  "message_id": "uuid"
}
```

**Server → Client:**
```json
{
  "type": "pong"
}

{
  "type": "new_message",
  "message": {
    "id": "uuid",
    "content": "Hello!",
    "sender_id": "uuid",
    "sender_name": "John"
  }
}

{
  "type": "message_updated",
  "message_id": "uuid",
  "content": "Updated content"
}

{
  "type": "message_deleted",
  "message_id": "uuid"
}

{
  "type": "member_joined",
  "user_id": "uuid",
  "display_name": "Jane"
}

{
  "type": "member_left",
  "user_id": "uuid"
}

{
  "type": "user_typing",
  "user_id": "uuid",
  "is_typing": true
}

{
  "type": "agent_started",
  "agent": "engineer",
  "run_id": "uuid"
}

{
  "type": "agent_chunk",
  "run_id": "uuid",
  "content": "..."
}

{
  "type": "agent_completed",
  "run_id": "uuid",
  "message_id": "uuid"
}
```

---

## Error Handling

### Error Response Format
```json
{
  "detail": "Error message",
  "code": "ERROR_CODE",
  "field": "field_name"
}
```

### HTTP Status Codes

| Code | Description |
|------|-------------|
| `200` | Success |
| `201` | Created |
| `204` | No Content |
| `400` | Bad Request |
| `401` | Unauthorized |
| `403` | Forbidden |
| `404` | Not Found |
| `422` | Validation Error |
| `429` | Rate Limited |
| `500` | Internal Error |

### Common Error Codes

| Code | Description |
|------|-------------|
| `UNAUTHORIZED` | Missing or invalid token |
| `FORBIDDEN` | Insufficient permissions |
| `NOT_FOUND` | Resource not found |
| `VALIDATION_ERROR` | Invalid request data |
| `RATE_LIMITED` | Too many requests |
| `AGENT_ERROR` | Agent execution failed |

### Rate Limiting

Rate limits are returned in response headers:
```
X-RateLimit-Limit: 60
X-RateLimit-Remaining: 45
X-RateLimit-Reset: 1708167600
```

When rate limited (`429` response):
```
Retry-After: 30
```

---

## SDK Examples

### Python
```python
import httpx

client = httpx.Client(
    base_url="https://api.yourdomain.com/api/v1",
    headers={"Authorization": f"Bearer {token}"}
)

# Create thread
response = client.post("/threads", json={
    "title": "New Thread"
})
thread = response.json()

# Send message
response = client.post(
    f"/threads/{thread['id']}/messages",
    json={"content": "Hello!"}
)

# Invoke agent
response = client.post(
    f"/threads/{thread['id']}/agents/invoke",
    json={"message": "Help me with Python"}
)
```

### JavaScript
```javascript
const api = axios.create({
  baseURL: 'https://api.yourdomain.com/api/v1',
  headers: { Authorization: `Bearer ${token}` }
});

// Create thread
const { data: thread } = await api.post('/threads', {
  title: 'New Thread'
});

// Send message
await api.post(`/threads/${thread.id}/messages`, {
  content: 'Hello!'
});

// Invoke agent with streaming
const response = await fetch(
  `${baseUrl}/threads/${thread.id}/agents/invoke`,
  {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'Authorization': `Bearer ${token}`,
      'Accept': 'text/event-stream'
    },
    body: JSON.stringify({
      message: 'Help me',
      stream: true
    })
  }
);

const reader = response.body.getReader();
// Process stream...
```

---

## OpenAPI Specification

The full OpenAPI specification is available at:
- **Swagger UI:** `https://api.yourdomain.com/docs`
- **ReDoc:** `https://api.yourdomain.com/redoc`
- **JSON:** `https://api.yourdomain.com/openapi.json`
