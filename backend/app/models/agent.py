"""
Agent Run SQLAlchemy Model.
"""
from datetime import datetime
from typing import Optional, List
from decimal import Decimal
from sqlalchemy import String, Text, DateTime, ForeignKey, Integer, Numeric
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID, JSONB, ARRAY
import uuid

from app.core.database import Base


class AgentRun(Base):
    """Agent run model tracking AI agent executions."""
    
    __tablename__ = "agent_runs"
    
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
    agent_name: Mapped[str] = mapped_column(String(100), nullable=False)
    trigger_type: Mapped[str] = mapped_column(
        String(50),
        default="manual",
        nullable=False
    )
    triggered_by: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    input_snapshot: Mapped[dict] = mapped_column(JSONB, default=dict)
    output_summary: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    output_message_ids: Mapped[Optional[List[uuid.UUID]]] = mapped_column(
        ARRAY(UUID(as_uuid=True)),
        nullable=True
    )
    status: Mapped[str] = mapped_column(
        String(20),
        default="pending",
        nullable=False
    )
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=datetime.utcnow
    )
    completed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )
    tokens_used: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    cost_estimate: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(10, 4),
        nullable=True
    )
    metadata_: Mapped[dict] = mapped_column(
        "metadata",
        JSONB,
        default=dict
    )
    
    # Relationships
    thread: Mapped["Thread"] = relationship("Thread", back_populates="agent_runs")
    
    def __repr__(self) -> str:
        return f"<AgentRun(id={self.id}, agent={self.agent_name}, status={self.status})>"
