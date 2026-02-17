"""
Role-Based Access Control (RBAC) System for Thread Permissions.
"""
from enum import Enum
from typing import Optional, List, Set
from uuid import UUID
from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import logging

from app.models.thread import Thread, ThreadMember

logger = logging.getLogger(__name__)


class ThreadRole(str, Enum):
    """Thread member roles with hierarchical permissions."""
    OWNER = "owner"
    ADMIN = "admin"
    MEMBER = "member"
    VIEWER = "viewer"


class Permission(str, Enum):
    """Available permissions in the system."""
    # Thread permissions
    THREAD_READ = "thread:read"
    THREAD_WRITE = "thread:write"
    THREAD_DELETE = "thread:delete"
    THREAD_MANAGE = "thread:manage"
    
    # Message permissions
    MESSAGE_READ = "message:read"
    MESSAGE_WRITE = "message:write"
    MESSAGE_DELETE = "message:delete"
    MESSAGE_DELETE_ANY = "message:delete_any"
    
    # Member permissions
    MEMBER_VIEW = "member:view"
    MEMBER_ADD = "member:add"
    MEMBER_REMOVE = "member:remove"
    MEMBER_CHANGE_ROLE = "member:change_role"
    
    # Agent permissions
    AGENT_RUN = "agent:run"
    AGENT_VIEW_RUNS = "agent:view_runs"
    AGENT_CANCEL = "agent:cancel"
    
    # Search permissions
    SEARCH_THREAD = "search:thread"
    SEARCH_ALL = "search:all"


# Permission matrix defining what each role can do
ROLE_PERMISSIONS: dict[ThreadRole, Set[Permission]] = {
    ThreadRole.VIEWER: {
        Permission.THREAD_READ,
        Permission.MESSAGE_READ,
        Permission.MEMBER_VIEW,
        Permission.SEARCH_THREAD,
        Permission.AGENT_VIEW_RUNS,
    },
    ThreadRole.MEMBER: {
        Permission.THREAD_READ,
        Permission.THREAD_WRITE,
        Permission.MESSAGE_READ,
        Permission.MESSAGE_WRITE,
        Permission.MESSAGE_DELETE,  # Own messages only
        Permission.MEMBER_VIEW,
        Permission.SEARCH_THREAD,
        Permission.AGENT_RUN,
        Permission.AGENT_VIEW_RUNS,
    },
    ThreadRole.ADMIN: {
        Permission.THREAD_READ,
        Permission.THREAD_WRITE,
        Permission.THREAD_MANAGE,
        Permission.MESSAGE_READ,
        Permission.MESSAGE_WRITE,
        Permission.MESSAGE_DELETE,
        Permission.MESSAGE_DELETE_ANY,
        Permission.MEMBER_VIEW,
        Permission.MEMBER_ADD,
        Permission.MEMBER_REMOVE,
        Permission.MEMBER_CHANGE_ROLE,
        Permission.SEARCH_THREAD,
        Permission.AGENT_RUN,
        Permission.AGENT_VIEW_RUNS,
        Permission.AGENT_CANCEL,
    },
    ThreadRole.OWNER: {
        Permission.THREAD_READ,
        Permission.THREAD_WRITE,
        Permission.THREAD_DELETE,
        Permission.THREAD_MANAGE,
        Permission.MESSAGE_READ,
        Permission.MESSAGE_WRITE,
        Permission.MESSAGE_DELETE,
        Permission.MESSAGE_DELETE_ANY,
        Permission.MEMBER_VIEW,
        Permission.MEMBER_ADD,
        Permission.MEMBER_REMOVE,
        Permission.MEMBER_CHANGE_ROLE,
        Permission.SEARCH_THREAD,
        Permission.SEARCH_ALL,
        Permission.AGENT_RUN,
        Permission.AGENT_VIEW_RUNS,
        Permission.AGENT_CANCEL,
    },
}


class PermissionDeniedError(HTTPException):
    """Raised when a user lacks required permissions."""
    
    def __init__(
        self,
        detail: str = "Permission denied",
        required_permission: Optional[Permission] = None,
    ):
        super().__init__(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=detail,
        )
        self.required_permission = required_permission


class ThreadNotFoundError(HTTPException):
    """Raised when a thread is not found."""
    
    def __init__(self, thread_id: UUID):
        super().__init__(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Thread {thread_id} not found",
        )


class PermissionChecker:
    """
    Handles permission checks for thread operations.
    
    Supports:
    - Role-based access control
    - Thread visibility (public, internal, private)
    - Hierarchical permission inheritance
    """
    
    def __init__(self, session: AsyncSession):
        self.session = session
    
    async def get_user_role(
        self,
        thread_id: UUID,
        user_email: str,
    ) -> Optional[ThreadRole]:
        """Get the user's role in a thread."""
        result = await self.session.execute(
            select(ThreadMember)
            .where(ThreadMember.thread_id == thread_id)
            .where(ThreadMember.user_email == user_email)
        )
        member = result.scalar_one_or_none()
        
        if member:
            return ThreadRole(member.role)
        return None
    
    async def get_thread_visibility(self, thread_id: UUID) -> Optional[str]:
        """Get thread visibility setting."""
        thread = await self.session.get(Thread, thread_id)
        if thread:
            return thread.visibility
        return None
    
    async def check_permission(
        self,
        thread_id: UUID,
        user_email: str,
        required_permission: Permission,
        raise_on_deny: bool = True,
    ) -> bool:
        """
        Check if a user has a specific permission on a thread.
        
        Args:
            thread_id: The thread to check
            user_email: The user's email
            required_permission: The permission required
            raise_on_deny: Whether to raise an exception if denied
            
        Returns:
            True if permitted, False if not (only if raise_on_deny=False)
            
        Raises:
            PermissionDeniedError: If user lacks permission and raise_on_deny=True
            ThreadNotFoundError: If thread doesn't exist
        """
        # Check thread exists
        thread = await self.session.get(Thread, thread_id)
        if not thread:
            raise ThreadNotFoundError(thread_id)
        
        # Get user's role
        role = await self.get_user_role(thread_id, user_email)
        
        # Handle non-members based on visibility
        if role is None:
            # Check if thread is internal and permission is read-only
            if thread.visibility == "internal":
                if required_permission in {
                    Permission.THREAD_READ,
                    Permission.MESSAGE_READ,
                    Permission.SEARCH_THREAD,
                }:
                    logger.debug(
                        f"Internal thread {thread_id}: granting {required_permission.value} "
                        f"to non-member {user_email}"
                    )
                    return True
            
            # Check if thread is public
            if thread.visibility == "public":
                if required_permission in {
                    Permission.THREAD_READ,
                    Permission.MESSAGE_READ,
                    Permission.SEARCH_THREAD,
                }:
                    return True
            
            # Non-member without visibility access
            if raise_on_deny:
                raise PermissionDeniedError(
                    detail="You don't have access to this thread",
                    required_permission=required_permission,
                )
            return False
        
        # Check if role has permission
        role_permissions = ROLE_PERMISSIONS.get(role, set())
        has_permission = required_permission in role_permissions
        
        if not has_permission and raise_on_deny:
            raise PermissionDeniedError(
                detail=f"Permission '{required_permission.value}' denied. "
                       f"Your role ({role.value}) doesn't have this permission.",
                required_permission=required_permission,
            )
        
        return has_permission
    
    async def check_permissions(
        self,
        thread_id: UUID,
        user_email: str,
        required_permissions: List[Permission],
        require_all: bool = True,
    ) -> bool:
        """
        Check multiple permissions at once.
        
        Args:
            thread_id: The thread to check
            user_email: The user's email
            required_permissions: List of permissions required
            require_all: If True, all permissions must be granted.
                        If False, any permission grants access.
        """
        results = []
        for perm in required_permissions:
            try:
                has_perm = await self.check_permission(
                    thread_id, user_email, perm, raise_on_deny=False
                )
                results.append(has_perm)
            except ThreadNotFoundError:
                raise
        
        if require_all:
            return all(results)
        return any(results)
    
    async def get_user_permissions(
        self,
        thread_id: UUID,
        user_email: str,
    ) -> Set[Permission]:
        """Get all permissions a user has on a thread."""
        role = await self.get_user_role(thread_id, user_email)
        
        if role is None:
            thread = await self.session.get(Thread, thread_id)
            if thread and thread.visibility in ("internal", "public"):
                return {
                    Permission.THREAD_READ,
                    Permission.MESSAGE_READ,
                    Permission.SEARCH_THREAD,
                }
            return set()
        
        return ROLE_PERMISSIONS.get(role, set())
    
    async def can_modify_member(
        self,
        thread_id: UUID,
        actor_email: str,
        target_email: str,
        target_new_role: Optional[ThreadRole] = None,
    ) -> bool:
        """
        Check if actor can modify a member's role or remove them.
        
        Rules:
        - Owners can do anything except remove themselves
        - Admins can add/remove members and viewers
        - Admins cannot modify other admins or the owner
        - Cannot change your own role
        """
        actor_role = await self.get_user_role(thread_id, actor_email)
        target_role = await self.get_user_role(thread_id, target_email)
        
        if actor_role is None:
            return False
        
        # Cannot modify yourself
        if actor_email == target_email:
            return False
        
        # Owner can modify anyone except themselves
        if actor_role == ThreadRole.OWNER:
            return True
        
        # Admin can modify members and viewers
        if actor_role == ThreadRole.ADMIN:
            if target_role in (None, ThreadRole.MEMBER, ThreadRole.VIEWER):
                # Admin cannot promote to admin or owner
                if target_new_role and target_new_role in (ThreadRole.ADMIN, ThreadRole.OWNER):
                    return False
                return True
        
        return False


def get_permission_checker(session: AsyncSession) -> PermissionChecker:
    """Factory function for PermissionChecker."""
    return PermissionChecker(session)
