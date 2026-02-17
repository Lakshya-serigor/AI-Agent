"""
Thread SQLAlchemy Model.
"""
from datetime import datetime
from typing import Optional, List
from sqlalchemy import String, Text, DateTime, ForeignKey, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID, JSONB, ARRAY
import uuid

from app.core.database import Base


class Thread(Base):
    """Thread model representing a project collaboration thread."""
    
    __tablename__ = "threads"
    
    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    visibility: Mapped[str] = mapped_column(
        String(20),
        default="internal",
        nullable=False
    )
    status: Mapped[str] = mapped_column(
        String(20),
        default="active",
        nullable=False
    )
    created_by: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=datetime.utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=datetime.utcnow,
        onupdate=datetime.utcnow
    )
    deleted_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )
    metadata_: Mapped[dict] = mapped_column(
        "metadata",
        JSONB,
        default=dict
    )
    
    # Relationships
    members: Mapped[List["ThreadMember"]] = relationship(
        "ThreadMember",
        back_populates="thread",
        cascade="all, delete-orphan"
    )
    messages: Mapped[List["Message"]] = relationship(
        "Message",
        back_populates="thread",
        cascade="all, delete-orphan"
    )
    agent_runs: Mapped[List["AgentRun"]] = relationship(
        "AgentRun",
        back_populates="thread",
        cascade="all, delete-orphan"
    )
    
    __table_args__ = (
        Index("idx_threads_created_by", "created_by"),
        Index("idx_threads_status", "status"),
        Index("idx_threads_created_at", "created_at"),
    )
    
    def __repr__(self) -> str:
        return f"<Thread(id={self.id}, name={self.name})>"


class ThreadMember(Base):
    """Thread membership model."""
    
    __tablename__ = "thread_members"
    
    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )
    thread_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("threads.id", ondelete="CASCADE"),
        nullable=False
    )
    user_email: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(20), default="member", nullable=False)
    added_by: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    added_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=datetime.utcnow
    )
    
    # Relationships
    thread: Mapped["Thread"] = relationship("Thread", back_populates="members")
    
    __table_args__ = (
        Index("idx_thread_members_thread", "thread_id"),
        Index("idx_thread_members_user", "user_email"),
    )
    
    def __repr__(self) -> str:
        return f"<ThreadMember(thread_id={self.thread_id}, user={self.user_email}, role={self.role})>"
