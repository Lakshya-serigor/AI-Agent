"""
Message Pydantic Schemas for API validation.
"""
from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field
from uuid import UUID
from enum import Enum


class AuthorType(str, Enum):
    """Message author type options."""
    HUMAN = "human"
    AGENT = "agent"
    SYSTEM = "system"


class ContentType(str, Enum):
    """Message content type options."""
    MARKDOWN = "markdown"
    PLAIN = "plain"
    CODE = "code"
    HTML = "html"


class MessagePrivacy(str, Enum):
    """Message privacy options."""
    SHARED = "shared"
    PRIVATE = "private"
    RESTRICTED = "restricted"


# Message Schemas
class MessageBase(BaseModel):
    """Base message schema."""
    content: str = Field(..., min_length=1)
    content_type: ContentType = ContentType.MARKDOWN
    privacy: MessagePrivacy = MessagePrivacy.SHARED
    metadata: Dict[str, Any] = Field(default_factory=dict)


class MessageCreate(MessageBase):
    """Schema for creating a message."""
    parent_message_id: Optional[UUID] = None
    visible_to: Optional[List[str]] = None


class MessageUpdate(BaseModel):
    """Schema for updating a message."""
    content: Optional[str] = Field(None, min_length=1)
    metadata: Optional[Dict[str, Any]] = None


class MessageResponse(MessageBase):
    """Schema for message response."""
    id: UUID
    thread_id: UUID
    author_type: AuthorType
    author_id: str
    parent_message_id: Optional[UUID] = None
    visible_to: Optional[List[str]] = None
    created_at: datetime
    edited_at: Optional[datetime] = None
    reply_count: Optional[int] = None
    
    class Config:
        from_attributes = True


class MessageListResponse(BaseModel):
    """Schema for paginated message list response."""
    items: List[MessageResponse]
    total: int
    page: int
    page_size: int
    has_more: bool


class MessageSearchResult(BaseModel):
    """Schema for message search result."""
    id: UUID
    thread_id: UUID
    content: str
    author_id: str
    author_type: AuthorType
    created_at: datetime
    similarity: Optional[float] = None
    highlight: Optional[str] = None


class MessageSearchResponse(BaseModel):
    """Schema for message search response."""
    items: List[MessageSearchResult]
    total: int
    query: str


# Artifact Schemas
class ArtifactBase(BaseModel):
    """Base artifact schema."""
    name: str = Field(..., max_length=255)
    artifact_type: str = Field(..., max_length=50)
    content: Optional[str] = None
    mime_type: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)


class ArtifactCreate(ArtifactBase):
    """Schema for creating an artifact."""
    message_id: Optional[UUID] = None


class ArtifactResponse(ArtifactBase):
    """Schema for artifact response."""
    id: UUID
    thread_id: UUID
    message_id: Optional[UUID] = None
    agent_run_id: Optional[UUID] = None
    file_path: Optional[str] = None
    file_size: Optional[int] = None
    created_by: str
    created_at: datetime
    
    class Config:
        from_attributes = True
