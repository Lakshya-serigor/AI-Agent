"""
Message Service - Business logic for message operations.
"""
import asyncio
from typing import Optional, List, Tuple
from uuid import UUID
from datetime import datetime
from sqlalchemy import select, func, and_
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import HTTPException, status
import logging

from app.models import Message, Thread
from app.schemas import (
    MessageCreate,
    MessageUpdate,
    AuthorType,
)

logger = logging.getLogger(__name__)


class MessageService:
    """Service class for message operations."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def create_message(
        self,
        thread_id: UUID,
        data: MessageCreate,
        author_id: str,
        author_type: AuthorType = AuthorType.HUMAN
    ) -> Message:
        """Create a new message in a thread."""
        # Verify thread exists
        thread_result = await self.db.execute(
            select(Thread).where(
                Thread.id == thread_id,
                Thread.deleted_at.is_(None)
            )
        )
        thread = thread_result.scalar_one_or_none()
        
        if not thread:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Thread not found"
            )
        
        # Verify parent message if provided
        if data.parent_message_id:
            parent_result = await self.db.execute(
                select(Message).where(
                    Message.id == data.parent_message_id,
                    Message.thread_id == thread_id,
                    Message.deleted_at.is_(None)
                )
            )
            if not parent_result.scalar_one_or_none():
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Parent message not found"
                )
        
        message = Message(
            thread_id=thread_id,
            author_type=author_type.value,
            author_id=author_id,
            content=data.content,
            content_type=data.content_type.value,
            parent_message_id=data.parent_message_id,
            privacy=data.privacy.value,
            visible_to=data.visible_to,
            metadata_=data.metadata,
        )
        
        # Generate embedding for the message (async, don't block)
        try:
            from app.services.embedding_service import get_embedding_service
            embedding_service = get_embedding_service()
            embedding = await embedding_service.get_embedding(data.content)
            if embedding:
                message.embedding = embedding
        except Exception as e:
            logger.warning(f"Failed to generate embedding for message: {e}")
        
        self.db.add(message)
        await self.db.commit()
        await self.db.refresh(message)
        
        return message
    
    async def get_message(
        self,
        message_id: UUID,
        thread_id: Optional[UUID] = None
    ) -> Optional[Message]:
        """Get a message by ID."""
        query = select(Message).where(
            Message.id == message_id,
            Message.deleted_at.is_(None)
        )
        
        if thread_id:
            query = query.where(Message.thread_id == thread_id)
        
        result = await self.db.execute(query)
        return result.scalar_one_or_none()
    
    async def list_messages(
        self,
        thread_id: UUID,
        page: int = 1,
        page_size: int = 50,
        before_id: Optional[UUID] = None,
        after_id: Optional[UUID] = None,
        parent_id: Optional[UUID] = None
    ) -> Tuple[List[Message], int]:
        """List messages in a thread with pagination."""
        base_query = select(Message).where(
            Message.thread_id == thread_id,
            Message.deleted_at.is_(None)
        )
        
        # Filter by parent (for replies)
        if parent_id:
            base_query = base_query.where(Message.parent_message_id == parent_id)
        else:
            # Only top-level messages by default
            base_query = base_query.where(Message.parent_message_id.is_(None))
        
        # Cursor-based pagination
        if before_id:
            before_msg = await self.get_message(before_id, thread_id)
            if before_msg:
                base_query = base_query.where(
                    Message.created_at < before_msg.created_at
                )
        
        if after_id:
            after_msg = await self.get_message(after_id, thread_id)
            if after_msg:
                base_query = base_query.where(
                    Message.created_at > after_msg.created_at
                )
        
        # Count total
        count_query = select(func.count()).select_from(base_query.subquery())
        total = (await self.db.execute(count_query)).scalar() or 0
        
        # Apply pagination
        offset = (page - 1) * page_size
        query = base_query.order_by(Message.created_at.desc()).offset(offset).limit(page_size)
        
        result = await self.db.execute(query)
        messages = result.scalars().all()
        
        # Reverse to get chronological order
        return list(reversed(list(messages))), total
    
    async def update_message(
        self,
        message_id: UUID,
        data: MessageUpdate,
        user_email: str
    ) -> Optional[Message]:
        """Update a message (only by author)."""
        message = await self.get_message(message_id)
        
        if not message:
            return None
        
        # Only author can edit
        if message.author_id != user_email:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only the author can edit this message"
            )
        
        # Update fields
        if data.content is not None:
            message.content = data.content
        if data.metadata is not None:
            message.metadata_ = data.metadata
        
        message.edited_at = datetime.utcnow()
        
        await self.db.commit()
        await self.db.refresh(message)
        
        return message
    
    async def delete_message(
        self,
        message_id: UUID,
        user_email: str,
        hard_delete: bool = False
    ) -> bool:
        """Delete a message (soft delete by default)."""
        message = await self.get_message(message_id)
        
        if not message:
            return False
        
        # Only author can delete (or admin - to be implemented)
        if message.author_id != user_email:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only the author can delete this message"
            )
        
        if hard_delete:
            await self.db.delete(message)
        else:
            message.deleted_at = datetime.utcnow()
        
        await self.db.commit()
        return True
    
    async def get_reply_count(
        self,
        message_id: UUID
    ) -> int:
        """Get the number of replies to a message."""
        result = await self.db.execute(
            select(func.count()).where(
                Message.parent_message_id == message_id,
                Message.deleted_at.is_(None)
            )
        )
        return result.scalar() or 0
    
    async def get_recent_messages(
        self,
        thread_id: UUID,
        limit: int = 10
    ) -> List[Message]:
        """Get recent messages from a thread."""
        result = await self.db.execute(
            select(Message).where(
                Message.thread_id == thread_id,
                Message.deleted_at.is_(None)
            ).order_by(Message.created_at.desc()).limit(limit)
        )
        
        messages = list(result.scalars().all())
        return list(reversed(messages))
