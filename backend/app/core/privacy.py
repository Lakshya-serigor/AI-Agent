"""
Message Privacy System - Controls visibility of messages within threads.
"""
from enum import Enum
from typing import List, Optional, Set
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_
import logging

from app.models.message import Message

logger = logging.getLogger(__name__)


class MessagePrivacy(str, Enum):
    """Message privacy levels."""
    SHARED = "shared"       # Visible to all thread members
    PRIVATE = "private"     # Visible only to sender
    RESTRICTED = "restricted"  # Visible to specific users


class PrivacyManager:
    """
    Manages message privacy and visibility.
    
    Privacy Levels:
    - SHARED: All thread members can see the message
    - PRIVATE: Only the sender can see the message
    - RESTRICTED: Only users in visible_to list can see the message
    """
    
    def __init__(self, session: AsyncSession):
        self.session = session
    
    def can_view_message(
        self,
        message: Message,
        user_email: str,
    ) -> bool:
        """
        Check if a user can view a specific message.
        
        Args:
            message: The message to check
            user_email: The user's email
            
        Returns:
            True if the user can view the message
        """
        privacy = message.privacy or MessagePrivacy.SHARED.value
        
        # Shared messages are visible to all
        if privacy == MessagePrivacy.SHARED.value:
            return True
        
        # Author can always see their own messages
        if message.author_id == user_email:
            return True
        
        # Private messages only visible to author
        if privacy == MessagePrivacy.PRIVATE.value:
            return False
        
        # Restricted messages - check visible_to list
        if privacy == MessagePrivacy.RESTRICTED.value:
            visible_to = message.visible_to or []
            return user_email in visible_to
        
        return True  # Default to visible
    
    async def filter_messages_by_privacy(
        self,
        messages: List[Message],
        user_email: str,
    ) -> List[Message]:
        """
        Filter a list of messages based on privacy settings.
        
        Args:
            messages: List of messages to filter
            user_email: The user requesting the messages
            
        Returns:
            Filtered list containing only visible messages
        """
        return [
            msg for msg in messages
            if self.can_view_message(msg, user_email)
        ]
    
    def build_privacy_filter(
        self,
        user_email: str,
    ):
        """
        Build SQLAlchemy filter clause for privacy-aware queries.
        
        Returns a filter that can be used in queries to only return
        messages visible to the user.
        """
        return or_(
            # Shared messages
            Message.privacy == MessagePrivacy.SHARED.value,
            Message.privacy.is_(None),
            # User's own messages
            Message.author_id == user_email,
            # Restricted messages where user is in visible_to
            and_(
                Message.privacy == MessagePrivacy.RESTRICTED.value,
                Message.visible_to.contains([user_email])
            )
        )
    
    async def get_visible_messages(
        self,
        thread_id: UUID,
        user_email: str,
        limit: int = 50,
        offset: int = 0,
    ) -> List[Message]:
        """
        Get messages visible to a user in a thread.
        
        Args:
            thread_id: The thread to get messages from
            user_email: The user requesting messages
            limit: Maximum messages to return
            offset: Pagination offset
            
        Returns:
            List of visible messages
        """
        privacy_filter = self.build_privacy_filter(user_email)
        
        result = await self.session.execute(
            select(Message)
            .where(Message.thread_id == thread_id)
            .where(Message.deleted_at.is_(None))
            .where(privacy_filter)
            .order_by(Message.created_at.desc())
            .offset(offset)
            .limit(limit)
        )
        
        return list(result.scalars().all())
    
    async def set_message_privacy(
        self,
        message_id: UUID,
        privacy: MessagePrivacy,
        visible_to: Optional[List[str]] = None,
        actor_email: Optional[str] = None,
    ) -> Message:
        """
        Update privacy settings for a message.
        
        Args:
            message_id: The message to update
            privacy: New privacy level
            visible_to: List of emails (for RESTRICTED privacy)
            actor_email: User making the change (for authorization)
            
        Returns:
            Updated message
        """
        message = await self.session.get(Message, message_id)
        if not message:
            raise ValueError(f"Message {message_id} not found")
        
        # Only author can change their message's privacy
        if actor_email and message.author_id != actor_email:
            raise PermissionError("Only the message author can change privacy settings")
        
        message.privacy = privacy.value
        
        if privacy == MessagePrivacy.RESTRICTED:
            if not visible_to:
                raise ValueError("visible_to list required for RESTRICTED privacy")
            # Always include the author
            if message.author_id not in visible_to:
                visible_to = [message.author_id] + visible_to
            message.visible_to = visible_to
        else:
            message.visible_to = None
        
        await self.session.commit()
        await self.session.refresh(message)
        
        logger.info(
            f"Message {message_id} privacy changed to {privacy.value} "
            f"by {actor_email}"
        )
        
        return message
    
    async def share_message_with(
        self,
        message_id: UUID,
        emails: List[str],
        actor_email: str,
    ) -> Message:
        """
        Share a restricted message with additional users.
        
        Args:
            message_id: The message to share
            emails: Additional emails to share with
            actor_email: User making the change
            
        Returns:
            Updated message
        """
        message = await self.session.get(Message, message_id)
        if not message:
            raise ValueError(f"Message {message_id} not found")
        
        # Only author can share
        if message.author_id != actor_email:
            raise PermissionError("Only the message author can share this message")
        
        # Must be restricted privacy
        if message.privacy != MessagePrivacy.RESTRICTED.value:
            raise ValueError("Can only share RESTRICTED privacy messages")
        
        # Add new emails
        current_visible = set(message.visible_to or [])
        current_visible.update(emails)
        message.visible_to = list(current_visible)
        
        await self.session.commit()
        await self.session.refresh(message)
        
        logger.info(
            f"Message {message_id} shared with {emails} by {actor_email}"
        )
        
        return message
    
    def get_privacy_summary(self, message: Message) -> dict:
        """Get a summary of a message's privacy settings."""
        privacy = message.privacy or MessagePrivacy.SHARED.value
        
        return {
            "privacy": privacy,
            "visible_to": message.visible_to if privacy == MessagePrivacy.RESTRICTED.value else None,
            "is_private": privacy == MessagePrivacy.PRIVATE.value,
            "is_restricted": privacy == MessagePrivacy.RESTRICTED.value,
        }


def get_privacy_manager(session: AsyncSession) -> PrivacyManager:
    """Factory function for PrivacyManager."""
    return PrivacyManager(session)
