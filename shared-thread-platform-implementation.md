# Shared Project Thread Platform – Implementation Guide  
**Enterprise Multi-User Collaboration System with Permanent Memory**

---

## 1. Executive Summary

### 1.1 What We're Building

We are building an internal platform where each **project has a shared thread** that all relevant employees can access, read, and contribute to.  
This thread:

- Holds all conversations, decisions, and AI outputs for the project.
- Is **persistent by default** — memory is kept forever until explicitly deleted.
- Allows **AI agents** (Analyzer, Engineer, etc.) to participate as first-class "users" posting into the same thread.

The goal is to replace scattered Slack chats, ad-hoc docs, and ephemeral AI chats with a **single, permanent, searchable collaboration surface per project**.

### 1.2 Core Requirements

1. **Shared threads per project**
   - Any authorized employee can open the project thread and see full history.
   - Multi-user real-time collaboration (messages, typing, presence).

2. **Permanent memory**
   - All messages and artifacts stored in PostgreSQL; no auto-expiry.
   - Soft delete for safety; hard delete only by admin/compliance.

3. **AI agents as participants**
   - Analyzer/Engineer agents can be invoked from a thread.
   - Agents read relevant context from the thread and post results back.

4. **Searchable history**
   - Keyword + semantic search using pgvector embeddings.

5. **Access control**
   - Role-based (owner/admin/member/viewer) at thread level.
   - Optional message-level privacy (private/restricted/shared), inspired by multi-user collaborative memory research.

---

## 2. Architecture Overview

### 2.1 High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                         WEB CLIENT (Next.js)                    │
│                 Thread view, composer, search, agents           │
└──────────────────────────────┬──────────────────────────────────┘
                               │ HTTPS + WebSocket
                               │
┌──────────────────────────────▼──────────────────────────────────┐
│                          FASTAPI BACKEND                        │
│  - REST API (threads, messages, search, agents)                 │
│  - WebSocket server (real-time updates)                         │
│  - Auth & access control                                        │
│  - Agent orchestrator                                           │
└───────────────┬──────────────────────┬──────────────────────────┘
                │                      │
        ┌───────▼─────────┐    ┌───────▼─────────┐
        │   PostgreSQL    │    │      Redis      │
        │  (with pgvector)│    │  (cache + pubsub│
        │ - threads       │    │  + presence)    │
        │ - messages      │    └─────────────────┘
        │ - agent_runs    │
        │ - artifacts     │
        └─────────────────┘
```

**Key Components:**
- **FastAPI + WebSockets**: Real-time chat/collaboration pattern
- **PostgreSQL + pgvector**: Semantic + keyword search directly in the main DB
- **Redis**: Connection management, pub/sub for horizontal WebSocket scaling, presence/typing

---

## 3. Data Model Design

We use PostgreSQL 15+ with pgvector extension for embeddings and semantic search.

### 3.1 threads table

```sql
CREATE TABLE threads (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(255) NOT NULL,
    description TEXT,
    visibility VARCHAR(20) DEFAULT 'internal',
    status VARCHAR(20) DEFAULT 'active',
    created_by VARCHAR(255) NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    deleted_at TIMESTAMPTZ,
    metadata JSONB DEFAULT '{}'::jsonb,
    search_vector tsvector GENERATED ALWAYS AS (
        to_tsvector('english', name || ' ' || COALESCE(description, ''))
    ) STORED
);

CREATE INDEX idx_threads_search ON threads USING GIN (search_vector);
```

### 3.2 thread_members table

```sql
CREATE TABLE thread_members (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    thread_id UUID NOT NULL REFERENCES threads(id) ON DELETE CASCADE,
    user_email VARCHAR(255) NOT NULL,
    role VARCHAR(20) NOT NULL,
    added_by VARCHAR(255),
    added_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE (thread_id, user_email)
);
```

### 3.3 messages table

```sql
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE messages (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    thread_id UUID NOT NULL REFERENCES threads(id) ON DELETE CASCADE,
    author_type VARCHAR(20) NOT NULL,
    author_id VARCHAR(255) NOT NULL,
    content TEXT NOT NULL,
    content_type VARCHAR(20) DEFAULT 'markdown',
    parent_message_id UUID REFERENCES messages(id),
    privacy VARCHAR(20) DEFAULT 'shared',
    visible_to VARCHAR(255)[],
    created_at TIMESTAMPTZ DEFAULT NOW(),
    edited_at TIMESTAMPTZ,
    deleted_at TIMESTAMPTZ,
    metadata JSONB DEFAULT '{}'::jsonb,
    embedding VECTOR(1536)
);

CREATE INDEX idx_messages_thread ON messages (thread_id, created_at DESC);
CREATE INDEX idx_messages_embedding 
    ON messages USING ivfflat (embedding vector_cosine_ops) 
    WITH (lists = 100);
```

### 3.4 agent_runs table

```sql
CREATE TABLE agent_runs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    thread_id UUID NOT NULL REFERENCES threads(id) ON DELETE CASCADE,
    agent_name VARCHAR(100) NOT NULL,
    trigger_type VARCHAR(50) NOT NULL,
    triggered_by VARCHAR(255),
    input_snapshot JSONB NOT NULL,
    output_summary JSONB,
    output_message_ids UUID[],
    status VARCHAR(20) NOT NULL,
    error_message TEXT,
    started_at TIMESTAMPTZ DEFAULT NOW(),
    completed_at TIMESTAMPTZ,
    tokens_used INTEGER,
    cost_estimate NUMERIC(10,4),
    metadata JSONB DEFAULT '{}'::jsonb
);
```

---

## 4. Access Control

### 4.1 Role-Based Permissions

| Role | Permissions |
|------|-------------|
| owner | Full control including deletion |
| admin | Manage members, edit settings |
| member | Read/write messages, run agents |
| viewer | Read-only access |

### 4.2 Permission Check Implementation

```python
from enum import Enum
from fastapi import HTTPException

class ThreadRole(str, Enum):
    OWNER = "owner"
    ADMIN = "admin"
    MEMBER = "member"
    VIEWER = "viewer"

async def check_thread_permission(
    thread_id: str,
    user_email: str,
    required: str
):
    membership = await db.fetchrow(
        "SELECT role FROM thread_members WHERE thread_id=$1 AND user_email=$2",
        thread_id, user_email
    )

    if not membership:
        thread = await db.fetchrow(
            "SELECT visibility FROM threads WHERE id=$1",
            thread_id
        )
        if thread["visibility"] == "internal" and required == "read":
            return
        raise HTTPException(403, "Forbidden")

    role = ThreadRole(membership["role"])

    matrix = {
        ThreadRole.VIEWER: ["read"],
        ThreadRole.MEMBER: ["read", "write", "run_agent"],
        ThreadRole.ADMIN: ["read", "write", "run_agent", "manage"],
        ThreadRole.OWNER: ["read", "write", "run_agent", "manage", "delete"]
    }

    if required not in matrix[role]:
        raise HTTPException(403, "Insufficient permissions")
```

---

## 5. Search & Memory

### 5.1 Semantic Search Function

```sql
CREATE OR REPLACE FUNCTION search_thread_messages(
    p_thread_id UUID,
    p_query_embedding VECTOR(1536),
    p_limit INT DEFAULT 10
)
RETURNS TABLE (
    message_id UUID,
    content TEXT,
    author_id VARCHAR,
    created_at TIMESTAMPTZ,
    similarity FLOAT
) AS $$
BEGIN
    RETURN QUERY
    SELECT
        m.id,
        m.content,
        m.author_id,
        m.created_at,
        1 - (m.embedding <=> p_query_embedding) AS similarity
    FROM messages m
    WHERE m.thread_id = p_thread_id
      AND m.deleted_at IS NULL
      AND m.embedding IS NOT NULL
    ORDER BY m.embedding <=> p_query_embedding
    LIMIT p_limit;
END;
$$ LANGUAGE plpgsql;
```

---

## 6. API Design

### 6.1 Thread Endpoints

| Endpoint | Method | Purpose |
|----------|--------|---------|
| /threads | POST | Create thread |
| /threads | GET | List accessible threads |
| /threads/{id} | GET | Get thread details |
| /threads/{id}/messages | GET | List messages |
| /threads/{id}/messages | POST | Post message |
| /threads/{id}/search | GET | Search messages |
| /threads/{id}/agents/run | POST | Run AI agent |

### 6.2 Example: Create Thread

```http
POST /api/v1/threads
Authorization: Bearer <jwt>

{
  "name": "Maryland Tax Service Implementation",
  "description": "Discussion for MD tax microservice",
  "visibility": "internal",
  "metadata": {
    "project_id": "PROJ-2026-001",
    "tags": ["tax", "fastapi"]
  }
}
```

---

## 7. WebSocket Layer

### 7.1 Connection Manager

```python
class ConnectionManager:
    def __init__(self):
        self.thread_connections = {}
        self.user_connections = {}

    async def connect(self, ws, user_email, thread_id):
        await ws.accept()
        self.thread_connections.setdefault(thread_id, set()).add(ws)

    async def broadcast_to_thread(self, thread_id, payload):
        if thread_id not in self.thread_connections:
            return
        for ws in self.thread_connections[thread_id]:
            try:
                await ws.send_json(payload)
            except:
                self.disconnect(ws)
```

### 7.2 Event Types

```javascript
// New message
{"type": "message.new", "thread_id": "...", "message": {...}}

// Agent status
{"type": "agent.running", "agent_run_id": "...", "progress": 45}

// Typing indicator
{"type": "typing.start", "user_email": "user@example.com"}
```

---

## 8. AI Agent Orchestration

### 8.1 Context Retrieval

```python
async def gather_thread_context(thread_id, query, max_messages=50):
    # Get recent messages
    recent = await db.fetch(
        "SELECT * FROM messages WHERE thread_id=$1 ORDER BY created_at DESC LIMIT 10",
        thread_id
    )

    # Semantic search
    embedding = await get_embedding(query)
    semantic = await db.fetch(
        "SELECT * FROM search_thread_messages($1, $2, 30)",
        thread_id, embedding
    )

    # Merge and deduplicate
    seen = set()
    combined = []
    for msg_list in [recent, semantic]:
        for msg in msg_list:
            if msg["id"] not in seen:
                seen.add(msg["id"])
                combined.append(msg)

    return combined[:max_messages]
```

### 8.2 Agent Execution

```python
class AgentOrchestrator:
    async def run_agent_in_thread(self, thread_id, agent_name, input_data):
        # Create run record
        run_id = await self.create_agent_run(thread_id, agent_name, input_data)

        # Gather context
        context = await gather_thread_context(thread_id, input_data.get("task", ""))

        # Execute in background
        asyncio.create_task(
            self.execute_agent(run_id, thread_id, agent_name, input_data, context)
        )

        return run_id
```

---

## 9. Implementation Roadmap

### Phase 1: Core (Weeks 1-3)
- FastAPI setup + Docker Compose
- Database schema and migrations
- Thread and message CRUD APIs
- Basic WebSocket support
- JWT authentication

### Phase 2: Search (Weeks 4-5)
- Install pgvector
- Generate embeddings for messages
- Implement semantic search API
- Build hybrid search

### Phase 3: Agents (Weeks 6-8)
- Agent orchestrator service
- Analyzer agent integration
- Engineer agent integration
- Agent run tracking

### Phase 4: Security (Weeks 9-10)
- Role-based permissions
- Message privacy
- Rate limiting
- Security audit

### Phase 5: Production (Weeks 11-12)
- Redis pub/sub for scaling
- Monitoring setup
- Load testing
- Deployment

---

## 10. Technology Stack

### Backend
- FastAPI 0.109+
- PostgreSQL 15+ with pgvector
- Redis 7+
- SQLAlchemy 2.0+
- OpenAI/Anthropic for LLM

### Frontend
- Next.js 14+
- React with TypeScript
- shadcn/ui components
- react-use-websocket

### Infrastructure
- Railway or AWS ECS
- Managed PostgreSQL + Redis
- S3 for file storage
- GitHub Actions CI/CD

---

## 11. Cost Estimate

### Monthly Operational (50 users)

| Component | Cost |
|-----------|------|
| App Server | ₹6,000 |
| PostgreSQL | ₹10,000 |
| Redis | ₹4,000 |
| S3 Storage | ₹2,000 |
| LLM API | ₹13,000 |
| **Total** | **₹37,000** |

**Per user:** ₹740/month

---

## 12. Security Best Practices

1. **Authentication**: JWT tokens with short expiry
2. **Input Sanitization**: Bleach for HTML/markdown
3. **SQL Injection**: Always use parameterized queries
4. **Rate Limiting**: Prevent spam and abuse
5. **Audit Logging**: Track all sensitive operations

---

## 13. Success Criteria

### MVP (Week 12)
- 10+ active threads
- 500+ messages posted
- 20+ successful agent runs
- Search relevance >80%

### 6 Months
- 50+ active threads
- 200+ active users
- 80% of projects use threads
- 30% reduction in "where did we discuss X"

---

## 14. Next Steps

1. Set up development environment
2. Create database schema
3. Implement basic thread/message APIs
4. Add WebSocket support
5. Integrate first AI agent

---

**Document Information**

- Version: 1.0
- Date: February 16, 2026
- Author: Lakshya, Serigor Products
- Status: Implementation Ready

---

**End of Document**
