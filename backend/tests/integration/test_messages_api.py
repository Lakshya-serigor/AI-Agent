"""
Integration Tests for Messages API

Tests message CRUD operations and real-time features.
"""

import pytest
from httpx import AsyncClient
from uuid import uuid4

from app.models.user import User
from app.models.thread import Thread
from app.models.message import Message


class TestMessagesAPI:
    """Test /api/v1/threads/{thread_id}/messages endpoints"""
    
    @pytest.mark.asyncio
    async def test_create_message(
        self,
        client: AsyncClient,
        test_thread: Thread
    ):
        """Should create a new message in thread"""
        response = await client.post(
            f"/api/v1/threads/{test_thread.id}/messages",
            json={
                "content": "Hello, world!"
            }
        )
        
        assert response.status_code == 201
        data = response.json()
        assert data["content"] == "Hello, world!"
        assert data["thread_id"] == str(test_thread.id)
        assert data["sender_type"] == "human"
    
    @pytest.mark.asyncio
    async def test_create_message_with_type(
        self,
        client: AsyncClient,
        test_thread: Thread
    ):
        """Should create message with specified type"""
        response = await client.post(
            f"/api/v1/threads/{test_thread.id}/messages",
            json={
                "content": "```python\nprint('hello')\n```",
                "message_type": "code"
            }
        )
        
        assert response.status_code == 201
        data = response.json()
        assert data["message_type"] == "code"
    
    @pytest.mark.asyncio
    async def test_create_reply(
        self,
        client: AsyncClient,
        test_thread: Thread,
        test_message: Message
    ):
        """Should create reply to existing message"""
        response = await client.post(
            f"/api/v1/threads/{test_thread.id}/messages",
            json={
                "content": "This is a reply",
                "parent_id": str(test_message.id)
            }
        )
        
        assert response.status_code == 201
        data = response.json()
        assert data["parent_id"] == str(test_message.id)
    
    @pytest.mark.asyncio
    async def test_get_message(
        self,
        client: AsyncClient,
        test_thread: Thread,
        test_message: Message
    ):
        """Should get message by ID"""
        response = await client.get(
            f"/api/v1/threads/{test_thread.id}/messages/{test_message.id}"
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == str(test_message.id)
        assert data["content"] == test_message.content
    
    @pytest.mark.asyncio
    async def test_list_messages(
        self,
        client: AsyncClient,
        test_thread_with_messages: Thread
    ):
        """Should list messages in thread"""
        response = await client.get(
            f"/api/v1/threads/{test_thread_with_messages.id}/messages"
        )
        
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) >= 1
    
    @pytest.mark.asyncio
    async def test_list_messages_ordered(
        self,
        client: AsyncClient,
        test_thread_with_messages: Thread
    ):
        """Should return messages in chronological order"""
        response = await client.get(
            f"/api/v1/threads/{test_thread_with_messages.id}/messages"
        )
        
        assert response.status_code == 200
        data = response.json()
        
        # Check order (newest first or oldest first based on API design)
        if len(data) > 1:
            dates = [msg["created_at"] for msg in data]
            # Verify order is consistent
            assert dates == sorted(dates) or dates == sorted(dates, reverse=True)
    
    @pytest.mark.asyncio
    async def test_update_message(
        self,
        client: AsyncClient,
        test_thread: Thread,
        test_message: Message
    ):
        """Should update message content"""
        response = await client.patch(
            f"/api/v1/threads/{test_thread.id}/messages/{test_message.id}",
            json={
                "content": "Updated content"
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["content"] == "Updated content"
        assert data["is_edited"] is True
    
    @pytest.mark.asyncio
    async def test_delete_message(
        self,
        client: AsyncClient,
        test_thread: Thread,
        test_message: Message
    ):
        """Should soft delete message"""
        response = await client.delete(
            f"/api/v1/threads/{test_thread.id}/messages/{test_message.id}"
        )
        
        assert response.status_code == 204
    
    @pytest.mark.asyncio
    async def test_message_in_wrong_thread(
        self,
        client: AsyncClient,
        test_message: Message,
        db_session
    ):
        """Should not access message from different thread"""
        # Create another thread
        from app.models.thread import Thread
        other_thread = Thread(
            id=uuid4(),
            title="Other Thread",
            is_active=True
        )
        db_session.add(other_thread)
        await db_session.commit()
        
        # Try to access message from wrong thread
        response = await client.get(
            f"/api/v1/threads/{other_thread.id}/messages/{test_message.id}"
        )
        
        assert response.status_code == 404


class TestMessagePagination:
    """Test message list pagination"""
    
    @pytest.mark.asyncio
    async def test_pagination_limit(
        self,
        client: AsyncClient,
        test_thread_with_messages: Thread
    ):
        """Should respect limit parameter"""
        response = await client.get(
            f"/api/v1/threads/{test_thread_with_messages.id}/messages?limit=2"
        )
        
        assert response.status_code == 200
        data = response.json()
        assert len(data) <= 2
    
    @pytest.mark.asyncio
    async def test_pagination_before_cursor(
        self,
        client: AsyncClient,
        test_thread_with_messages: Thread
    ):
        """Should support cursor-based pagination"""
        # Get first page
        response1 = await client.get(
            f"/api/v1/threads/{test_thread_with_messages.id}/messages?limit=2"
        )
        
        assert response1.status_code == 200
        data1 = response1.json()
        
        if len(data1) > 0:
            # Use last message as cursor for next page
            last_id = data1[-1]["id"]
            response2 = await client.get(
                f"/api/v1/threads/{test_thread_with_messages.id}/messages?before={last_id}&limit=2"
            )
            
            assert response2.status_code == 200


class TestMessageSanitization:
    """Test message content sanitization"""
    
    @pytest.mark.asyncio
    async def test_sanitizes_script_tags(
        self,
        client: AsyncClient,
        test_thread: Thread
    ):
        """Should sanitize script tags from content"""
        response = await client.post(
            f"/api/v1/threads/{test_thread.id}/messages",
            json={
                "content": "Hello <script>alert('xss')</script> world"
            }
        )
        
        assert response.status_code == 201
        data = response.json()
        assert "<script>" not in data["content"]
        assert "Hello" in data["content"]
        assert "world" in data["content"]
    
    @pytest.mark.asyncio
    async def test_preserves_code_blocks(
        self,
        client: AsyncClient,
        test_thread: Thread
    ):
        """Should preserve code blocks"""
        code_content = "```python\nif x < 5:\n    print('hello')\n```"
        response = await client.post(
            f"/api/v1/threads/{test_thread.id}/messages",
            json={
                "content": code_content
            }
        )
        
        assert response.status_code == 201
        data = response.json()
        # Code should be preserved (may be escaped)
        assert "python" in data["content"].lower() or "print" in data["content"]
