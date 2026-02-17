"""
Message SQLAlchemy Model.
"""
from datetime import datetime
from typing import Optional, List
from sqlalchemy import String, Text, DateTime, ForeignKey, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID, JSONB, ARRAY
from pgvector.sqlalchemy import Vector
import uuid

from app.core.database import Base


class Message(Base):
    """Message model for thread messages."""
    
    __tablename__ = "messages"
    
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
    author_type: Mapped[str] = mapped_column(
        String(20),
        default="human",
        nullable=False
    )
    author_id: Mapped[str] = mapped_column(String(255), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    content_type: Mapped[str] = mapped_column(
        String(20),
        default="markdown",
        nullable=False
    )
    parent_message_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("messages.id"),
        nullable=True
    )
    privacy: Mapped[str] = mapped_column(
        String(20),
        default="shared",
        nullable=False
    )
    visible_to: Mapped[Optional[List[str]]] = mapped_column(
        ARRAY(String(255)),
        nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=datetime.utcnow
    )
    edited_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True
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
    embedding: Mapped[Optional[List[float]]] = mapped_column(
        Vector(1536),
        nullable=True
    )
    
    # Relationships
    thread: Mapped["Thread"] = relationship("Thread", back_populates="messages")
    parent: Mapped[Optional["Message"]] = relationship(
        "Message",
        remote_side="Message.id",
        backref="replies"
    )
    artifacts: Mapped[List["Artifact"]] = relationship(
        "Artifact",
        back_populates="message",
        cascade="all, delete-orphan"
    )
    
    __table_args__ = (
        Index("idx_messages_thread", "thread_id", "created_at"),
        Index("idx_messages_author", "author_id"),
    )
    
    def __repr__(self) -> str:
        return f"<Message(id={self.id}, thread_id={self.thread_id}, author={self.author_id})>"


class Artifact(Base):
    """Artifact model for files, code snippets, etc."""
    
    __tablename__ = "artifacts"
    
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
    message_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("messages.id", ondelete="SET NULL"),
        nullable=True
    )
    agent_run_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("agent_runs.id", ondelete="SET NULL"),
        nullable=True
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    artifact_type: Mapped[str] = mapped_column(String(50), nullable=False)
    content: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    file_path: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    file_size: Mapped[Optional[int]] = mapped_column(nullable=True)
    mime_type: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    created_by: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=datetime.utcnow
    )
    metadata_: Mapped[dict] = mapped_column(
        "metadata",
        JSONB,
        default=dict
    )
    
    # Relationships
    message: Mapped[Optional["Message"]] = relationship(
        "Message",
        back_populates="artifacts"
    )
    
    __table_args__ = (
        Index("idx_artifacts_thread", "thread_id"),
        Index("idx_artifacts_message", "message_id"),
    )
    
    def __repr__(self) -> str:
        return f"<Artifact(id={self.id}, name={self.name}, type={self.artifact_type})>"
