"""
Message API Routes.
"""
from typing import Optional
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import get_db
from app.services import ThreadService, MessageService
from app.schemas import (
    MessageCreate,
    MessageUpdate,
    MessageResponse,
    MessageListResponse,
    AuthorType,
)

router = APIRouter(prefix="/threads/{thread_id}/messages", tags=["messages"])

# Mock user for development (authentication removed)
MOCK_USER_EMAIL = "dev@serigor.com"


def get_thread_service(db: AsyncSession = Depends(get_db)) -> ThreadService:
    """Dependency to get thread service."""
    return ThreadService(db)


def get_message_service(db: AsyncSession = Depends(get_db)) -> MessageService:
    """Dependency to get message service."""
    return MessageService(db)


@router.post("", response_model=MessageResponse, status_code=status.HTTP_201_CREATED)
async def create_message(
    thread_id: UUID,
    data: MessageCreate,
    thread_service: ThreadService = Depends(get_thread_service),
    message_service: MessageService = Depends(get_message_service)
):
    """Create a new message in a thread."""
    # Check write permission
    await thread_service.check_permission(thread_id, MOCK_USER_EMAIL, "write")
    
    message = await message_service.create_message(
        thread_id,
        data,
        MOCK_USER_EMAIL,
        AuthorType.HUMAN
    )
    
    reply_count = await message_service.get_reply_count(message.id)
    
    return MessageResponse(
        id=message.id,
        thread_id=message.thread_id,
        author_type=message.author_type,
        author_id=message.author_id,
        content=message.content,
        content_type=message.content_type,
        parent_message_id=message.parent_message_id,
        privacy=message.privacy,
        visible_to=message.visible_to,
        created_at=message.created_at,
        edited_at=message.edited_at,
        metadata=message.metadata_,
        reply_count=reply_count,
    )


@router.get("", response_model=MessageListResponse)
async def list_messages(
    thread_id: UUID,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
    before: Optional[UUID] = Query(None),
    after: Optional[UUID] = Query(None),
    parent_id: Optional[UUID] = Query(None),
    thread_service: ThreadService = Depends(get_thread_service),
    message_service: MessageService = Depends(get_message_service)
):
    """List messages in a thread."""
    # Check read permission
    await thread_service.check_permission(thread_id, MOCK_USER_EMAIL, "read")
    
    messages, total = await message_service.list_messages(
        thread_id,
        page=page,
        page_size=page_size,
        before_id=before,
        after_id=after,
        parent_id=parent_id
    )
    
    items = []
    for message in messages:
        reply_count = await message_service.get_reply_count(message.id)
        items.append(MessageResponse(
            id=message.id,
            thread_id=message.thread_id,
            author_type=message.author_type,
            author_id=message.author_id,
            content=message.content,
            content_type=message.content_type,
            parent_message_id=message.parent_message_id,
            privacy=message.privacy,
            visible_to=message.visible_to,
            created_at=message.created_at,
            edited_at=message.edited_at,
            metadata=message.metadata_,
            reply_count=reply_count,
        ))
    
    return MessageListResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        has_more=(page * page_size) < total
    )


@router.get("/{message_id}", response_model=MessageResponse)
async def get_message(
    thread_id: UUID,
    message_id: UUID,
    thread_service: ThreadService = Depends(get_thread_service),
    message_service: MessageService = Depends(get_message_service)
):
    """Get a specific message."""
    # Check read permission
    await thread_service.check_permission(thread_id, MOCK_USER_EMAIL, "read")
    
    message = await message_service.get_message(message_id, thread_id)
    
    if not message:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Message not found"
        )
    
    reply_count = await message_service.get_reply_count(message.id)
    
    return MessageResponse(
        id=message.id,
        thread_id=message.thread_id,
        author_type=message.author_type,
        author_id=message.author_id,
        content=message.content,
        content_type=message.content_type,
        parent_message_id=message.parent_message_id,
        privacy=message.privacy,
        visible_to=message.visible_to,
        created_at=message.created_at,
        edited_at=message.edited_at,
        metadata=message.metadata_,
        reply_count=reply_count,
    )


@router.patch("/{message_id}", response_model=MessageResponse)
async def update_message(
    thread_id: UUID,
    message_id: UUID,
    data: MessageUpdate,
    thread_service: ThreadService = Depends(get_thread_service),
    message_service: MessageService = Depends(get_message_service)
):
    """Update a message (only by author)."""
    # Check write permission
    await thread_service.check_permission(thread_id, MOCK_USER_EMAIL, "write")
    
    message = await message_service.update_message(
        message_id,
        data,
        MOCK_USER_EMAIL
    )
    
    if not message:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Message not found"
        )
    
    reply_count = await message_service.get_reply_count(message.id)
    
    return MessageResponse(
        id=message.id,
        thread_id=message.thread_id,
        author_type=message.author_type,
        author_id=message.author_id,
        content=message.content,
        content_type=message.content_type,
        parent_message_id=message.parent_message_id,
        privacy=message.privacy,
        visible_to=message.visible_to,
        created_at=message.created_at,
        edited_at=message.edited_at,
        metadata=message.metadata_,
        reply_count=reply_count,
    )


@router.delete("/{message_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_message(
    thread_id: UUID,
    message_id: UUID,
    thread_service: ThreadService = Depends(get_thread_service),
    message_service: MessageService = Depends(get_message_service)
):
    """Delete a message (soft delete)."""
    # Check write permission
    await thread_service.check_permission(thread_id, MOCK_USER_EMAIL, "write")
    
    success = await message_service.delete_message(
        message_id,
        MOCK_USER_EMAIL
    )
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Message not found"
        )
