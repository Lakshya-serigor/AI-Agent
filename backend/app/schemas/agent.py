"""
Agent Pydantic Schemas for API validation.
"""
from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field
from uuid import UUID
from enum import Enum


class AgentTypeEnum(str, Enum):
    """Available agent types."""
    ANALYZER = "analyzer"
    ENGINEER = "engineer"
    RESEARCHER = "researcher"
    ASSISTANT = "assistant"


class AgentRunStatusEnum(str, Enum):
    """Agent run status options."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


# Agent Request Schemas
class AgentRunRequest(BaseModel):
    """Schema for requesting an agent run."""
    agent_type: AgentTypeEnum
    query: str = Field(..., min_length=1, max_length=10000)
    stream: bool = False
    context_limit: int = Field(default=50, ge=1, le=200)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class AgentRunBatchRequest(BaseModel):
    """Schema for batch agent requests."""
    requests: List[AgentRunRequest]
    sequential: bool = False  # If true, run sequentially; if false, run in parallel


# Agent Response Schemas
class AgentInfo(BaseModel):
    """Schema for agent information."""
    type: AgentTypeEnum
    name: str
    description: str
    capabilities: List[str] = Field(default_factory=list)


class AgentRunResponse(BaseModel):
    """Schema for agent run response."""
    id: UUID
    thread_id: UUID
    agent_type: AgentTypeEnum
    status: AgentRunStatusEnum
    input_message: str
    output_message: Optional[str] = None
    error_message: Optional[str] = None
    tokens_used: int = 0
    cost_estimate: float = 0.0
    triggered_by: str
    created_at: datetime
    completed_at: Optional[datetime] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)
    
    class Config:
        from_attributes = True


class AgentRunListResponse(BaseModel):
    """Schema for paginated agent run list."""
    items: List[AgentRunResponse]
    total: int
    page: int
    page_size: int
    has_more: bool


class AgentStreamChunk(BaseModel):
    """Schema for streaming response chunk."""
    chunk_type: str  # 'start', 'content', 'tool_use', 'error', 'end'
    content: str
    is_final: bool = False
    run_id: Optional[UUID] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)


class AgentCancelRequest(BaseModel):
    """Schema for cancelling an agent run."""
    run_id: UUID
    reason: Optional[str] = None


class AgentCancelResponse(BaseModel):
    """Schema for cancel response."""
    run_id: UUID
    status: AgentRunStatusEnum
    message: str


# Agent Statistics
class AgentUsageStats(BaseModel):
    """Statistics for agent usage."""
    agent_type: AgentTypeEnum
    total_runs: int
    successful_runs: int
    failed_runs: int
    total_tokens: int
    total_cost: float
    avg_tokens_per_run: float
    avg_duration_seconds: float


class ThreadAgentStats(BaseModel):
    """Agent statistics for a thread."""
    thread_id: UUID
    total_agent_runs: int
    total_tokens_used: int
    total_cost: float
    agents_used: List[AgentUsageStats]
    last_agent_run: Optional[datetime] = None
