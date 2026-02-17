"""
Thread API Routes.
"""
from typing import Optional
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import get_db
from app.services import ThreadService
from app.schemas import (
    ThreadCreate,
    ThreadUpdate,
    ThreadResponse,
    ThreadListResponse,
    ThreadMemberCreate,
    ThreadMemberUpdate,
    ThreadMemberResponse,
    ThreadMemberListResponse,
)

router = APIRouter(prefix="/threads", tags=["threads"])

# Mock user for development (authentication removed)
MOCK_USER_EMAIL = "dev@serigor.com"


def get_thread_service(db: AsyncSession = Depends(get_db)) -> ThreadService:
    """Dependency to get thread service."""
    return ThreadService(db)


@router.post("", response_model=ThreadResponse, status_code=status.HTTP_201_CREATED)
async def create_thread(
    data: ThreadCreate,
    service: ThreadService = Depends(get_thread_service)
):
    """Create a new project thread."""
    thread = await service.create_thread(data, MOCK_USER_EMAIL)
    stats = await service.get_thread_stats(thread.id)
    
    return ThreadResponse(
        id=thread.id,
        name=thread.name,
        description=thread.description,
        visibility=thread.visibility,
        status=thread.status,
        created_by=thread.created_by,
        created_at=thread.created_at,
        updated_at=thread.updated_at,
        metadata=thread.metadata_,
        member_count=stats["member_count"],
        message_count=stats["message_count"],
    )


@router.get("", response_model=ThreadListResponse)
async def list_threads(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status_filter: Optional[str] = Query(None, alias="status"),
    search: Optional[str] = Query(None),
    service: ThreadService = Depends(get_thread_service)
):
    """List all accessible threads."""
    threads, total = await service.list_threads(
        MOCK_USER_EMAIL,
        page=page,
        page_size=page_size,
        status_filter=status_filter,
        search_query=search
    )
    
    items = []
    for thread in threads:
        stats = await service.get_thread_stats(thread.id)
        items.append(ThreadResponse(
            id=thread.id,
            name=thread.name,
            description=thread.description,
            visibility=thread.visibility,
            status=thread.status,
            created_by=thread.created_by,
            created_at=thread.created_at,
            updated_at=thread.updated_at,
            metadata=thread.metadata_,
            member_count=stats["member_count"],
            message_count=stats["message_count"],
        ))
    
    return ThreadListResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        has_more=(page * page_size) < total
    )


@router.get("/{thread_id}", response_model=ThreadResponse)
async def get_thread(
    thread_id: UUID,
    service: ThreadService = Depends(get_thread_service)
):
    """Get a specific thread by ID."""
    thread = await service.get_thread(thread_id, MOCK_USER_EMAIL)
    
    if not thread:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Thread not found"
        )
    
    stats = await service.get_thread_stats(thread.id)
    
    return ThreadResponse(
        id=thread.id,
        name=thread.name,
        description=thread.description,
        visibility=thread.visibility,
        status=thread.status,
        created_by=thread.created_by,
        created_at=thread.created_at,
        updated_at=thread.updated_at,
        metadata=thread.metadata_,
        member_count=stats["member_count"],
        message_count=stats["message_count"],
    )


@router.patch("/{thread_id}", response_model=ThreadResponse)
async def update_thread(
    thread_id: UUID,
    data: ThreadUpdate,
    service: ThreadService = Depends(get_thread_service)
):
    """Update a thread."""
    thread = await service.update_thread(thread_id, data, MOCK_USER_EMAIL)
    
    if not thread:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Thread not found"
        )
    
    stats = await service.get_thread_stats(thread.id)
    
    return ThreadResponse(
        id=thread.id,
        name=thread.name,
        description=thread.description,
        visibility=thread.visibility,
        status=thread.status,
        created_by=thread.created_by,
        created_at=thread.created_at,
        updated_at=thread.updated_at,
        metadata=thread.metadata_,
        member_count=stats["member_count"],
        message_count=stats["message_count"],
    )


@router.delete("/{thread_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_thread(
    thread_id: UUID,
    service: ThreadService = Depends(get_thread_service)
):
    """Delete a thread (soft delete)."""
    success = await service.delete_thread(thread_id, MOCK_USER_EMAIL)
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Thread not found"
        )


# Member management endpoints
@router.post("/{thread_id}/members", response_model=ThreadMemberResponse, status_code=status.HTTP_201_CREATED)
async def add_member(
    thread_id: UUID,
    data: ThreadMemberCreate,
    service: ThreadService = Depends(get_thread_service)
):
    """Add a member to a thread."""
    member = await service.add_member(thread_id, data, MOCK_USER_EMAIL)
    
    return ThreadMemberResponse(
        id=member.id,
        thread_id=member.thread_id,
        user_email=member.user_email,
        role=member.role,
        added_by=member.added_by,
        added_at=member.added_at,
    )


@router.get("/{thread_id}/members", response_model=ThreadMemberListResponse)
async def list_members(
    thread_id: UUID,
    service: ThreadService = Depends(get_thread_service)
):
    """List all members of a thread."""
    members = await service.list_members(thread_id, MOCK_USER_EMAIL)
    
    items = [
        ThreadMemberResponse(
            id=member.id,
            thread_id=member.thread_id,
            user_email=member.user_email,
            role=member.role,
            added_by=member.added_by,
            added_at=member.added_at,
        )
        for member in members
    ]
    
    return ThreadMemberListResponse(
        items=items,
        total=len(items)
    )


@router.delete("/{thread_id}/members/{user_email}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_member(
    thread_id: UUID,
    user_email: str,
    service: ThreadService = Depends(get_thread_service)
):
    """Remove a member from a thread."""
    success = await service.remove_member(thread_id, user_email, MOCK_USER_EMAIL)
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Member not found"
        )
