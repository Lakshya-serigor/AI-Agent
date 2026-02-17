"""
Thread Service - Business logic for thread operations.
"""
from typing import Optional, List, Tuple
from uuid import UUID
from datetime import datetime
from sqlalchemy import select, func, and_, or_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from fastapi import HTTPException, status

from app.models import Thread, ThreadMember
from app.schemas import (
    ThreadCreate,
    ThreadUpdate,
    ThreadResponse,
    MemberRole,
    ThreadMemberCreate,
    ThreadMemberResponse,
)


class ThreadService:
    """Service class for thread operations."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def create_thread(
        self,
        data: ThreadCreate,
        created_by: str
    ) -> Thread:
        """Create a new thread and add creator as owner."""
        # Create thread
        thread = Thread(
            name=data.name,
            description=data.description,
            visibility=data.visibility.value,
            created_by=created_by,
            metadata_=data.metadata,
        )
        self.db.add(thread)
        await self.db.flush()
        
        # Add creator as owner
        owner_member = ThreadMember(
            thread_id=thread.id,
            user_email=created_by,
            role=MemberRole.OWNER.value,
            added_by=created_by,
        )
        self.db.add(owner_member)
        await self.db.commit()
        await self.db.refresh(thread)
        
        return thread
    
    async def get_thread(
        self,
        thread_id: UUID,
        user_email: Optional[str] = None
    ) -> Optional[Thread]:
        """Get a thread by ID with optional access check."""
        query = select(Thread).where(
            Thread.id == thread_id,
            Thread.deleted_at.is_(None)
        )
        
        result = await self.db.execute(query)
        thread = result.scalar_one_or_none()
        
        if thread and user_email:
            has_access = await self.check_access(thread_id, user_email)
            if not has_access:
                return None
        
        return thread
    
    async def list_threads(
        self,
        user_email: str,
        page: int = 1,
        page_size: int = 20,
        status_filter: Optional[str] = None,
        search_query: Optional[str] = None
    ) -> Tuple[List[Thread], int]:
        """List threads accessible by user."""
        # Base query for accessible threads
        base_query = select(Thread).where(
            Thread.deleted_at.is_(None),
            or_(
                Thread.visibility == "internal",
                Thread.id.in_(
                    select(ThreadMember.thread_id).where(
                        ThreadMember.user_email == user_email
                    )
                )
            )
        )
        
        # Apply status filter
        if status_filter:
            base_query = base_query.where(Thread.status == status_filter)
        
        # Apply search
        if search_query:
            base_query = base_query.where(
                Thread.search_vector.match(search_query)
            )
        
        # Count total
        count_query = select(func.count()).select_from(base_query.subquery())
        total = (await self.db.execute(count_query)).scalar() or 0
        
        # Apply pagination
        offset = (page - 1) * page_size
        query = base_query.order_by(Thread.updated_at.desc()).offset(offset).limit(page_size)
        
        result = await self.db.execute(query)
        threads = result.scalars().all()
        
        return list(threads), total
    
    async def update_thread(
        self,
        thread_id: UUID,
        data: ThreadUpdate,
        user_email: str
    ) -> Optional[Thread]:
        """Update a thread."""
        # Check permission
        await self.check_permission(thread_id, user_email, "manage")
        
        thread = await self.get_thread(thread_id)
        if not thread:
            return None
        
        # Update fields
        if data.name is not None:
            thread.name = data.name
        if data.description is not None:
            thread.description = data.description
        if data.visibility is not None:
            thread.visibility = data.visibility.value
        if data.status is not None:
            thread.status = data.status.value
        if data.metadata is not None:
            thread.metadata_ = data.metadata
        
        thread.updated_at = datetime.utcnow()
        await self.db.commit()
        await self.db.refresh(thread)
        
        return thread
    
    async def delete_thread(
        self,
        thread_id: UUID,
        user_email: str,
        hard_delete: bool = False
    ) -> bool:
        """Delete a thread (soft delete by default)."""
        # Check permission
        await self.check_permission(thread_id, user_email, "delete")
        
        thread = await self.get_thread(thread_id)
        if not thread:
            return False
        
        if hard_delete:
            await self.db.delete(thread)
        else:
            thread.deleted_at = datetime.utcnow()
        
        await self.db.commit()
        return True
    
    async def add_member(
        self,
        thread_id: UUID,
        data: ThreadMemberCreate,
        added_by: str
    ) -> ThreadMember:
        """Add a member to a thread."""
        # Check permission
        await self.check_permission(thread_id, added_by, "manage")
        
        # Check if already a member
        existing = await self.db.execute(
            select(ThreadMember).where(
                ThreadMember.thread_id == thread_id,
                ThreadMember.user_email == data.user_email
            )
        )
        if existing.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="User is already a member of this thread"
            )
        
        member = ThreadMember(
            thread_id=thread_id,
            user_email=data.user_email,
            role=data.role.value,
            added_by=added_by,
        )
        self.db.add(member)
        await self.db.commit()
        await self.db.refresh(member)
        
        return member
    
    async def remove_member(
        self,
        thread_id: UUID,
        user_email: str,
        removed_by: str
    ) -> bool:
        """Remove a member from a thread."""
        # Check permission
        await self.check_permission(thread_id, removed_by, "manage")
        
        result = await self.db.execute(
            select(ThreadMember).where(
                ThreadMember.thread_id == thread_id,
                ThreadMember.user_email == user_email
            )
        )
        member = result.scalar_one_or_none()
        
        if not member:
            return False
        
        # Cannot remove the owner
        if member.role == MemberRole.OWNER.value:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot remove the thread owner"
            )
        
        await self.db.delete(member)
        await self.db.commit()
        
        return True
    
    async def list_members(
        self,
        thread_id: UUID,
        user_email: str
    ) -> List[ThreadMember]:
        """List all members of a thread."""
        # Check access
        has_access = await self.check_access(thread_id, user_email)
        if not has_access:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied"
            )
        
        result = await self.db.execute(
            select(ThreadMember).where(
                ThreadMember.thread_id == thread_id
            ).order_by(ThreadMember.added_at)
        )
        
        return list(result.scalars().all())
    
    async def check_access(
        self,
        thread_id: UUID,
        user_email: str
    ) -> bool:
        """Check if user has access to thread."""
        # Check thread visibility
        thread_result = await self.db.execute(
            select(Thread.visibility).where(Thread.id == thread_id)
        )
        visibility = thread_result.scalar_one_or_none()
        
        if visibility == "internal":
            return True
        
        # Check membership
        member_result = await self.db.execute(
            select(ThreadMember).where(
                ThreadMember.thread_id == thread_id,
                ThreadMember.user_email == user_email
            )
        )
        
        return member_result.scalar_one_or_none() is not None
    
    async def check_permission(
        self,
        thread_id: UUID,
        user_email: str,
        required: str
    ) -> bool:
        """Check if user has required permission."""
        result = await self.db.execute(
            select(ThreadMember).where(
                ThreadMember.thread_id == thread_id,
                ThreadMember.user_email == user_email
            )
        )
        member = result.scalar_one_or_none()
        
        if not member:
            # Check if internal visibility allows read access
            thread_result = await self.db.execute(
                select(Thread.visibility).where(Thread.id == thread_id)
            )
            visibility = thread_result.scalar_one_or_none()
            
            if visibility == "internal" and required == "read":
                return True
            
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied"
            )
        
        role = MemberRole(member.role)
        
        permission_matrix = {
            MemberRole.VIEWER: ["read"],
            MemberRole.MEMBER: ["read", "write", "run_agent"],
            MemberRole.ADMIN: ["read", "write", "run_agent", "manage"],
            MemberRole.OWNER: ["read", "write", "run_agent", "manage", "delete"],
        }
        
        if required not in permission_matrix[role]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions"
            )
        
        return True
    
    async def get_thread_stats(
        self,
        thread_id: UUID
    ) -> dict:
        """Get statistics for a thread."""
        from app.models import Message
        
        # Count members
        member_count = await self.db.execute(
            select(func.count()).where(ThreadMember.thread_id == thread_id)
        )
        
        # Count messages
        message_count = await self.db.execute(
            select(func.count()).where(
                Message.thread_id == thread_id,
                Message.deleted_at.is_(None)
            )
        )
        
        return {
            "member_count": member_count.scalar() or 0,
            "message_count": message_count.scalar() or 0,
        }
