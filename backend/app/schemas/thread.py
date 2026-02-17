"""
Thread Pydantic Schemas for API validation.
"""
from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field, EmailStr
from uuid import UUID
from enum import Enum


class ThreadVisibility(str, Enum):
    """Thread visibility options."""
    INTERNAL = "internal"
    PRIVATE = "private"
    PUBLIC = "public"


class ThreadStatus(str, Enum):
    """Thread status options."""
    ACTIVE = "active"
    ARCHIVED = "archived"
    LOCKED = "locked"


class MemberRole(str, Enum):
    """Thread member role options."""
    OWNER = "owner"
    ADMIN = "admin"
    MEMBER = "member"
    VIEWER = "viewer"


# Thread Schemas
class ThreadBase(BaseModel):
    """Base thread schema."""
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    visibility: ThreadVisibility = ThreadVisibility.INTERNAL
    metadata: Dict[str, Any] = Field(default_factory=dict)


class ThreadCreate(ThreadBase):
    """Schema for creating a thread."""
    pass


class ThreadUpdate(BaseModel):
    """Schema for updating a thread."""
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    visibility: Optional[ThreadVisibility] = None
    status: Optional[ThreadStatus] = None
    metadata: Optional[Dict[str, Any]] = None


class ThreadResponse(ThreadBase):
    """Schema for thread response."""
    id: UUID
    status: ThreadStatus
    created_by: str
    created_at: datetime
    updated_at: datetime
    member_count: Optional[int] = None
    message_count: Optional[int] = None
    
    class Config:
        from_attributes = True


class ThreadListResponse(BaseModel):
    """Schema for paginated thread list response."""
    items: List[ThreadResponse]
    total: int
    page: int
    page_size: int
    has_more: bool


# Thread Member Schemas
class ThreadMemberBase(BaseModel):
    """Base thread member schema."""
    user_email: EmailStr
    role: MemberRole = MemberRole.MEMBER


class ThreadMemberCreate(ThreadMemberBase):
    """Schema for adding a thread member."""
    pass


class ThreadMemberUpdate(BaseModel):
    """Schema for updating a thread member."""
    role: MemberRole


class ThreadMemberResponse(ThreadMemberBase):
    """Schema for thread member response."""
    id: UUID
    thread_id: UUID
    added_by: Optional[str] = None
    added_at: datetime
    
    class Config:
        from_attributes = True


class ThreadMemberListResponse(BaseModel):
    """Schema for thread member list response."""
    items: List[ThreadMemberResponse]
    total: int
