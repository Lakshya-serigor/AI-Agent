# Shared Thread Platform - Architecture Overview
**Complete System Design & Agent Architecture**  
**Version:** 1.0  
**Date:** February 16, 2026  
**Author:** Serigor Products Engineering

---

## 📋 Table of Contents

1. [System Overview](#1-system-overview)
2. [How It Works - User Flow](#2-how-it-works---user-flow)
3. [Data Architecture](#3-data-architecture)
4. [Agent System Design](#4-agent-system-design)
5. [Codebase Integration](#5-codebase-integration)
6. [Memory & Context System](#6-memory--context-system)
7. [Security & Access Control](#7-security--access-control)
8. [Deployment Architecture](#8-deployment-architecture)

---

## 1. System Overview

### 1.1 What Is This Platform?

The Shared Thread Platform is an **AI-powered collaboration system** where:

- Every **project gets a dedicated thread** (like a persistent chat room)
- All team members can **read and contribute** to the thread
- **AI Agents** (Analyzer, Engineer, etc.) participate as first-class members
- All conversations, decisions, and outputs are **permanently stored and searchable**

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                          SHARED THREAD PLATFORM                              │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│   ┌──────────┐    ┌──────────┐    ┌──────────┐    ┌──────────┐             │
│   │  User A  │    │  User B  │    │  User C  │    │ AI Agent │             │
│   └────┬─────┘    └────┬─────┘    └────┬─────┘    └────┬─────┘             │
│        │               │               │               │                    │
│        └───────────────┴───────────────┴───────────────┘                    │
│                                │                                            │
│                    ┌───────────▼───────────┐                               │
│                    │    PROJECT THREAD     │                               │
│                    │  ┌─────────────────┐  │                               │
│                    │  │ Message History │  │                               │
│                    │  │ Agent Outputs   │  │                               │
│                    │  │ Code Artifacts  │  │                               │
│                    │  │ Decisions Log   │  │                               │
│                    │  └─────────────────┘  │                               │
│                    └───────────────────────┘                               │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

### 1.2 Core Value Proposition

| Problem | Solution |
|---------|----------|
| Scattered conversations (Slack, Email, Docs) | Single thread per project |
| Lost context from AI chats | Permanent memory with search |
| "Where did we discuss X?" | Full-text + semantic search |
| New team members lack context | Complete history available |
| AI needs to be re-explained | Agents read thread context automatically |

---

## 2. How It Works - User Flow

### 2.1 Daily Workflow

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                           TYPICAL USER JOURNEY                               │
└─────────────────────────────────────────────────────────────────────────────┘

    ┌──────────────┐
    │  1. LOGIN    │ ──► Authenticate via SSO/JWT
    └──────┬───────┘
           │
           ▼
    ┌──────────────┐
    │ 2. DASHBOARD │ ──► See all accessible project threads
    └──────┬───────┘
           │
           ▼
    ┌──────────────┐
    │ 3. OPEN      │ ──► Enter a specific project thread
    │    THREAD    │     See full conversation history
    └──────┬───────┘
           │
           ├──────────────────────────────────────┐
           │                                      │
           ▼                                      ▼
    ┌──────────────┐                      ┌──────────────┐
    │ 4a. POST     │                      │ 4b. INVOKE   │
    │    MESSAGE   │                      │    AI AGENT  │
    │              │                      │              │
    │ "Here's the  │                      │ @analyzer    │
    │  new spec"   │                      │ review this  │
    └──────┬───────┘                      └──────┬───────┘
           │                                      │
           │                                      ▼
           │                              ┌──────────────┐
           │                              │ 5. AGENT     │
           │                              │    EXECUTES  │
           │                              │              │
           │                              │ Reads context│
           │                              │ Analyzes     │
           │                              │ Posts result │
           │                              └──────┬───────┘
           │                                      │
           └──────────────────┬───────────────────┘
                              │
                              ▼
                       ┌──────────────┐
                       │ 6. THREAD    │
                       │    UPDATED   │ ──► Real-time sync to all members
                       └──────────────┘
```

### 2.2 Interaction Examples

**Example 1: Team Discussion**
```
[Thread: Maryland Tax Service]

👤 Lakshya (10:00 AM):
   "We need to implement the MD tax calculation. 
    Here are the requirements: ..."

👤 Priya (10:15 AM):
   "Should we use the existing tax engine or build new?"

🤖 @analyzer (10:16 AM):
   "Based on the requirements, I recommend extending the 
    existing engine. Here's my analysis: ..."

👤 Lakshya (10:30 AM):
   "@engineer generate the implementation plan"

🤖 @engineer (10:31 AM):
   "Here's the implementation plan with code structure:
    [Artifact: md-tax-implementation-plan.md]"
```

**Example 2: Onboarding New Developer**
```
[New developer joins thread]

👤 New Dev:
   "Can someone explain the architecture?"

🔍 [Searches thread history]

📄 Results show:
   - Initial architecture discussion (Jan 15)
   - Design decision rationale (Jan 20)
   - Code review feedback (Feb 1)
   - Agent-generated documentation (Feb 10)
```

---

## 3. Data Architecture

### 3.1 Complete Data Model

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                           DATA ARCHITECTURE                                  │
└─────────────────────────────────────────────────────────────────────────────┘

┌─────────────────┐       ┌─────────────────┐       ┌─────────────────┐
│     USERS       │       │    THREADS      │       │   MESSAGES      │
├─────────────────┤       ├─────────────────┤       ├─────────────────┤
│ id (UUID)       │       │ id (UUID)       │       │ id (UUID)       │
│ email           │──┐    │ name            │◄──┬───│ thread_id (FK)  │
│ name            │  │    │ description     │   │   │ author_type     │
│ avatar_url      │  │    │ visibility      │   │   │ author_id       │
│ last_seen_at    │  │    │ status          │   │   │ content         │
│ metadata        │  │    │ created_by      │   │   │ content_type    │
└─────────────────┘  │    │ search_vector   │   │   │ parent_msg_id   │
                     │    │ metadata        │   │   │ embedding[1536] │◄─── Vector for
                     │    └─────────────────┘   │   │ privacy         │     semantic search
                     │             │            │   │ metadata        │
                     │             │            │   └─────────────────┘
                     │             ▼            │            │
                     │    ┌─────────────────┐   │            │
                     └───►│ THREAD_MEMBERS  │   │            ▼
                          ├─────────────────┤   │   ┌─────────────────┐
                          │ thread_id (FK)  │───┘   │   ARTIFACTS     │
                          │ user_email      │       ├─────────────────┤
                          │ role            │       │ thread_id (FK)  │
                          │ added_by        │       │ message_id (FK) │
                          └─────────────────┘       │ name            │
                                                    │ artifact_type   │
┌─────────────────┐                                │ content/path    │
│   AGENT_RUNS    │                                │ mime_type       │
├─────────────────┤                                └─────────────────┘
│ id (UUID)       │
│ thread_id (FK)  │───────────────────────────────────────┐
│ agent_name      │                                       │
│ trigger_type    │      ┌─────────────────┐              │
│ triggered_by    │      │  CODEBASE_INDEX │              │
│ input_snapshot  │      ├─────────────────┤              │
│ output_summary  │      │ id (UUID)       │◄─────────────┘
│ output_msg_ids  │      │ repo_name       │     Agents can reference
│ status          │      │ file_path       │     indexed codebase
│ tokens_used     │      │ content_hash    │
│ cost_estimate   │      │ embedding[1536] │
└─────────────────┘      │ last_indexed    │
                         │ metadata        │
                         └─────────────────┘
```

### 3.2 Data Storage Strategy

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                          STORAGE LAYERS                                      │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│   ┌─────────────────────────────────────────────────────────────┐           │
│   │                    PostgreSQL (Primary)                      │           │
│   │  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────┐  │           │
│   │  │ Threads     │  │ Messages    │  │ pgvector Embeddings │  │           │
│   │  │ Members     │  │ Artifacts   │  │ (Semantic Search)   │  │           │
│   │  │ Users       │  │ Agent Runs  │  │                     │  │           │
│   │  └─────────────┘  └─────────────┘  └─────────────────────┘  │           │
│   └─────────────────────────────────────────────────────────────┘           │
│                                    │                                         │
│                                    ▼                                         │
│   ┌─────────────────────────────────────────────────────────────┐           │
│   │                      Redis (Cache Layer)                     │           │
│   │  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────┐  │           │
│   │  │ Session     │  │ Real-time   │  │ Rate Limiting       │  │           │
│   │  │ Cache       │  │ Pub/Sub     │  │ Counters            │  │           │
│   │  │             │  │ (WebSocket) │  │                     │  │           │
│   │  └─────────────┘  └─────────────┘  └─────────────────────┘  │           │
│   └─────────────────────────────────────────────────────────────┘           │
│                                    │                                         │
│                                    ▼                                         │
│   ┌─────────────────────────────────────────────────────────────┐           │
│   │                     S3/Object Storage                        │           │
│   │  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────┐  │           │
│   │  │ File        │  │ Large       │  │ Codebase            │  │           │
│   │  │ Attachments │  │ Artifacts   │  │ Snapshots           │  │           │
│   │  └─────────────┘  └─────────────┘  └─────────────────────┘  │           │
│   └─────────────────────────────────────────────────────────────┘           │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

### 3.3 User Data Storage

```python
# What we store for each user:

USER_DATA = {
    # Identity
    "email": "lakshya@serigor.com",
    "name": "Lakshya Singh",
    "avatar_url": "https://...",
    
    # Activity Tracking
    "last_seen_at": "2026-02-16T10:30:00Z",
    "total_messages": 1250,
    "threads_participated": 45,
    
    # Preferences (stored in metadata)
    "metadata": {
        "notification_preferences": {
            "email_digest": "daily",
            "mentions": True,
            "agent_completions": True
        },
        "ui_preferences": {
            "theme": "dark",
            "compact_view": False
        },
        "default_agent_settings": {
            "preferred_model": "gpt-4",
            "verbose_output": True
        }
    }
}
```

---

## 4. Agent System Design

### 4.1 Agent Architecture Overview

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                          AGENT ARCHITECTURE                                  │
└─────────────────────────────────────────────────────────────────────────────┘

                         ┌─────────────────────┐
                         │   USER INVOKES      │
                         │   @analyzer or      │
                         │   @engineer         │
                         └──────────┬──────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                         AGENT ORCHESTRATOR                                   │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│   1. PARSE REQUEST                                                          │
│      ├── Extract agent name                                                 │
│      ├── Extract task/query                                                 │
│      └── Validate permissions                                               │
│                                                                              │
│   2. GATHER CONTEXT                                                         │
│      ├── Recent messages (last 10-20)                                       │
│      ├── Semantic search (relevant past messages)                           │
│      ├── Thread metadata                                                    │
│      ├── Codebase context (if needed)                                       │
│      └── User preferences                                                   │
│                                                                              │
│   3. BUILD PROMPT                                                           │
│      ├── System instructions (agent personality)                            │
│      ├── Context window                                                     │
│      └── User's specific request                                            │
│                                                                              │
│   4. EXECUTE                                                                │
│      ├── Call LLM (OpenAI/Anthropic)                                        │
│      ├── Stream response to thread                                          │
│      └── Handle tool calls if needed                                        │
│                                                                              │
│   5. POST-PROCESS                                                           │
│      ├── Save agent run record                                              │
│      ├── Generate embeddings for output                                     │
│      ├── Extract and save artifacts                                         │
│      └── Update thread timestamp                                            │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

### 4.2 Available Agents

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                           AGENT CATALOG                                      │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│   ┌───────────────────────────────────────────────────────────────────┐     │
│   │ 🔍 ANALYZER AGENT                                                  │     │
│   ├───────────────────────────────────────────────────────────────────┤     │
│   │ Purpose: Analyze requirements, code, architecture, and provide    │     │
│   │          insights and recommendations                             │     │
│   │                                                                   │     │
│   │ Capabilities:                                                     │     │
│   │   • Review and analyze documents/specs                            │     │
│   │   • Code review and quality analysis                              │     │
│   │   • Architecture evaluation                                       │     │
│   │   • Risk assessment                                               │     │
│   │   • Best practice recommendations                                 │     │
│   │                                                                   │     │
│   │ Trigger: @analyzer <task>                                         │     │
│   │ Example: "@analyzer review the API design for security issues"    │     │
│   └───────────────────────────────────────────────────────────────────┘     │
│                                                                              │
│   ┌───────────────────────────────────────────────────────────────────┐     │
│   │ 🛠️ ENGINEER AGENT                                                  │     │
│   ├───────────────────────────────────────────────────────────────────┤     │
│   │ Purpose: Generate code, implementation plans, and technical       │     │
│   │          solutions based on requirements                          │     │
│   │                                                                   │     │
│   │ Capabilities:                                                     │     │
│   │   • Generate code from specifications                             │     │
│   │   • Create implementation plans                                   │     │
│   │   • Refactor existing code                                        │     │
│   │   • Write tests                                                   │     │
│   │   • Create documentation                                          │     │
│   │                                                                   │     │
│   │ Trigger: @engineer <task>                                         │     │
│   │ Example: "@engineer implement the tax calculation function"       │     │
│   └───────────────────────────────────────────────────────────────────┘     │
│                                                                              │
│   ┌───────────────────────────────────────────────────────────────────┐     │
│   │ 📚 RESEARCHER AGENT                                                │     │
│   ├───────────────────────────────────────────────────────────────────┤     │
│   │ Purpose: Search and synthesize information from thread history,   │     │
│   │          codebase, and external sources                           │     │
│   │                                                                   │     │
│   │ Capabilities:                                                     │     │
│   │   • Search thread history                                         │     │
│   │   • Find related discussions                                      │     │
│   │   • Summarize past decisions                                      │     │
│   │   • Search codebase                                               │     │
│   │   • External documentation lookup                                 │     │
│   │                                                                   │     │
│   │ Trigger: @researcher <query>                                      │     │
│   │ Example: "@researcher what did we decide about the auth flow?"    │     │
│   └───────────────────────────────────────────────────────────────────┘     │
│                                                                              │
│   ┌───────────────────────────────────────────────────────────────────┐     │
│   │ 🤖 ASSISTANT AGENT                                                 │     │
│   ├───────────────────────────────────────────────────────────────────┤     │
│   │ Purpose: General-purpose help, Q&A, and task coordination         │     │
│   │                                                                   │     │
│   │ Capabilities:                                                     │     │
│   │   • Answer questions                                              │     │
│   │   • Explain concepts                                              │     │
│   │   • Draft messages/emails                                         │     │
│   │   • Create meeting summaries                                      │     │
│   │   • Task delegation suggestions                                   │     │
│   │                                                                   │     │
│   │ Trigger: @assistant <request>                                     │     │
│   │ Example: "@assistant summarize today's discussion"                │     │
│   └───────────────────────────────────────────────────────────────────┘     │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

### 4.3 Agent Implementation

```python
# Agent Base Class Structure

class BaseAgent:
    """Base class for all AI agents."""
    
    name: str                    # e.g., "analyzer", "engineer"
    description: str             # What the agent does
    system_prompt: str           # Agent personality/instructions
    model: str                   # LLM model to use
    max_context_tokens: int      # Context window limit
    tools: List[Tool]            # Available tools/functions
    
    async def execute(
        self,
        thread_id: UUID,
        user_request: str,
        context: ThreadContext
    ) -> AgentResponse:
        """Main execution method."""
        pass


class AnalyzerAgent(BaseAgent):
    """Analyzer agent for code/document review."""
    
    name = "analyzer"
    system_prompt = """
    You are an expert technical analyst at Serigor.
    Your role is to:
    - Analyze requirements, code, and architecture
    - Identify potential issues and risks
    - Provide actionable recommendations
    - Reference relevant past discussions when applicable
    
    Always be thorough but concise. Use bullet points for clarity.
    When analyzing code, consider security, performance, and maintainability.
    """
    
    tools = [
        SearchThreadTool(),      # Search thread history
        SearchCodebaseTool(),    # Search company codebase
        GetFileContentTool(),    # Read specific files
    ]


class EngineerAgent(BaseAgent):
    """Engineer agent for code generation."""
    
    name = "engineer"
    system_prompt = """
    You are a senior software engineer at Serigor.
    Your role is to:
    - Generate high-quality, production-ready code
    - Follow company coding standards and patterns
    - Include proper error handling and documentation
    - Write tests when appropriate
    
    Always explain your implementation choices.
    Reference existing codebase patterns when relevant.
    """
    
    tools = [
        SearchCodebaseTool(),
        GetFileContentTool(),
        CreateArtifactTool(),    # Save code as artifact
    ]
```

### 4.4 Agent Context Building

```python
async def gather_agent_context(
    thread_id: UUID,
    user_query: str,
    agent: BaseAgent
) -> ThreadContext:
    """
    Build comprehensive context for agent execution.
    """
    
    context = ThreadContext()
    
    # 1. Get thread metadata
    context.thread = await get_thread(thread_id)
    
    # 2. Get recent messages (chronological context)
    context.recent_messages = await get_recent_messages(
        thread_id, 
        limit=15
    )
    
    # 3. Semantic search for relevant past messages
    query_embedding = await get_embedding(user_query)
    context.relevant_messages = await semantic_search(
        thread_id,
        query_embedding,
        limit=20
    )
    
    # 4. Get thread members (for @mentions)
    context.members = await get_thread_members(thread_id)
    
    # 5. If codebase access needed, get relevant code
    if agent.needs_codebase_access:
        context.code_snippets = await search_codebase(
            user_query,
            limit=10
        )
    
    # 6. Get previous agent runs in this thread
    context.previous_runs = await get_agent_runs(
        thread_id,
        agent_name=agent.name,
        limit=5
    )
    
    return context
```

### 4.5 Agent Execution Flow

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                      AGENT EXECUTION SEQUENCE                                │
└─────────────────────────────────────────────────────────────────────────────┘

User Message: "@analyzer review the authentication module for security issues"

    │
    ▼
┌─────────────────────────────────────────────────────────────────┐
│ 1. PARSE & VALIDATE                                             │
│    • Agent: analyzer                                            │
│    • Task: "review the authentication module for security"      │
│    • User has "run_agent" permission: ✓                         │
└─────────────────────────────────────────────────────────────────┘
    │
    ▼
┌─────────────────────────────────────────────────────────────────┐
│ 2. CREATE AGENT RUN RECORD                                      │
│    • Status: "running"                                          │
│    • Broadcast to thread: "🔍 Analyzer is working..."           │
└─────────────────────────────────────────────────────────────────┘
    │
    ▼
┌─────────────────────────────────────────────────────────────────┐
│ 3. GATHER CONTEXT                                               │
│    • Recent messages: 15 messages                               │
│    • Semantic search: 12 relevant messages found                │
│    • Codebase search: auth_module.py, auth_middleware.py        │
│    • Total context tokens: ~8,000                               │
└─────────────────────────────────────────────────────────────────┘
    │
    ▼
┌─────────────────────────────────────────────────────────────────┐
│ 4. BUILD PROMPT                                                 │
│    ┌─────────────────────────────────────────────────────────┐  │
│    │ System: You are an expert technical analyst...          │  │
│    │                                                         │  │
│    │ Thread Context:                                         │  │
│    │ - Thread: "Maryland Tax Service Implementation"         │  │
│    │ - Recent discussion: [15 messages]                      │  │
│    │ - Relevant past messages: [12 messages]                 │  │
│    │                                                         │  │
│    │ Codebase Context:                                       │  │
│    │ - auth_module.py: [content]                             │  │
│    │ - auth_middleware.py: [content]                         │  │
│    │                                                         │  │
│    │ User Request:                                           │  │
│    │ Review the authentication module for security issues    │  │
│    └─────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
    │
    ▼
┌─────────────────────────────────────────────────────────────────┐
│ 5. LLM EXECUTION (Streaming)                                    │
│    • Model: gpt-4-turbo                                         │
│    • Stream response chunks to thread in real-time              │
│    • Handle any tool calls (search, file read, etc.)            │
└─────────────────────────────────────────────────────────────────┘
    │
    ▼
┌─────────────────────────────────────────────────────────────────┐
│ 6. POST-PROCESS & SAVE                                          │
│    • Save complete response as message (author_type: "agent")   │
│    • Generate embedding for the response                        │
│    • Extract artifacts (code blocks → saved separately)         │
│    • Update agent_run record (status: "completed")              │
│    • Log tokens used and cost estimate                          │
└─────────────────────────────────────────────────────────────────┘
    │
    ▼
┌─────────────────────────────────────────────────────────────────┐
│ 7. NOTIFY                                                       │
│    • WebSocket broadcast: new message available                 │
│    • Optional: Email/Slack notification to mentioned users      │
└─────────────────────────────────────────────────────────────────┘
```

---

## 5. Codebase Integration

### 5.1 How Company Codebase is Indexed

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                      CODEBASE INDEXING PIPELINE                              │
└─────────────────────────────────────────────────────────────────────────────┘

┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│   Git Repos     │     │  Index Worker   │     │   PostgreSQL    │
│                 │     │                 │     │   + pgvector    │
│ ┌─────────────┐ │     │ ┌─────────────┐ │     │ ┌─────────────┐ │
│ │ serigor-api │─┼────►│ │ Clone/Pull  │ │     │ │codebase_    │ │
│ │ serigor-web │ │     │ │ Parse Files │ │     │ │index table  │ │
│ │ tax-service │ │     │ │ Chunk Code  │─┼────►│ │             │ │
│ │ shared-libs │ │     │ │ Embed       │ │     │ │ Embeddings  │ │
│ └─────────────┘ │     │ └─────────────┘ │     │ └─────────────┘ │
└─────────────────┘     └─────────────────┘     └─────────────────┘

Indexing Strategy:
─────────────────
1. Clone/pull repositories on schedule (hourly)
2. Parse supported file types (.py, .ts, .js, .java, .sql, .md)
3. Chunk files into semantic units (functions, classes, sections)
4. Generate embeddings for each chunk
5. Store with metadata (repo, path, language, last_modified)
```

### 5.2 Codebase Index Schema

```sql
CREATE TABLE codebase_index (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    -- Repository Info
    repo_name VARCHAR(255) NOT NULL,       -- e.g., "serigor-api"
    branch VARCHAR(100) DEFAULT 'main',
    
    -- File Info
    file_path VARCHAR(500) NOT NULL,       -- e.g., "src/services/tax.py"
    file_type VARCHAR(50) NOT NULL,        -- e.g., "python"
    
    -- Chunk Info
    chunk_type VARCHAR(50) NOT NULL,       -- "function", "class", "module"
    chunk_name VARCHAR(255),               -- e.g., "calculate_tax"
    start_line INTEGER,
    end_line INTEGER,
    
    -- Content
    content TEXT NOT NULL,                 -- Actual code content
    content_hash VARCHAR(64),              -- SHA256 for change detection
    
    -- Search
    embedding VECTOR(1536),                -- For semantic search
    
    -- Metadata
    last_indexed TIMESTAMPTZ DEFAULT NOW(),
    metadata JSONB DEFAULT '{}'::jsonb,    -- imports, dependencies, etc.
    
    UNIQUE(repo_name, branch, file_path, chunk_name)
);

-- Indexes for fast search
CREATE INDEX idx_codebase_repo ON codebase_index(repo_name);
CREATE INDEX idx_codebase_file ON codebase_index(file_path);
CREATE INDEX idx_codebase_embedding 
    ON codebase_index USING ivfflat (embedding vector_cosine_ops);
```

### 5.3 Codebase Search API

```python
async def search_codebase(
    query: str,
    repos: List[str] = None,      # Filter by repos
    file_types: List[str] = None, # Filter by file type
    limit: int = 10
) -> List[CodebaseMatch]:
    """
    Search company codebase using semantic similarity.
    """
    
    # Generate query embedding
    query_embedding = await get_embedding(query)
    
    # Search with filters
    results = await db.fetch("""
        SELECT 
            repo_name,
            file_path,
            chunk_name,
            content,
            1 - (embedding <=> $1) as similarity
        FROM codebase_index
        WHERE ($2::text[] IS NULL OR repo_name = ANY($2))
          AND ($3::text[] IS NULL OR file_type = ANY($3))
        ORDER BY embedding <=> $1
        LIMIT $4
    """, query_embedding, repos, file_types, limit)
    
    return [CodebaseMatch(**r) for r in results]
```

### 5.4 How Agents Use the Codebase

```
┌─────────────────────────────────────────────────────────────────────────────┐
│              AGENT + CODEBASE INTERACTION                                    │
└─────────────────────────────────────────────────────────────────────────────┘

User: "@engineer implement a new endpoint for tax refunds following our patterns"

    │
    ▼
┌─────────────────────────────────────────────────────────────────┐
│ ENGINEER AGENT                                                  │
│                                                                 │
│ 1. Search codebase for "endpoint" + "tax"                       │
│    → Finds: tax_routes.py, tax_service.py                       │
│                                                                 │
│ 2. Search for "refund" related code                             │
│    → Finds: refund_calculator.py, refund_schemas.py             │
│                                                                 │
│ 3. Search for "endpoint patterns"                               │
│    → Finds: base_router.py, example_routes.py                   │
│                                                                 │
│ 4. Analyze found patterns:                                      │
│    - Router structure                                           │
│    - Schema conventions                                         │
│    - Service layer patterns                                     │
│    - Error handling approach                                    │
│                                                                 │
│ 5. Generate code following patterns:                            │
│    → tax_refund_routes.py                                       │
│    → tax_refund_schemas.py                                      │
│    → tax_refund_service.py                                      │
└─────────────────────────────────────────────────────────────────┘
    │
    ▼
Agent Response in Thread:
────────────────────────
"Based on the existing patterns in `tax_routes.py` and 
`base_router.py`, here's the implementation:

**1. Router (tax_refund_routes.py)**
```python
[generated code following patterns]
```

**2. Schemas (tax_refund_schemas.py)**
```python
[generated code following patterns]
```

This follows your existing patterns for:
- Dependency injection (like line 45 in tax_routes.py)
- Error handling (like your base_router.py approach)
- Schema validation (matching your existing schemas)"
```

---

## 6. Memory & Context System

### 6.1 Memory Hierarchy

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                         MEMORY HIERARCHY                                     │
└─────────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────────┐
│ LEVEL 1: IMMEDIATE CONTEXT (Always Available)                                │
├─────────────────────────────────────────────────────────────────────────────┤
│ • Last 10-20 messages in current thread                                     │
│ • Current user's request                                                    │
│ • Thread metadata (name, description, members)                              │
│ • Active agent run state                                                    │
│                                                                              │
│ Storage: In-memory during request + Redis cache                             │
│ Retention: Session duration                                                 │
└─────────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│ LEVEL 2: THREAD MEMORY (Semantic Search)                                     │
├─────────────────────────────────────────────────────────────────────────────┤
│ • All messages in the thread (searchable via embeddings)                    │
│ • All artifacts in the thread                                               │
│ • All agent run outputs                                                     │
│ • Decision points and rationale                                             │
│                                                                              │
│ Storage: PostgreSQL + pgvector embeddings                                   │
│ Retention: Permanent (soft delete only)                                     │
└─────────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│ LEVEL 3: ORGANIZATIONAL MEMORY (Cross-Thread)                                │
├─────────────────────────────────────────────────────────────────────────────┤
│ • Related threads (same project tags, similar topics)                       │
│ • Company-wide patterns and decisions                                       │
│ • User expertise profiles                                                   │
│ • Historical project outcomes                                               │
│                                                                              │
│ Storage: PostgreSQL with cross-thread search                                │
│ Retention: Permanent                                                        │
└─────────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│ LEVEL 4: CODEBASE KNOWLEDGE                                                  │
├─────────────────────────────────────────────────────────────────────────────┤
│ • Indexed source code (all repositories)                                    │
│ • Code patterns and conventions                                             │
│ • API documentation                                                         │
│ • Architecture decisions (from ADRs)                                        │
│                                                                              │
│ Storage: PostgreSQL codebase_index + embeddings                             │
│ Retention: Re-indexed on code changes                                       │
└─────────────────────────────────────────────────────────────────────────────┘
```

### 6.2 Context Window Management

```python
class ContextWindowManager:
    """
    Manages what goes into the LLM context window.
    Ensures we stay within token limits while maximizing relevance.
    """
    
    MAX_TOKENS = 128_000  # GPT-4 Turbo limit
    RESERVED_FOR_RESPONSE = 4_000
    
    def build_context(
        self,
        thread_context: ThreadContext,
        codebase_context: CodebaseContext,
        user_query: str
    ) -> str:
        
        available_tokens = self.MAX_TOKENS - self.RESERVED_FOR_RESPONSE
        sections = []
        
        # 1. Always include system prompt (~500 tokens)
        sections.append(("system", self.system_prompt, 500))
        available_tokens -= 500
        
        # 2. Always include user query (~200 tokens)
        sections.append(("query", user_query, len(user_query) // 4))
        available_tokens -= len(user_query) // 4
        
        # 3. Recent messages (high priority, ~3000 tokens)
        recent = self.format_messages(thread_context.recent_messages)
        sections.append(("recent", recent, min(3000, available_tokens // 3)))
        available_tokens -= min(3000, available_tokens // 3)
        
        # 4. Semantic search results (medium priority)
        if thread_context.relevant_messages:
            relevant = self.format_messages(thread_context.relevant_messages)
            tokens_for_relevant = min(4000, available_tokens // 2)
            sections.append(("relevant", relevant, tokens_for_relevant))
            available_tokens -= tokens_for_relevant
        
        # 5. Codebase context (if space available)
        if codebase_context and available_tokens > 2000:
            code = self.format_code(codebase_context.snippets)
            sections.append(("code", code, available_tokens))
        
        return self.assemble_prompt(sections)
```

### 6.3 Search Types

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                          SEARCH CAPABILITIES                                 │
└─────────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│ 1. KEYWORD SEARCH (PostgreSQL Full-Text)                        │
├─────────────────────────────────────────────────────────────────┤
│ Query: "tax calculation error"                                  │
│                                                                 │
│ How it works:                                                   │
│ • Uses PostgreSQL tsvector/tsquery                              │
│ • Matches exact words and stems                                 │
│ • Fast for known terminology                                    │
│                                                                 │
│ Best for:                                                       │
│ • Finding specific terms                                        │
│ • Error messages                                                │
│ • Function/class names                                          │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│ 2. SEMANTIC SEARCH (pgvector)                                   │
├─────────────────────────────────────────────────────────────────┤
│ Query: "how do we handle user authentication"                   │
│                                                                 │
│ How it works:                                                   │
│ • Convert query to 1536-dim embedding                           │
│ • Find nearest neighbors in vector space                        │
│ • Returns conceptually similar content                          │
│                                                                 │
│ Best for:                                                       │
│ • Conceptual questions                                          │
│ • Finding related discussions                                   │
│ • "What did we decide about X?"                                 │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│ 3. HYBRID SEARCH (Combined)                                     │
├─────────────────────────────────────────────────────────────────┤
│ Query: "JWT token expiration security"                          │
│                                                                 │
│ How it works:                                                   │
│ • Run both keyword and semantic search                          │
│ • Reciprocal Rank Fusion (RRF) to combine results              │
│ • Best of both worlds                                           │
│                                                                 │
│ Best for:                                                       │
│ • General search                                                │
│ • When unsure of exact terminology                              │
│ • Complex queries                                               │
└─────────────────────────────────────────────────────────────────┘
```

---

## 7. Security & Access Control

### 7.1 Permission Model

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                         PERMISSION MATRIX                                    │
└─────────────────────────────────────────────────────────────────────────────┘

                    │ read │ write │ run_agent │ manage │ delete │
────────────────────┼──────┼───────┼───────────┼────────┼────────┤
 VIEWER             │  ✓   │       │           │        │        │
 MEMBER             │  ✓   │   ✓   │     ✓     │        │        │
 ADMIN              │  ✓   │   ✓   │     ✓     │   ✓    │        │
 OWNER              │  ✓   │   ✓   │     ✓     │   ✓    │   ✓    │


Thread Visibility:
─────────────────
• internal  → All authenticated company users can read
• private   → Only explicit members can access
• public    → Anyone can read (future: external sharing)
```

### 7.2 Data Security

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                         SECURITY LAYERS                                      │
└─────────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│ AUTHENTICATION                                                  │
├─────────────────────────────────────────────────────────────────┤
│ • JWT tokens (access + refresh)                                 │
│ • Short-lived access tokens (30 min)                            │
│ • Secure refresh token rotation                                 │
│ • SSO integration ready (SAML/OIDC)                             │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│ AUTHORIZATION                                                   │
├─────────────────────────────────────────────────────────────────┤
│ • Role-based access control (RBAC)                              │
│ • Thread-level permissions                                      │
│ • Message-level privacy (private/restricted/shared)             │
│ • API endpoint protection                                       │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│ DATA PROTECTION                                                 │
├─────────────────────────────────────────────────────────────────┤
│ • Encryption at rest (PostgreSQL TDE)                           │
│ • Encryption in transit (TLS 1.3)                               │
│ • Input sanitization (prevent XSS/injection)                    │
│ • Parameterized queries (prevent SQL injection)                 │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│ AUDIT & COMPLIANCE                                              │
├─────────────────────────────────────────────────────────────────┤
│ • All actions logged with user attribution                      │
│ • Soft delete preserves audit trail                             │
│ • Agent run records for AI transparency                         │
│ • Data export capability (GDPR compliance)                      │
└─────────────────────────────────────────────────────────────────┘
```

---

## 8. Deployment Architecture

### 8.1 Production Infrastructure

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                      PRODUCTION ARCHITECTURE                                 │
└─────────────────────────────────────────────────────────────────────────────┘

                           ┌─────────────────┐
                           │   CloudFlare    │
                           │   (CDN + WAF)   │
                           └────────┬────────┘
                                    │
                           ┌────────▼────────┐
                           │  Load Balancer  │
                           │   (AWS ALB)     │
                           └────────┬────────┘
                                    │
              ┌─────────────────────┼─────────────────────┐
              │                     │                     │
     ┌────────▼────────┐   ┌───────▼────────┐   ┌───────▼────────┐
     │  FastAPI Pod 1  │   │  FastAPI Pod 2 │   │  FastAPI Pod 3 │
     │  (API + WS)     │   │  (API + WS)    │   │  (API + WS)    │
     └────────┬────────┘   └───────┬────────┘   └───────┬────────┘
              │                    │                    │
              └─────────────────────┬──────────────────┘
                                    │
                    ┌───────────────┼───────────────┐
                    │               │               │
           ┌────────▼────┐  ┌──────▼──────┐  ┌────▼────────┐
           │  PostgreSQL │  │    Redis    │  │  S3 Bucket  │
           │   (RDS)     │  │ (ElastiCache│  │  (Files)    │
           │  + pgvector │  │   Cluster)  │  │             │
           └─────────────┘  └─────────────┘  └─────────────┘


Background Workers:
──────────────────
┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐
│ Embedding       │  │ Codebase        │  │ Agent           │
│ Generator       │  │ Indexer         │  │ Executor        │
│ (async queue)   │  │ (scheduled)     │  │ (async queue)   │
└─────────────────┘  └─────────────────┘  └─────────────────┘
```

### 8.2 Scaling Strategy

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                         SCALING APPROACH                                     │
└─────────────────────────────────────────────────────────────────────────────┘

Component          │ Scaling Method          │ Trigger
───────────────────┼─────────────────────────┼──────────────────────────
API Servers        │ Horizontal (add pods)   │ CPU > 70% or RPS > 1000
WebSocket Servers  │ Horizontal + Redis PubSub│ Connections > 5000/pod
PostgreSQL         │ Vertical + Read Replicas│ CPU > 80%
Redis              │ Cluster mode            │ Memory > 80%
Embedding Workers  │ Horizontal (queue depth)│ Queue > 1000 items
Agent Workers      │ Horizontal (queue depth)│ Queue > 50 items
```

---

## 9. Summary

### What Makes This System Unique

1. **Unified Memory**: All project knowledge in one searchable place
2. **AI as Team Member**: Agents participate naturally in discussions
3. **Context-Aware AI**: Agents understand project history and codebase
4. **Permanent Record**: Nothing is lost, everything is findable
5. **Real-time Collaboration**: Live updates for all team members

### Key Technical Decisions

| Decision | Rationale |
|----------|-----------|
| PostgreSQL + pgvector | Single DB for both relational + vector search |
| Soft Delete | Preserve audit trail and allow recovery |
| Embedding on Write | Search ready without batch processing |
| Redis Pub/Sub | Horizontal WebSocket scaling |
| Service Layer Pattern | Testable, maintainable business logic |

### Success Metrics

| Metric | Target |
|--------|--------|
| Message latency | < 100ms |
| Search latency | < 500ms |
| Agent response time | < 30s |
| System uptime | 99.9% |
| User adoption | 80% of teams |

---

**Document Version:** 1.0  
**Last Updated:** February 16, 2026  
**Status:** Architecture Approved ✅

---

*End of Architecture Overview*
